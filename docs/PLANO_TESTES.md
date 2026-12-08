# Plano de testes e critérios de aceite

> **Projeto:** Bússola Sistema PDV Open Source
> **Estado atual:** **suíte automatizada ativa (Beta `v0.16.0`)** — executada no CI (`.github/workflows/ci.yml`, Python 3.12 e 3.13, `QT_QPA_PLATFORM=offscreen`), além de testes de fumaça dos pacotes nativos em Windows, Linux e macOS.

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

## Aceite manual em hardware real (pendente para `v1.0.0`)
- [ ] Impressão física em bobina térmica 58 mm e 80 mm (USB/rede) e folha A4 ([`docs/IMPRESSAO.md`](IMPRESSAO.md), seção 4).
- [ ] Conferência visual em máquina Windows física com DPI 100%, 125% e 150% (`P12`).
- [ ] Teste de leitor de código de barras USB (*keyboard wedge*) no balcão do PDV.
- [ ] Simulação de queda de energia / fechamento abrupto com verificação de `PRAGMA integrity_check` e restauração do último backup.
- [ ] Operação piloto de 2–4 semanas em 1 caixa com fechamento diário real.
