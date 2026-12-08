"""Leitor de planilhas `.csv` e `.xlsx` sem dependências externas.

Mantém o executável leve (sem exigir `openpyxl`/`pandas` no bundle) e aceita:
* `.csv` delimitado por `;`, `,` ou tabulação, em UTF-8 (com ou sem BOM) ou cp1252/Latin-1;
* `.xlsx` gerado por Excel, LibreOffice Calc ou pelo próprio exportador do Bússola
  (`sharedStrings`, `inlineStr`, `str`, booleanos e números com referência de coluna).
"""

from __future__ import annotations

import csv
import io
import re
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path

from ...dominio.erros import ErroValidacao

LIMITE_BYTES_ARQUIVO = 10_000_000  # 10 MB
LIMITE_BYTES_DESCOMPRIMIDOS = 50_000_000  # proteção contra zip bomb
LIMITE_LINHAS = 10_000

_NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_NS_REL_OFFICE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_NS_REL_PKG = "http://schemas.openxmlformats.org/package/2006/relationships"
_REF_COLUNA = re.compile(r"^([A-Za-z]+)")

COLUNAS_MODELO: tuple[str, ...] = (
    "codigo",
    "descricao",
    "preco",
    "custo",
    "categoria",
    "unidade",
    "codigo_barras",
    "estoque_minimo",
    "ponto_pedido",
    "estoque_inicial",
    "fornecedor",
    "garantia_dias",
    "ativo",
)

_EXEMPLOS_MODELO: tuple[tuple[str, ...], ...] = (
    (
        "CAM-001",
        "Camiseta algodão M (exemplo)",
        "35,00",
        "18,00",
        "Vestuário",
        "UN",
        "",
        "5",
        "10",
        "12",
        "Doação / Fornecedor A",
        "0",
        "SIM",
    ),
    (
        "CAF-500",
        "Café torrado a granel (exemplo)",
        "42,90",
        "28,50",
        "Mercearia",
        "KG",
        "",
        "2,000",
        "5,000",
        "3,500",
        "Torrefação Local",
        "0",
        "SIM",
    ),
)

_PISTAS_CABECALHO = frozenset(
    {
        "codigo",
        "cod",
        "sku",
        "descricao",
        "nome",
        "produto",
        "preco",
        "preco_venda",
        "valor",
    }
)


@dataclass(frozen=True, slots=True)
class PlanilhaLida:
    cabecalho: tuple[str, ...]
    linhas: tuple[tuple[int, tuple[str, ...]], ...]
    linha_cabecalho: int


def normalizar_chave_coluna(texto: str) -> str:
    """Normaliza nome de coluna: sem acento, minúsculo e separadores como `_`."""
    decomposto = unicodedata.normalize("NFKD", str(texto or "").strip())
    sem_acento = "".join(c for c in decomposto if not unicodedata.combining(c))
    limpo = re.sub(r"[^a-zA-Z0-9]+", "_", sem_acento.lower()).strip("_")
    return limpo


def _indice_coluna(referencia: str) -> int:
    """Converte referência Excel (`A1` -> 0, `B2` -> 1, `AA1` -> 26)."""
    match = _REF_COLUNA.match(referencia)
    if not match:
        return 0
    valor = 0
    for letra in match.group(1).upper():
        valor = valor * 26 + (ord(letra) - ord("A") + 1)
    return max(0, valor - 1)


def _decodificar_csv(dados: bytes) -> str:
    for codificacao in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            return dados.decode(codificacao)
        except UnicodeDecodeError:
            continue
    raise ErroValidacao("Não foi possível decodificar o arquivo CSV (salve em UTF-8).")


def _detectar_delimitador(texto: str) -> str:
    primeiras = [ln for ln in texto.splitlines()[:10] if ln.strip()]
    if not primeiras:
        return ";"
    amostra = "\n".join(primeiras)
    # Em Excel pt-BR `;` é o padrão (pois `,` é separador decimal).
    contagens = {sep: primeiras[0].count(sep) for sep in (";", "\t", ",")}
    if contagens[";"] > 0 and contagens[";"] >= contagens[","]:
        return ";"
    if contagens["\t"] > 0 and contagens["\t"] >= contagens[","]:
        return "\t"
    try:
        dialeto = csv.Sniffer().sniff(amostra, delimiters=";,\t")
        return dialeto.delimiter
    except csv.Error:
        return "," if contagens[","] > 0 else ";"


