"""Testes de importação de catálogo de produtos via CSV e XLSX (pendência P10)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from bussola_pdv.aplicacao.contexto import Contexto
from bussola_pdv.aplicacao.exportacao import ServicoExportacao
from bussola_pdv.aplicacao.importacao import (
    AcaoLinhaImportacao,
    ServicoImportacaoProdutos,
    escrever_modelo_csv,
)
from bussola_pdv.cli import main as cli_main
from bussola_pdv.dominio.auditoria import AcaoAuditoria
from bussola_pdv.dominio.erros import AutorizacaoNegada, ErroValidacao
from bussola_pdv.dominio.produto import Unidade
from bussola_pdv.infra.exportacao.xlsx import escrever as escrever_xlsx


def _criar_xlsx_shared_strings(destino: Path, linhas: list[list[tuple[str, str]]]) -> Path:
    """Monta um `.xlsx` mínimo com `sharedStrings` e referências explícitas (como Excel)."""
    strings: list[str] = []
    mapa_s: dict[str, int] = {}

    def idx_str(texto: str) -> int:
        if texto not in mapa_s:
            mapa_s[texto] = len(strings)
            strings.append(texto)
        return mapa_s[texto]

    rows_xml: list[str] = []
    for r_idx, celulas in enumerate(linhas, start=1):
        cels_xml: list[str] = []
        for col_letra, val in celulas:
            ref = f"{col_letra}{r_idx}"
            if val.startswith("#NUM:"):
                cels_xml.append(f'<c r="{ref}"><v>{val[5:]}</v></c>')
            else:
                cels_xml.append(f'<c r="{ref}" t="s"><v>{idx_str(val)}</v></c>')
        rows_xml.append(f'<row r="{r_idx}">{"".join(cels_xml)}</row>')

    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ss_items = "".join(f"<si><t>{s}</t></si>" for s in strings)
    with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "xl/workbook.xml",
            f'<workbook xmlns="{ns}" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Produtos" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            'Target="worksheets/sheet1.xml"/></Relationships>',
        )
        zf.writestr(
            "xl/sharedStrings.xml",
            f'<sst xmlns="{ns}" count="{len(strings)}" uniqueCount="{len(strings)}">{ss_items}</sst>',
        )
        zf.writestr(
            "xl/worksheets/sheet1.xml",
            f'<worksheet xmlns="{ns}"><sheetData>{"".join(rows_xml)}</sheetData></worksheet>',
        )
    return destino


class TestImportacaoCSV:
    def test_modelo_csv_e_utf8_bom_e_reimporta_sem_erros(self, cenario, tmp_path) -> None:
        modelo = escrever_modelo_csv(tmp_path / "modelo.csv")
        bruto = modelo.read_bytes()
        assert bruto.startswith(b"\xef\xbb\xbf")

        servico = ServicoImportacaoProdutos(cenario.ctx)
        previa = servico.simular(operador=cenario.admin, caminho=modelo)
        assert previa.tem_erros is False
        assert previa.criar == 2

        res = servico.aplicar(operador=cenario.admin, caminho=modelo)
        assert res.criados == 2
        assert res.movimentos_estoque == 2

        cam = cenario.ctx.produtos.por_codigo("CAM-001")
        assert cam.preco == 3500
        assert cam.custo == 1800
        assert cenario.ctx.produtos.saldos()[cam.id] == 12_000

        caf = cenario.ctx.produtos.por_codigo("CAF-500")
        assert caf.unidade is Unidade.KG
        assert caf.preco == 4290
        assert cenario.ctx.produtos.saldos()[caf.id] == 3_500

    def test_aceita_virgula_cp1252_sinonimos_e_dinheiro_sem_float(self, cenario, tmp_path) -> None:
        arq = tmp_path / "latin.csv"
        conteudo = (
            "SKU,Nome,Preço de venda,Preço de custo,UN,Grupo,Coluna Extra\n"
            'P-01,Sabão líquido 1L,"R$ 19,99","12,40",UN,Limpeza,ignorar\n'
            'P-02,Cesta básica especial,"1.234,56","0,05",CX,Alimentos,ok\n'
        )
        arq.write_bytes(conteudo.encode("cp1252"))

        servico = ServicoImportacaoProdutos(cenario.ctx)
        previa = servico.simular(operador=cenario.admin, caminho=arq)
        assert previa.tem_erros is False
        assert previa.colunas_ignoradas == ("Coluna Extra",)

        # Prévia não pode tocar no banco.
        codigos = {p.codigo for p in cenario.ctx.produtos.listar(apenas_ativos=False)}
        assert "P-01" not in codigos

        res = servico.aplicar(operador=cenario.admin, caminho=arq)
        assert res.criados == 2
        assert cenario.ctx.produtos.por_codigo("P-01").preco == 1999
        assert cenario.ctx.produtos.por_codigo("P-01").custo == 1240
        assert cenario.ctx.produtos.por_codigo("P-02").preco == 123456
        assert cenario.ctx.produtos.por_codigo("P-02").custo == 5

    def test_detecta_erros_e_garante_atomicidade(self, cenario, tmp_path) -> None:
        arq = tmp_path / "com_erros.csv"
        arq.write_text(
            "codigo;descricao;preco;unidade;codigo_barras;estoque_inicial\n"
            "OK-1;Produto válido;10,00;UN;;2\n"
            "OK-1;Código repetido;12,00;UN;;0\n"
            "ERR-PRECO;Sem preço;0,00;UN;;0\n"
            "ERR-UN;Unidade estranha;5,00;LITRO;;0\n"
            "ERR-FRAC;Unidade não fraciona;5,00;UN;;1,5\n"
            "ERR-EAN;EAN colidindo com A001;8,00;UN;7891234567895;0\n",
            encoding="utf-8",
        )
        servico = ServicoImportacaoProdutos(cenario.ctx)
        previa = servico.simular(operador=cenario.admin, caminho=arq)
        assert previa.criar == 1
        assert previa.erros == 5

        # Sem ignorar_erros, aborta tudo (rollback / não grava OK-1).
        with pytest.raises(ErroValidacao, match="Importação cancelada"):
            servico.aplicar(operador=cenario.admin, caminho=arq, ignorar_erros=False)
        codigos = {p.codigo for p in cenario.ctx.produtos.listar(apenas_ativos=False)}
        assert "OK-1" not in codigos

        # Com ignorar_erros=True, grava apenas OK-1 e registra auditoria íntegra.
        res = servico.aplicar(operador=cenario.admin, caminho=arq, ignorar_erros=True)
        assert res.criados == 1
        assert res.erros_pulados == 5
        assert res.movimentos_estoque == 1
        assert cenario.ctx.produtos.por_codigo("OK-1").preco == 1000

        eventos = cenario.ctx.auditoria.listar(acao=AcaoAuditoria.PRODUTOS_IMPORTADOS)
        assert len(eventos) == 1
        assert eventos[0].depois["criados"] == 1
        assert eventos[0].depois["erros_pulados"] == 5
        assert cenario.ctx.auditoria.verificar().integro is True

    def test_atualizar_preserva_colunas_ausentes_e_nao_duplica_saldo(self, cenario, tmp_path) -> None:
        saldo_antes = cenario.ctx.produtos.saldos()[cenario.produto_a.id]
        arq = tmp_path / "reajuste.csv"
        arq.write_text(
            "codigo;descricao;preco;estoque_inicial\n"
            "A001;Café 500 g especial;18,50;99\n",
            encoding="utf-8",
        )
        servico = ServicoImportacaoProdutos(cenario.ctx)

        # Sem atualizar_existentes -> IGNORAR.
        previa_ign = servico.simular(operador=cenario.admin, caminho=arq, atualizar_existentes=False)
        assert previa_ign.ignorar == 1
        assert previa_ign.linhas[0].acao is AcaoLinhaImportacao.IGNORAR

        # Com atualizar_existentes -> atualiza descrição/preço, preserva custo/categoria/EAN e saldo!
        res = servico.aplicar(operador=cenario.admin, caminho=arq, atualizar_existentes=True)
        assert res.atualizados == 1
        assert res.movimentos_estoque == 0

        prod = cenario.ctx.produtos.por_codigo("A001")
        assert prod.descricao == "Café 500 g especial"
        assert prod.preco == 1850
        assert prod.custo == 1000  # preservado
        assert prod.categoria == "Mercearia"  # preservado
        assert prod.codigo_barras == "7891234567895"  # preservado
        assert cenario.ctx.produtos.saldos()[prod.id] == saldo_antes

    def test_exige_permissao_cadastro_produto(self, cenario, tmp_path) -> None:
        arq = escrever_modelo_csv(tmp_path / "m.csv")
        servico = ServicoImportacaoProdutos(cenario.ctx)
        with pytest.raises(AutorizacaoNegada):
            servico.simular(operador=cenario.operador, caminho=arq)
        with pytest.raises(AutorizacaoNegada):
            servico.aplicar(operador=cenario.operador, caminho=arq)

    def test_valida_arquivo_inexistente_vazio_extensao_e_colunas(self, cenario, tmp_path) -> None:
        servico = ServicoImportacaoProdutos(cenario.ctx)
        with pytest.raises(ErroValidacao, match="não encontrado"):
            servico.simular(operador=cenario.admin, caminho=tmp_path / "sumiu.csv")

        vazio = tmp_path / "vazio.csv"
        vazio.write_bytes(b"")
        with pytest.raises(ErroValidacao, match="vazio"):
            servico.simular(operador=cenario.admin, caminho=vazio)

        txt = tmp_path / "dados.txt"
        txt.write_text("codigo;descricao;preco\n", encoding="utf-8")
        with pytest.raises(ErroValidacao, match="Formato não suportado"):
            servico.simular(operador=cenario.admin, caminho=txt)

        sem_preco = tmp_path / "sem_preco.csv"
        sem_preco.write_text("codigo;descricao\nX1;Item\n", encoding="utf-8")
        with pytest.raises(ErroValidacao, match="preco"):
            servico.simular(operador=cenario.admin, caminho=sem_preco)


class TestImportacaoXLSX:
    def test_le_xlsx_excel_com_shared_strings_e_celula_vazia(self, cenario, tmp_path) -> None:
        xlsx = _criar_xlsx_shared_strings(
            tmp_path / "produtos.xlsx",
            [
                [
                    ("A", "Código"),
                    ("B", "Descrição"),
                    ("C", "Categoria"),
                    ("D", "Preço"),
                    ("E", "EAN"),
                    ("F", "Estoque inicial"),
                ],
                # Categoria (C) omitida de propósito para testar alinhamento por referência!
                [
                    ("A", "X-100"),
                    ("B", "Caneca cerâmica 300ml"),
                    ("D", "#NUM:29.90"),
                    ("E", "#NUM:7891000100103.0"),
                    ("F", "#NUM:8.0"),
                ],
            ],
        )
        servico = ServicoImportacaoProdutos(cenario.ctx)
        res = servico.aplicar(operador=cenario.admin, caminho=xlsx)
        assert res.criados == 1
        assert res.movimentos_estoque == 1
        prod = cenario.ctx.produtos.por_codigo("X-100")
        assert prod.categoria == ""
        assert prod.preco == 2990
        assert prod.codigo_barras == "7891000100103"
        assert cenario.ctx.produtos.saldos()[prod.id] == 8_000

    def test_le_xlsx_exportado_pelo_proprio_bussola(self, cenario, tmp_path) -> None:
        rel = ServicoExportacao(cenario.ctx).relatorio_catalogo()
        destino = tmp_path / "catalogo_exportado.xlsx"
        escrever_xlsx(rel, destino)

        servico = ServicoImportacaoProdutos(cenario.ctx)
        previa = servico.simular(operador=cenario.admin, caminho=destino)
        assert previa.total >= 2
        assert previa.tem_erros is False
        assert previa.ignorar == previa.total

    def test_rejeita_xlsx_corrompido(self, cenario, tmp_path) -> None:
        ruim = tmp_path / "quebrado.xlsx"
        ruim.write_bytes(b"nao-e-um-zip")
        with pytest.raises(ErroValidacao, match="ZIP corrompido"):
            ServicoImportacaoProdutos(cenario.ctx).simular(operador=cenario.admin, caminho=ruim)


class TestImportacaoCLI:
    def test_cli_modelo_previa_e_aplicacao(self, tmp_path, capsys) -> None:
        modelo = tmp_path / "modelo.csv"
        assert cli_main(["importar-produtos", "--modelo", str(modelo)]) == 0
        assert modelo.is_file()

        banco = tmp_path / "cli.db"
        assert (
            cli_main(
                [
                    "init",
                    "--banco",
                    str(banco),
                    "--admin-login",
                    "admin",
                    "--senha",
                    "SenhaForte#2026",
                ]
            )
            == 0
        )
        capsys.readouterr()

        # Prévia sem --aplicar não grava nada.
        assert (
            cli_main(
                [
                    "importar-produtos",
                    "--banco",
                    str(banco),
                    "--arquivo",
                    str(modelo),
                    "--login",
                    "admin",
                ]
            )
            == 0
        )
        assert "nada foi gravado" in capsys.readouterr().out
        with Contexto.abrir(banco) as ctx:
            assert ctx.produtos.listar(apenas_ativos=False) == []

        # Com --aplicar grava os 2 itens do modelo.
        assert (
            cli_main(
                [
                    "importar-produtos",
                    "--banco",
                    str(banco),
                    "--arquivo",
                    str(modelo),
                    "--login",
                    "admin",
                    "--aplicar",
                ]
            )
            == 0
        )
        assert "2 novo(s)" in capsys.readouterr().out
        with Contexto.abrir(banco) as ctx:
            assert len(ctx.produtos.listar(apenas_ativos=False)) == 2


class TestImportacaoUI:
    def test_dialogo_e_botao_em_tela_produtos(self, cenario, tmp_path) -> None:
        pytest.importorskip("PySide6")
        from bussola_pdv.ui.importacao import DialogoImportarProdutos
        from bussola_pdv.ui.telas_consulta import TelaProdutos

        tela_op = TelaProdutos(cenario.ctx, cenario.operador)
        assert not hasattr(tela_op, "botao_importar")

        tela_adm = TelaProdutos(cenario.ctx, cenario.admin)
        assert tela_adm.botao_importar.text() == "Importar planilha"

        arq = tmp_path / "ui.csv"
        arq.write_text(
            "codigo;descricao;preco\n"
            "UI-1;Item da tela;14,90\n"
            "UI-ERR;Item sem preco;0,00\n",
            encoding="utf-8",
        )
        dlg = DialogoImportarProdutos(cenario.ctx, cenario.admin)
        dlg.carregar_arquivo(arq)
        assert dlg.tabela.rowCount() == 2
        assert dlg.botao_importar.isEnabled() is False

        dlg.check_ignorar_erros.setChecked(True)
        assert dlg.botao_importar.isEnabled() is True
        dlg._importar()
        assert dlg.resultado is not None
        assert dlg.resultado.criados == 1
        assert cenario.ctx.produtos.por_codigo("UI-1").preco == 1490
