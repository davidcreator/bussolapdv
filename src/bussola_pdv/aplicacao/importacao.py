"""Importação de catálogo de produtos via `.csv` ou `.xlsx` com prévia (pendência P10).

Regras preservadas:
* **Sem `float`:** preços e custos passam por :meth:`Dinheiro.de_texto` (centavos inteiros)
  e quantidades por :meth:`Quantidade.de_unidades` (milésimos inteiros).
* **Prévia antes de gravar:** :meth:`ServicoImportacaoProdutos.simular` valida **todas**
  as linhas sem tocar no banco, devolvendo relatório linha a linha.
* **Atomicidade:** :meth:`ServicoImportacaoProdutos.aplicar` grava tudo na mesma
  transação SQLite. Por padrão, qualquer erro na planilha aborta a importação inteira
  (``ignorar_erros=False``).
* **Estoque inicial seguro:** quando informado (``> 0``), gera movimento de estoque
  ``ENTRADA`` (``origem_tipo="IMPORTACAO"``) **somente** para produtos novos, para nunca
  somar saldo indevidamente ao reimportar uma tabela de preços.
* **Auditoria:** toda importação aplicada grava ``AcaoAuditoria.PRODUTOS_IMPORTADOS``.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, replace
from enum import StrEnum
from pathlib import Path

from ..dominio.auditoria import AcaoAuditoria, EventoAuditoria
from ..dominio.dinheiro import Dinheiro, Quantidade
from ..dominio.erros import ErroNaoEncontrado, ErroValidacao
from ..dominio.estoque import TipoMovimentoEstoque
from ..dominio.produto import Produto, Unidade
from ..dominio.usuario import Acao, Usuario
from ..infra.importacao.planilha import (
    escrever_modelo_csv,
    ler_planilha,
    normalizar_chave_coluna,
)
from .contexto import Contexto

#: Mapeamento de sinônimos de cabeçalhos (normalizados sem acento) para campos canônicos.
SINONIMOS_COLUNAS: dict[str, str] = {
    # código
    "codigo": "codigo",
    "cod": "codigo",
    "sku": "codigo",
    "ref": "codigo",
    "referencia": "codigo",
    "codigo_interno": "codigo",
    # descrição
    "descricao": "descricao",
    "nome": "descricao",
    "produto": "descricao",
    "item": "descricao",
    "titulo": "descricao",
    # preço de venda
    "preco": "preco",
    "preco_venda": "preco",
    "preco_de_venda": "preco",
    "valor": "preco",
    "valor_venda": "preco",
    "preco_unitario": "preco",
    "pv": "preco",
    # custo
    "custo": "custo",
    "preco_custo": "custo",
    "preco_de_custo": "custo",
    "valor_custo": "custo",
    "custo_unitario": "custo",
    "pc": "custo",
    # categoria
    "categoria": "categoria",
    "grupo": "categoria",
    "secao": "categoria",
    "departamento": "categoria",
    # unidade
    "unidade": "unidade",
    "un": "unidade",
    "und": "unidade",
    "um": "unidade",
    # código de barras
    "codigo_barras": "codigo_barras",
    "codigo_de_barras": "codigo_barras",
    "cod_barras": "codigo_barras",
    "barras": "codigo_barras",
    "ean": "codigo_barras",
    "gtin": "codigo_barras",
    # estoque mínimo / ponto de pedido
    "estoque_minimo": "estoque_minimo",
    "estoque_min": "estoque_minimo",
    "est_min": "estoque_minimo",
    "minimo": "estoque_minimo",
    "min": "estoque_minimo",
    "ponto_pedido": "ponto_pedido",
    "ponto_de_pedido": "ponto_pedido",
    "reposicao": "ponto_pedido",
    # saldo inicial (somente novos produtos)
    "estoque_inicial": "estoque_inicial",
    "saldo_inicial": "estoque_inicial",
    "saldo": "estoque_inicial",
    "estoque": "estoque_inicial",
    "quantidade": "estoque_inicial",
    "qtd": "estoque_inicial",
    # demais campos opcionais
    "fornecedor": "fornecedor",
    "marca": "fornecedor",
    "fabricante": "fornecedor",
    "ncm": "ncm",
    "garantia_dias": "garantia_dias",
    "garantia": "garantia_dias",
    "dias_garantia": "garantia_dias",
    "ativo": "ativo",
    "status": "ativo",
    "situacao": "ativo",
}

COLUNAS_OBRIGATORIAS = ("codigo", "descricao", "preco")
_VERDADEIROS = frozenset(
    {
        "1",
        "sim",
        "s",
        "true",
        "t",
        "yes",
        "y",
        "ativo",
        "ativa",
        # valores da coluna "Situação" exportada pelo próprio catálogo do Bússola
        "ok",
        "baixo",
        "ruptura",
        "reposicao",
    }
)
_FALSOS = frozenset({"0", "nao", "n", "false", "f", "no", "inativo", "inativa"})
_DECIMAL_INTEIRO_EXCEL = re.compile(r"^(\d+)\.0+$")


class AcaoLinhaImportacao(StrEnum):
    CRIAR = "CRIAR"
    ATUALIZAR = "ATUALIZAR"
    IGNORAR = "IGNORAR"
    ERRO = "ERRO"


@dataclass(frozen=True, slots=True)
class LinhaProdutoImportacao:
    numero_linha: int
    acao: AcaoLinhaImportacao
    codigo: str
    descricao: str
    preco_centavos: int = 0
    custo_centavos: int = 0
    categoria: str = ""
    unidade: Unidade = Unidade.UN
    codigo_barras: str | None = None
    estoque_minimo_milesimos: int = 0
    ponto_pedido_milesimos: int = 0
    estoque_inicial_milesimos: int = 0
    fornecedor: str = ""
    ncm: str = ""
    garantia_dias: int = 0
    ativo: bool = True
    produto_existente_id: str | None = None
    mensagem: str = ""


@dataclass(frozen=True, slots=True)
class PreviaImportacao:
    arquivo: str
    colunas_reconhecidas: tuple[str, ...]
    colunas_ignoradas: tuple[str, ...]
    linhas: tuple[LinhaProdutoImportacao, ...]

    @property
    def total(self) -> int:
        return len(self.linhas)

    @property
    def criar(self) -> int:
        return sum(1 for ln in self.linhas if ln.acao is AcaoLinhaImportacao.CRIAR)

    @property
    def atualizar(self) -> int:
        return sum(1 for ln in self.linhas if ln.acao is AcaoLinhaImportacao.ATUALIZAR)

    @property
    def ignorar(self) -> int:
        return sum(1 for ln in self.linhas if ln.acao is AcaoLinhaImportacao.IGNORAR)

    @property
    def erros(self) -> int:
        return sum(1 for ln in self.linhas if ln.acao is AcaoLinhaImportacao.ERRO)

    @property
    def tem_erros(self) -> bool:
        return self.erros > 0

    def formatar_resumo(self) -> str:
        return (
            f"{self.total} linha(s): {self.criar} novo(s), {self.atualizar} atualizar, "
            f"{self.ignorar} ignorado(s), {self.erros} erro(s)."
        )


@dataclass(frozen=True, slots=True)
class ResultadoImportacao:
    arquivo: str
    criados: int
    atualizados: int
    ignorados: int
    erros_pulados: int
    movimentos_estoque: int


def _limpar_inteiro_excel(valor: str) -> str:
    limpo = valor.strip()
    match = _DECIMAL_INTEIRO_EXCEL.match(limpo)
    return match.group(1) if match else limpo


def _interpretar_bool(valor: str) -> bool:
    bruto = valor.strip()
    if not bruto:
        return True
    decomposto = unicodedata.normalize("NFKD", bruto)
    chave = "".join(c for c in decomposto if not unicodedata.combining(c)).lower()
    if chave in _VERDADEIROS:
        return True
    if chave in _FALSOS:
        return False
    raise ErroValidacao(f"Valor inválido em 'ativo': {valor!r} (use SIM ou NAO).")


def _interpretar_garantia(valor: str) -> int:
    bruto = _limpar_inteiro_excel(valor)
    if not bruto:
        return 0
    if not bruto.isdigit():
        raise ErroValidacao(f"Garantia em dias inválida: {valor!r} (informe número inteiro).")
    return int(bruto)


def _interpretar_unidade(valor: str) -> Unidade:
    bruto = valor.strip().upper()
    if not bruto:
        return Unidade.UN
    try:
        return Unidade(bruto)
    except ValueError as exc:
        validas = ", ".join(u.value for u in Unidade)
        raise ErroValidacao(f"Unidade inválida: {valor!r} (aceitas: {validas}).") from exc


def _interpretar_quantidade(valor: str, *, unidade: Unidade, rotulo: str) -> int:
    bruto = valor.strip()
    if not bruto:
        return 0
    if not unidade.fracionavel:
        bruto = _limpar_inteiro_excel(bruto)
    try:
        return Quantidade.de_unidades(bruto, escala=unidade.escala).milesimos
    except ErroValidacao as exc:
        raise ErroValidacao(f"{rotulo}: {exc}") from exc


def _mapear_colunas(cabecalho: tuple[str, ...]) -> tuple[dict[str, int], tuple[str, ...]]:
    mapa: dict[str, int] = {}
    ignoradas: list[str] = []
    for idx, coluna in enumerate(cabecalho):
        if not coluna.strip():
            continue
        chave = normalizar_chave_coluna(coluna)
        canonico = SINONIMOS_COLUNAS.get(chave)
        if canonico and canonico not in mapa:
            mapa[canonico] = idx
        else:
            ignoradas.append(coluna)
    faltando = [col for col in COLUNAS_OBRIGATORIAS if col not in mapa]
    if faltando:
        raise ErroValidacao(
            "Coluna(s) obrigatória(s) ausente(s) na planilha: "
            f"{', '.join(faltando)}. "
            "Use o modelo CSV (bussola importar-produtos --modelo modelo.csv) como referência."
        )
    return mapa, tuple(ignoradas)


class ServicoImportacaoProdutos:
    def __init__(self, contexto: Contexto) -> None:
        self.ctx = contexto

    def simular(
        self,
        *,
        operador: Usuario,
        caminho: Path,
        atualizar_existentes: bool = False,
    ) -> PreviaImportacao:
        """Lê e valida a planilha inteira sem gravar nada no banco."""
        operador.exigir(Acao.CADASTRO_PRODUTO)
        alvo = Path(caminho)
        planilha = ler_planilha(alvo)
        mapa, ignoradas = _mapear_colunas(planilha.cabecalho)

        eans_no_banco: dict[str, str] = {
            str(row["codigo_barras"]): str(row["id"])
            for row in self.ctx.conexao.execute(
                "SELECT id, codigo_barras FROM produtos "
                "WHERE codigo_barras IS NOT NULL AND codigo_barras <> ''"
            ).fetchall()
        }
        codigos_vistos: dict[str, int] = {}
        eans_vistos: dict[str, int] = {}
        linhas_resultado: list[LinhaProdutoImportacao] = []

        def pegar(valores: tuple[str, ...], campo: str) -> str:
            idx = mapa.get(campo)
            if idx is None or idx >= len(valores):
                return ""
            return valores[idx].strip()

        for num_linha, valores in planilha.linhas:
            codigo = _limpar_inteiro_excel(pegar(valores, "codigo"))
            descricao = pegar(valores, "descricao")
            try:
                if not codigo:
                    raise ErroValidacao("Código do produto é obrigatório.")
                chave_cod = codigo.casefold()
                if chave_cod in codigos_vistos:
                    raise ErroValidacao(
                        f"Código {codigo!r} repetido na planilha "
                        f"(já aparece na linha {codigos_vistos[chave_cod]})."
                    )
                codigos_vistos[chave_cod] = num_linha

                preco_txt = pegar(valores, "preco")
                preco = Dinheiro.de_texto(preco_txt).centavos
                custo_txt = pegar(valores, "custo")
                custo = Dinheiro.de_texto(custo_txt).centavos if custo_txt else 0
                unidade = _interpretar_unidade(pegar(valores, "unidade"))
                ean_bruto = _limpar_inteiro_excel(pegar(valores, "codigo_barras"))
                codigo_barras = ean_bruto or None
                minimo = _interpretar_quantidade(
                    pegar(valores, "estoque_minimo"), unidade=unidade, rotulo="Estoque mínimo"
                )
                ponto = _interpretar_quantidade(
                    pegar(valores, "ponto_pedido"), unidade=unidade, rotulo="Ponto de pedido"
                )
                inicial = _interpretar_quantidade(
                    pegar(valores, "estoque_inicial"), unidade=unidade, rotulo="Estoque inicial"
                )
                categoria = pegar(valores, "categoria")
                fornecedor = pegar(valores, "fornecedor")
                ncm = _limpar_inteiro_excel(pegar(valores, "ncm"))
                garantia = _interpretar_garantia(pegar(valores, "garantia_dias"))
                ativo = _interpretar_bool(pegar(valores, "ativo"))

                # Validação completa de domínio (código, descrição, preço > 0, custo >= 0, EAN, garantia).
                Produto(
                    codigo=codigo,
                    descricao=descricao,
                    preco=preco,
                    custo=custo,
                    categoria=categoria,
                    unidade=unidade,
                    codigo_barras=codigo_barras,
                    estoque_minimo_milesimos=minimo,
                    ponto_pedido_milesimos=ponto,
                    fornecedor=fornecedor,
                    ncm=ncm,
                    ativo=ativo,
                    garantia_dias=garantia,
                )

                if codigo_barras:
                    if codigo_barras in eans_vistos:
                        raise ErroValidacao(
                            f"Código de barras {codigo_barras!r} repetido na planilha "
                            f"(linha {eans_vistos[codigo_barras]})."
                        )
                    eans_vistos[codigo_barras] = num_linha

                existente: Produto | None
                try:
                    existente = self.ctx.produtos.por_codigo(codigo)
                except ErroNaoEncontrado:
                    existente = None

                if codigo_barras and codigo_barras in eans_no_banco:
                    dono_id = eans_no_banco[codigo_barras]
                    if existente is None or dono_id != existente.id:
                        raise ErroValidacao(
                            f"Código de barras {codigo_barras!r} já pertence a outro produto cadastrado."
                        )

                if existente is None:
                    acao = AcaoLinhaImportacao.CRIAR
                    msg = (
                        "Novo produto + saldo inicial"
                        if inicial > 0
                        else "Novo produto"
                    )
                elif atualizar_existentes:
                    acao = AcaoLinhaImportacao.ATUALIZAR
                    msg = (
                        "Atualiza cadastro (saldo inicial ignorado em item existente)"
                        if inicial > 0
                        else "Atualiza cadastro"
                    )
                else:
                    acao = AcaoLinhaImportacao.IGNORAR
                    msg = "Já cadastrado (marque atualizar para sobrescrever)"

                linhas_resultado.append(
                    LinhaProdutoImportacao(
                        numero_linha=num_linha,
                        acao=acao,
                        codigo=codigo,
                        descricao=descricao,
                        preco_centavos=preco,
                        custo_centavos=custo,
                        categoria=categoria,
                        unidade=unidade,
                        codigo_barras=codigo_barras,
                        estoque_minimo_milesimos=minimo,
                        ponto_pedido_milesimos=ponto,
                        estoque_inicial_milesimos=inicial,
                        fornecedor=fornecedor,
                        ncm=ncm,
                        garantia_dias=garantia,
                        ativo=ativo,
                        produto_existente_id=existente.id if existente else None,
                        mensagem=msg,
                    )
                )
            except ErroValidacao as exc:
                linhas_resultado.append(
                    LinhaProdutoImportacao(
                        numero_linha=num_linha,
                        acao=AcaoLinhaImportacao.ERRO,
                        codigo=codigo,
                        descricao=descricao,
                        mensagem=str(exc),
                    )
                )

        return PreviaImportacao(
            arquivo=alvo.name,
            colunas_reconhecidas=tuple(mapa.keys()),
            colunas_ignoradas=ignoradas,
            linhas=tuple(linhas_resultado),
        )

    def aplicar(
        self,
        *,
        operador: Usuario,
        caminho: Path,
        atualizar_existentes: bool = False,
        ignorar_erros: bool = False,
    ) -> ResultadoImportacao:
        """Executa a importação em transação atômica com registro de auditoria."""
        operador.exigir(Acao.CADASTRO_PRODUTO)
        previa = self.simular(
            operador=operador,
            caminho=caminho,
            atualizar_existentes=atualizar_existentes,
        )
        if previa.tem_erros and not ignorar_erros:
            primeira = next(ln for ln in previa.linhas if ln.acao is AcaoLinhaImportacao.ERRO)
            raise ErroValidacao(
                f"Importação cancelada: {previa.erros} linha(s) com erro "
                f"(primeiro erro na linha {primeira.numero_linha}: {primeira.mensagem}). "
                "Corrija a planilha ou use a opção de ignorar erros."
            )

        criados = 0
        atualizados = 0
        ignorados = 0
        erros_pulados = 0
        movimentos = 0
        agora = self.ctx.agora()
        agora_iso = agora.isoformat()
        data_negocio = self.ctx.relogio.data_negocio()

        with self.ctx.em_transacao():
            for item in previa.linhas:
                if item.acao is AcaoLinhaImportacao.ERRO:
                    erros_pulados += 1
                    continue
                if item.acao is AcaoLinhaImportacao.IGNORAR:
                    ignorados += 1
                    continue
                if item.acao is AcaoLinhaImportacao.CRIAR:
                    novo = Produto(
                        codigo=item.codigo,
                        descricao=item.descricao,
                        preco=item.preco_centavos,
                        custo=item.custo_centavos,
                        categoria=item.categoria,
                        unidade=item.unidade,
                        codigo_barras=item.codigo_barras,
                        estoque_minimo_milesimos=item.estoque_minimo_milesimos,
                        ponto_pedido_milesimos=item.ponto_pedido_milesimos,
                        fornecedor=item.fornecedor,
                        ncm=item.ncm,
                        ativo=item.ativo,
                        garantia_dias=item.garantia_dias,
                    )
                    salvo = self.ctx.produtos.criar(novo, criado_em=agora_iso)
                    criados += 1
                    if item.estoque_inicial_milesimos > 0:
                        self.ctx.estoque.inserir_movimento(
                            produto_id=salvo.id,
                            tipo=TipoMovimentoEstoque.ENTRADA,
                            quantidade_milesimos_assinada=item.estoque_inicial_milesimos,
                            criado_em=agora,
                            origem_tipo="IMPORTACAO",
                            origem_id=operador.id,
                            motivo=f"Saldo inicial da importação ({previa.arquivo})",
                            custo_unitario=Dinheiro(item.custo_centavos),
                        )
                        movimentos += 1
                elif item.acao is AcaoLinhaImportacao.ATUALIZAR and item.produto_existente_id:
                    atual = self.ctx.produtos.por_id(item.produto_existente_id)
                    colunas = set(previa.colunas_reconhecidas)
                    atualizado = replace(
                        atual,
                        descricao=item.descricao,
                        preco=item.preco_centavos,
                        custo=item.custo_centavos if "custo" in colunas else atual.custo,
                        categoria=item.categoria if "categoria" in colunas else atual.categoria,
                        unidade=item.unidade if "unidade" in colunas else atual.unidade,
                        codigo_barras=(
                            item.codigo_barras if "codigo_barras" in colunas else atual.codigo_barras
                        ),
                        estoque_minimo_milesimos=(
                            item.estoque_minimo_milesimos
                            if "estoque_minimo" in colunas
                            else atual.estoque_minimo_milesimos
                        ),
                        ponto_pedido_milesimos=(
                            item.ponto_pedido_milesimos
                            if "ponto_pedido" in colunas
                            else atual.ponto_pedido_milesimos
                        ),
                        fornecedor=item.fornecedor if "fornecedor" in colunas else atual.fornecedor,
                        ncm=item.ncm if "ncm" in colunas else atual.ncm,
                        ativo=item.ativo if "ativo" in colunas else atual.ativo,
                        garantia_dias=(
                            item.garantia_dias if "garantia_dias" in colunas else atual.garantia_dias
                        ),
                    )
                    if atualizado != atual:
                        self.ctx.produtos.atualizar(atualizado, atualizado_em=agora_iso)
                        atualizados += 1
                    else:
                        ignorados += 1

            if criados > 0 or atualizados > 0:
                self.ctx.auditoria.registrar(
                    EventoAuditoria(
                        acao=AcaoAuditoria.PRODUTOS_IMPORTADOS,
                        criado_em_utc=agora,
                        data_negocio=data_negocio,
                        ator_id=operador.id,
                        entidade="produto",
                        entidade_id=previa.arquivo,
                        depois={
                            "arquivo": previa.arquivo,
                            "criados": criados,
                            "atualizados": atualizados,
                            "ignorados": ignorados,
                            "erros_pulados": erros_pulados,
                            "movimentos_estoque": movimentos,
                            "atualizar_existentes": atualizar_existentes,
                        },
                        motivo=f"Importação de planilha de produtos ({previa.arquivo})",
                    )
                )

        return ResultadoImportacao(
            arquivo=previa.arquivo,
            criados=criados,
            atualizados=atualizados,
            ignorados=ignorados,
            erros_pulados=erros_pulados,
            movimentos_estoque=movimentos,
        )


__all__ = [
    "COLUNAS_OBRIGATORIAS",
    "SINONIMOS_COLUNAS",
    "AcaoLinhaImportacao",
    "LinhaProdutoImportacao",
    "PreviaImportacao",
    "ResultadoImportacao",
    "ServicoImportacaoProdutos",
    "escrever_modelo_csv",
]