def _selecionar_cabecalho(
    brutas: list[tuple[int, list[str]]],
) -> PlanilhaLida:
    nao_vazias = [(num, vals) for num, vals in brutas if any(v.strip() for v in vals)]
    if not nao_vazias:
        raise ErroValidacao("A planilha está vazia.")

    # Procura nas primeiras 12 linhas uma linha com pelo menos 2 colunas típicas
    # (aceita arquivos com título/resumo antes da tabela, como o .xlsx exportado).
    indice_cab = 0
    for idx, (_num, vals) in enumerate(nao_vazias[:12]):
        chaves = {normalizar_chave_coluna(v) for v in vals if v.strip()}
        if len(chaves & _PISTAS_CABECALHO) >= 2:
            indice_cab = idx
            break

    linha_cab, cab_lista = nao_vazias[indice_cab]
    cabecalho = tuple(v.strip() for v in cab_lista)
    largura = len(cabecalho)
    dados: list[tuple[int, tuple[str, ...]]] = []
    ultima_linha_num = linha_cab
    for num, vals in nao_vazias[indice_cab + 1 :]:
        if len(dados) >= LIMITE_LINHAS:
            raise ErroValidacao(
                f"A planilha ultrapassa o limite de {LIMITE_LINHAS} linhas por importação. "
                "Divida o arquivo em lotes menores."
            )
        ajustada = list(vals[:largura]) + [""] * max(0, largura - len(vals))
        limpa = tuple(v.strip() for v in ajustada)
        # Ignora nota/rodapé isolado no fim de relatórios exportados (ex.: após linha em branco,
        # apenas a primeira célula preenchida com texto explicativo longo).
        if (
            dados
            and num > ultima_linha_num + 1
            and len(limpa[0]) > 40
            and " " in limpa[0]
            and all(not c for c in limpa[1:])
        ):
            continue
        dados.append((num, limpa))
        ultima_linha_num = num
    return PlanilhaLida(cabecalho=cabecalho, linhas=tuple(dados), linha_cabecalho=linha_cab)


def _ler_csv(caminho: Path) -> PlanilhaLida:
    texto = _decodificar_csv(caminho.read_bytes())
    delimitador = _detectar_delimitador(texto)
    leitor = csv.reader(io.StringIO(texto, newline=""), delimiter=delimitador)
    brutas = [(indice, list(linha)) for indice, linha in enumerate(leitor, start=1)]
    return _selecionar_cabecalho(brutas)


def _ler_xml_zip(arquivo: zipfile.ZipFile, nome: str) -> ET.Element:
    info = arquivo.getinfo(nome)
    if info.file_size > LIMITE_BYTES_DESCOMPRIMIDOS:
        raise ErroValidacao("Arquivo .xlsx excede o tamanho seguro ao descomprimir.")
    bruto = arquivo.read(info)
    if len(bruto) > LIMITE_BYTES_DESCOMPRIMIDOS:
        raise ErroValidacao("Arquivo .xlsx excede o tamanho seguro ao descomprimir.")
    try:
        return ET.fromstring(bruto)  # noqa: S314 - arquivo local com limite de tamanho
    except ET.ParseError as exc:
        raise ErroValidacao(f"Arquivo .xlsx corrompido ({nome}).") from exc


def _shared_strings(arquivo: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in arquivo.namelist():
        return []
    raiz = _ler_xml_zip(arquivo, "xl/sharedStrings.xml")
    textos: list[str] = []
    for si in raiz.findall(f"{{{_NS_MAIN}}}si"):
        partes = [el.text or "" for el in si.iter(f"{{{_NS_MAIN}}}t")]
        textos.append("".join(partes))
    return textos


def _caminhos_abas(arquivo: zipfile.ZipFile) -> list[str]:
    nomes = set(arquivo.namelist())
    if "xl/workbook.xml" in nomes and "xl/_rels/workbook.xml.rels" in nomes:
        rels_raiz = _ler_xml_zip(arquivo, "xl/_rels/workbook.xml.rels")
        mapa_rel: dict[str, str] = {}
        for rel in rels_raiz.findall(f"{{{_NS_REL_PKG}}}Relationship"):
            rid = rel.attrib.get("Id", "")
            alvo = rel.attrib.get("Target", "").lstrip("/")
            if not alvo.startswith("xl/"):
                alvo = f"xl/{alvo}"
            mapa_rel[rid] = alvo
        wb_raiz = _ler_xml_zip(arquivo, "xl/workbook.xml")
        abas: list[str] = []
        for sheet in wb_raiz.iter(f"{{{_NS_MAIN}}}sheet"):
            rid = sheet.attrib.get(f"{{{_NS_REL_OFFICE}}}id", "")
            alvo = mapa_rel.get(rid, "")
            if alvo in nomes:
                abas.append(alvo)
        if abas:
            return abas
    if "xl/worksheets/sheet1.xml" in nomes:
        return ["xl/worksheets/sheet1.xml"]
    return sorted(n for n in nomes if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))


