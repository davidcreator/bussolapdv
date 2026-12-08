"""Leitura de planilhas (`.csv` e `.xlsx`) usando apenas a biblioteca padrão."""

from .planilha import COLUNAS_MODELO, PlanilhaLida, escrever_modelo_csv, ler_planilha

__all__ = [
    "COLUNAS_MODELO",
    "PlanilhaLida",
    "escrever_modelo_csv",
    "ler_planilha",
]
