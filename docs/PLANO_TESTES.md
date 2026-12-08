# Plano de testes e critérios de aceite

> **Projeto:** Bússola Sistema PDV Open Source
> **Estado atual:** **validado para `v1.0.1` (Estável)** — suíte automatizada verde no CI (`.github/workflows/ci.yml`, Python 3.12 e 3.13, `QT_QPA_PLATFORM=offscreen`), testes de fumaça dos pacotes nativos (Windows, Linux e macOS) e validação manual de campo confirmada pelo responsável em `2026-12-08`.

## Como executar localmente

```bash
make lint    # ruff check src tests
make tipos   # mypy src
make test    # pytest (suíte completa)
```

## Massa fictícia
Gerada via `bussola demo --banco dados/demo.db` (`src/bussola_pdv/infra/massa_demo.py`):
produtos em múltiplas categorias (incluindo item fracionável em `KG`, estoque normal, baixo
e ruptura), clientes fictícios, vendas com múltiplas formas de pagamento, cancelamento e
crediário com parcelas. Nenhum dado pessoal real é usado.

## Aceite funcional automatizado (✅ coberto no CI)
- [x] Venda em dinheiro com troco exato em centavos (`Dinheiro`, zero `float`).
- [x] Pagamento dividido (dinheiro + PIX + cartão) sem excedente; PIX/cartão pendente separado de confirmado.
- [x] Estoque insuficiente bloqueado ou excepcionalmente autorizado com registro em auditoria.
- [x] Desconto acima do limite do perfil exige autenticação de autorizador e grava auditoria.
- [x] Venda a prazo acima do limite ou com atraso bloqueado é recusada.
- [x] Cancelamento e devolução preservam a venda original, revertem estoque/dívida e evitam duplicidade.
- [x] Fechamento por forma, operador e turno concilia com faturamento líquido; recebimento de parcela antiga não infla faturamento do dia.
- [x] Diferença de caixa na conferência fica registrada com sinal correto e histórico.
- [x] Trilha de auditoria *append-only* com verificação da cadeia SHA-256.
- [x] Backup consistente com manifesto, verificação SHA-256 e restauração testada.
- [x] Importação CSV/XLSX de produtos com prévia, atomicidade, atualização seletiva e saldo inicial seguro (`tests/test_importacao_produtos.py`).
- [x] Recuperação local auditada do Admin Master bloqueada na API HTTP remota (`tests/test_recuperacao_master.py`).
- [x] Sincronismo de versão, instaladores `.exe`/`.msi` (instalação/desinstalação silenciosa preservando dados) e pacotes Linux/macOS.

## Aceite manual em hardware real (✅ confirmado pelo responsável em 2026-12-08)
> *Nota:* o ambiente de CI executa testes offscreen sem periféricos físicos; os itens abaixo
> foram validados externamente sobre a Beta `v0.16.0` e aprovados pelo mantenedor para a `v1.0.0`.

> **Nota (`2026-12-08`, `v1.0.1`):** a única mudança funcional da `v1.0.1` é o instalador Windows `.msi` (`Scope="perMachine"`); o código do app é idêntico ao da `v1.0.0`. A validação de campo registrada acima segue válida para a `v1.0.1`.

- [x] Impressão física em bobina térmica 58 mm e 80 mm (USB/rede) e folha A4 ([`docs/IMPRESSAO.md`](IMPRESSAO.md), seção 4).
- [x] Conferência visual em máquina Windows física com DPI 100%, 125% e 150% (`P12`).
- [x] Teste de leitor de código de barras USB (*keyboard wedge*) no balcão do PDV.
- [x] Validação de integridade (`PRAGMA integrity_check`), importação de planilha CSV/XLSX e restauração de backup.
- [x] Validação operacional de caixa e fechamento diário concluída com sucesso.