def _extrair_linhas_aba(
    arquivo: zipfile.ZipFile, caminho_aba: str, strings: list[str]
) -> list[tuple[int, list[str]]]:
    raiz = _ler_xml_zip(arquivo, caminho_aba)
    linhas: list[tuple[int, list[str]]] = []
    contador = 0
    for row in raiz.iter(f"{{{_NS_MAIN}}}row"):
        contador += 1
        num_str = row.attrib.get("r", "")
        num = int(num_str) if num_str.isdigit() else contador
        celulas: list[str] = []
        for cel in row.findall(f"{{{_NS_MAIN}}}c"):
            ref = cel.attrib.get("r", "")
            col = _indice_coluna(ref) if ref else len(celulas)
            if col > 200:
                continue
            if col >= len(celulas):
                celulas.extend([""] * (col + 1 - len(celulas)))
            tipo = cel.attrib.get("t", "")
            valor = ""
            if tipo == "inlineStr":
                partes = [el.text or "" for el in cel.iter(f"{{{_NS_MAIN}}}t")]
                valor = "".join(partes)
            else:
                v_el = cel.find(f"{{{_NS_MAIN}}}v")
                bruto = (v_el.text or "") if v_el is not None else ""
                if tipo == "s" and bruto.isdigit():
                    idx = int(bruto)
                    valor = strings[idx] if 0 <= idx < len(strings) else ""
                elif tipo == "b":
                    valor = "SIM" if bruto == "1" else "NAO"
                elif tipo == "e":
                    valor = ""
                else:
                    valor = bruto
            celulas[col] = valor
        linhas.append((num, celulas))
    return linhas


def _ler_xlsx(caminho: Path) -> PlanilhaLida:
    try:
        with zipfile.ZipFile(caminho, "r") as arquivo:
            total_descomp = sum(info.file_size for info in arquivo.infolist())
            if total_descomp > LIMITE_BYTES_DESCOMPRIMIDOS:
                raise ErroValidacao("Arquivo .xlsx excede o tamanho seguro ao descomprimir.")
            abas = _caminhos_abas(arquivo)
            if not abas:
                raise ErroValidacao("Nenhuma aba encontrada no arquivo .xlsx.")
            strings = _shared_strings(arquivo)
            primeira_nao_vazia: list[tuple[int, list[str]]] | None = None
            for aba in abas:
                brutas = _extrair_linhas_aba(arquivo, aba, strings)
                if not any(any(v.strip() for v in vals) for _n, vals in brutas):
                    continue
                if primeira_nao_vazia is None:
                    primeira_nao_vazia = brutas
                # Se houver várias abas (ex.: exportação do Bússola com aba Resumo),
                # prioriza a aba que realmente contém cabeçalho de produtos.
                for _n, vals in brutas[:12]:
                    chaves = {normalizar_chave_coluna(v) for v in vals if v.strip()}
                    if len(chaves & _PISTAS_CABECALHO) >= 2:
                        return _selecionar_cabecalho(brutas)
            if primeira_nao_vazia is None:
                raise ErroValidacao("A planilha .xlsx está vazia.")
            return _selecionar_cabecalho(primeira_nao_vazia)
    except zipfile.BadZipFile as exc:
        raise ErroValidacao("O arquivo não é um .xlsx válido (ZIP corrompido).") from exc


def ler_planilha(caminho: Path, *, limite_bytes: int = LIMITE_BYTES_ARQUIVO) -> PlanilhaLida:
    """Lê uma planilha `.csv` ou `.xlsx` retornando cabeçalho e linhas numeradas."""
    alvo = Path(caminho)
    if not alvo.is_file():
        raise ErroValidacao(f"Arquivo de planilha não encontrado: {alvo}")
    tamanho = alvo.stat().st_size
    if tamanho == 0:
        raise ErroValidacao("O arquivo selecionado está vazio.")
    if tamanho > limite_bytes:
        raise ErroValidacao(
            f"Arquivo acima do limite de {limite_bytes // 1_000_000} MB para importação."
        )
    extensao = alvo.suffix.lower()
    if extensao == ".csv":
        return _ler_csv(alvo)
    if extensao == ".xlsx":
        return _ler_xlsx(alvo)
    raise ErroValidacao(
        f"Formato não suportado: {extensao or '(sem extensão)'}. Use arquivo .csv ou .xlsx."
    )


def escrever_modelo_csv(destino: Path) -> Path:
    """Grava planilha modelo `.csv` (UTF-8 BOM, separador `;`, compatível com Excel pt-BR)."""
    alvo = Path(destino)
    alvo.parent.mkdir(parents=True, exist_ok=True)
    buffer = io.StringIO()
    escritor = csv.writer(buffer, delimiter=";", lineterminator="\n")
    escritor.writerow(COLUNAS_MODELO)
    for linha in _EXEMPLOS_MODELO:
        escritor.writerow(linha)
    alvo.write_bytes(b"\xef\xbb\xbf" + buffer.getvalue().encode("utf-8"))
    return alvo
