"""Diálogo de importação de produtos por planilha (`.csv` ou `.xlsx`) com prévia."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..aplicacao.contexto import Contexto
from ..aplicacao.importacao import (
    AcaoLinhaImportacao,
    PreviaImportacao,
    ResultadoImportacao,
    ServicoImportacaoProdutos,
    escrever_modelo_csv,
)
from ..dominio.dinheiro import Dinheiro
from ..dominio.erros import ErroBussola
from ..dominio.usuario import Usuario
from .tema import cor_da_tonalidade
from .widgets import ajustar_colunas, preparar_tabela

_TONALIDADE_ACAO = {
    AcaoLinhaImportacao.CRIAR: "sucesso",
    AcaoLinhaImportacao.ATUALIZAR: "primaria",
    AcaoLinhaImportacao.IGNORAR: "alerta",
    AcaoLinhaImportacao.ERRO: "erro",
}


class DialogoImportarProdutos(QDialog):
    """Pré-visualiza e importa um catálogo `.csv` ou `.xlsx` em transação única."""

    def __init__(
        self,
        contexto: Contexto,
        usuario: Usuario,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.ctx = contexto
        self.usuario = usuario
        self.servico = ServicoImportacaoProdutos(contexto)
        self.caminho: Path | None = None
        self.previa: PreviaImportacao | None = None
        self.resultado: ResultadoImportacao | None = None

        self.setWindowTitle("Importar produtos (CSV / Excel)")
        self.resize(860, 520)

        raiz = QVBoxLayout(self)
        raiz.setSpacing(10)

        ajuda = QLabel(
            "Escolha uma planilha .csv (separada por ';' ou ',') ou .xlsx com as colunas "
            "obrigatórias codigo, descricao e preco. Nada é gravado antes de você conferir "
            "a prévia e clicar em Importar."
        )
        ajuda.setWordWrap(True)
        raiz.addWidget(ajuda)

        barra_arquivo = QHBoxLayout()
        self.botao_escolher = QPushButton("Escolher planilha…")
        self.botao_escolher.setObjectName("primario")
        self.botao_escolher.clicked.connect(self._escolher_arquivo)
        barra_arquivo.addWidget(self.botao_escolher)

        self.botao_modelo = QPushButton("Salvar modelo CSV…")
        self.botao_modelo.setObjectName("secundario")
        self.botao_modelo.clicked.connect(self._salvar_modelo)
        barra_arquivo.addWidget(self.botao_modelo)

        self.rotulo_arquivo = QLabel("Nenhum arquivo selecionado")
        barra_arquivo.addWidget(self.rotulo_arquivo, 1)
        raiz.addLayout(barra_arquivo)

        barra_opcoes = QHBoxLayout()
        self.check_atualizar = QCheckBox("Atualizar produtos já cadastrados (mesmo código)")
        self.check_atualizar.toggled.connect(self._recarregar_previa)
        barra_opcoes.addWidget(self.check_atualizar)

        self.check_ignorar_erros = QCheckBox("Ignorar linhas com erro e importar as válidas")
        self.check_ignorar_erros.toggled.connect(self._atualizar_estado_botao)
        barra_opcoes.addWidget(self.check_ignorar_erros)
        barra_opcoes.addStretch(1)
        raiz.addLayout(barra_opcoes)

        self.tabela = QTableWidget(0, 6)
        self.tabela.setHorizontalHeaderLabels(
            ["Linha", "Ação", "Código", "Descrição", "Preço", "Detalhe / Erro"]
        )
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setAlternatingRowColors(True)
        preparar_tabela(self.tabela)
        ajustar_colunas(self.tabela, 5)
        raiz.addWidget(self.tabela, 1)

        self.rotulo_resumo = QLabel("Selecione uma planilha para validar as linhas.")
        self.rotulo_resumo.setWordWrap(True)
        raiz.addWidget(self.rotulo_resumo)

        rodape = QHBoxLayout()
        rodape.addStretch(1)
        self.botao_fechar = QPushButton("Fechar")
        self.botao_fechar.setObjectName("secundario")
        self.botao_fechar.clicked.connect(self.reject)
        rodape.addWidget(self.botao_fechar)

        self.botao_importar = QPushButton("Importar")
        self.botao_importar.setObjectName("primario")
        self.botao_importar.setEnabled(False)
        self.botao_importar.clicked.connect(self._importar)
        rodape.addWidget(self.botao_importar)
        raiz.addLayout(rodape)

    def carregar_arquivo(self, caminho: Path) -> None:
        """Carrega e simula a planilha indicada (também usado em testes automatizados)."""
        self.caminho = Path(caminho)
        self.rotulo_arquivo.setText(self.caminho.name)
        self._recarregar_previa()

    def _escolher_arquivo(self) -> None:
        selecionado, _filtro = QFileDialog.getOpenFileName(
            self,
            "Selecionar planilha de produtos",
            "",
            "Planilhas (*.csv *.xlsx);;CSV (*.csv);;Excel (*.xlsx)",
        )
        if selecionado:
            self.carregar_arquivo(Path(selecionado))

    def _salvar_modelo(self) -> None:
        destino, _filtro = QFileDialog.getSaveFileName(
            self,
            "Salvar planilha modelo CSV",
            "modelo_produtos_bussola.csv",
            "CSV (*.csv)",
        )
        if not destino:
            return
        try:
            salvo = escrever_modelo_csv(Path(destino))
        except OSError as exc:
            QMessageBox.warning(self, "Erro ao salvar modelo", str(exc))
            return
        self.rotulo_resumo.setText(f"Modelo salvo em: {salvo}")

    def _recarregar_previa(self) -> None:
        if self.caminho is None:
            return
        try:
            previa = self.servico.simular(
                operador=self.usuario,
                caminho=self.caminho,
                atualizar_existentes=self.check_atualizar.isChecked(),
            )
        except ErroBussola as exc:
            self.previa = None
            self.tabela.setRowCount(0)
            self.rotulo_resumo.setText(f"Erro ao ler planilha: {exc}")
            self._atualizar_estado_botao()
            return

        self.previa = previa
        self.tabela.setRowCount(len(previa.linhas))
        for idx, item in enumerate(previa.linhas):
            preco_txt = (
                Dinheiro(item.preco_centavos).formatado()
                if item.acao is not AcaoLinhaImportacao.ERRO
                else "—"
            )
            valores = [
                str(item.numero_linha),
                item.acao.value,
                item.codigo,
                item.descricao,
                preco_txt,
                item.mensagem,
            ]
            for col, texto in enumerate(valores):
                celula = QTableWidgetItem(texto)
                if col in (0, 4):
                    celula.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                    )
                if col == 1:
                    celula.setForeground(QColor(cor_da_tonalidade(_TONALIDADE_ACAO[item.acao])))
                self.tabela.setItem(idx, col, celula)

        extras = ""
        if previa.colunas_ignoradas:
            extras = f" · Colunas ignoradas: {', '.join(previa.colunas_ignoradas)}"
        self.rotulo_resumo.setText(f"{previa.formatar_resumo()}{extras}")
        self._atualizar_estado_botao()

    def _atualizar_estado_botao(self) -> None:
        if self.previa is None:
            self.botao_importar.setEnabled(False)
            return
        ha_alteracao = (self.previa.criar + self.previa.atualizar) > 0
        bloqueado_por_erro = self.previa.tem_erros and not self.check_ignorar_erros.isChecked()
        self.botao_importar.setEnabled(ha_alteracao and not bloqueado_por_erro)

    def _importar(self) -> None:
        if self.caminho is None:
            return
        try:
            self.resultado = self.servico.aplicar(
                operador=self.usuario,
                caminho=self.caminho,
                atualizar_existentes=self.check_atualizar.isChecked(),
                ignorar_erros=self.check_ignorar_erros.isChecked(),
            )
        except ErroBussola as exc:
            QMessageBox.warning(self, "Não foi possível importar", str(exc))
            return
        self.accept()
