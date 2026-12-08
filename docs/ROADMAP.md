# Roadmap

> **Projeto:** Bússola Sistema PDV Open Source
> **Estado atual:** **`v0.16.0` (Beta)** — controle interno offline, 1 caixa, sem emissão fiscal ([ADR-029](DECISOES.md)).

## Etapas concluídas (v0.1.0 → v0.16.0 Beta)

1. [x] Escopo e arquitetura definidos ([`docs/DECISOES.md`](DECISOES.md), ADRs 001–036; ADR-029 sem emissão fiscal).
2. [x] Código modular (`dominio/`, `aplicacao/`, `infra/`, `ui/`), 6 migrações SQLite (`0001`–`0006`) e CI (Python 3.12/3.13, `ruff`, `mypy`, `pytest`).
3. [x] Autenticação Argon2id, 5 perfis hierárquicos, permissões configuráveis, recuperação local auditada do Admin Master (`bussola recuperar-master`, P11), parâmetros, marca/temas, produtos e clientes.
4. [x] Estoque por movimentos assinados, entradas de fornecedor com rateio de frete, ajustes com dupla autorização e turnos de caixa.
5. [x] Frente PDV atômica com pagamentos divididos (dinheiro/troco, PIX, cartão, crediário), idempotência e testes de falha.
6. [x] Crediário com parcelas, baixas parciais, limites, encargos opcionais (ADR-033), cancelamentos e devoluções (v0.13.0).
7. [x] Trilha de auditoria *append-only* com cadeia SHA-256, fechamento do dia, exportação XLSX/PDF, impressão (58/80 mm e A4) e manual HTML embutido.
8. [x] Backup verificado (local + S3/Azure opcionais), **importação de produtos CSV/XLSX com prévia (P10)**, pacotes nativos Windows (`.exe`/`.msi`/`.zip`), Linux (`.tar.gz`) e macOS (`.dmg`/`.zip`) com `SHA256SUMS.txt` unificado (`v0.15.1`+).

## Próximas metas (Beta → `v1.0.0-rc.1` → `v1.0.0`)

9. [ ] **Validação em campo (pré-RC / `v1.0.0-rc.1`):**
   - Teste real em impressora térmica USB/rede (58/80 mm) e folha A4 ([`docs/IMPRESSAO.md`](IMPRESSAO.md)).
   - Teste visual em máquina Windows física com escalas DPI 100%, 125% e 150% (`P12`).
   - Piloto de 2 a 4 semanas em loja/bazar real (controle interno, backup diário e restauração testada).
   - Fechar decisões operacionais locais (`P3` encargos, `P4` limites de desconto, `P5` estoque negativo, `P6` retenção LGPD, `P9` criptografia de backup, `P15` crédito de devolução).
10. [ ] **Publicação estável `v1.0.0`:**
    - Congelar formato de migrações SQLite (upgrade automático preservando dados desde a Beta).
    - Opcional: assinatura digital (Authenticode / Apple Developer) para eliminar avisos de SmartScreen/Gatekeeper.
    - Promover *Release* de *pré-release* para **Latest**.

> **Fora de escopo desta linha:** emissão fiscal (NFC-e/NF-e/SAT — ADR-029 / `P13`) e
> integração TEF/adquirente de cartão.
