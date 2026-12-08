# Roadmap

> **Projeto:** Bússola Sistema PDV Open Source
> **Estado atual:** **`v1.0.1` (Estável / `Latest`)** — controle interno offline, 1 caixa, sem emissão fiscal ([ADR-029](DECISOES.md)).

## Ciclo `v1.0.0` concluído (v0.1.0 → v0.16.0 Beta → v1.0.0 Estável)

1. [x] Escopo e arquitetura definidos ([`docs/DECISOES.md`](DECISOES.md), ADRs 001–036; ADR-029 sem emissão fiscal).
2. [x] Código modular (`dominio/`, `aplicacao/`, `infra/`, `ui/`), 6 migrações SQLite (`0001`–`0006`) e CI (Python 3.12/3.13, `ruff`, `mypy`, `pytest`).
3. [x] Autenticação Argon2id, 5 perfis hierárquicos, permissões configuráveis, recuperação local auditada do Admin Master (`bussola recuperar-master`, P11), parâmetros, marca/temas, produtos e clientes.
4. [x] Estoque por movimentos assinados, entradas de fornecedor com rateio de frete, ajustes com dupla autorização e turnos de caixa.
5. [x] Frente PDV atômica com pagamentos divididos (dinheiro/troco, PIX, cartão, crediário), idempotência e testes de falha.
6. [x] Crediário com parcelas, baixas parciais, limites, encargos opcionais (ADR-033), cancelamentos e devoluções (v0.13.0).
7. [x] Trilha de auditoria *append-only* com cadeia SHA-256, fechamento do dia, exportação XLSX/PDF, impressão (58/80 mm e A4) e manual HTML embutido.
8. [x] Backup verificado (local + S3/Azure opcionais), importação de produtos CSV/XLSX com prévia (`P10`), pacotes nativos Windows (`.exe`/`.msi`/`.zip`), Linux (`.tar.gz`) e macOS (`.dmg`/`.zip`) com `SHA256SUMS.txt` unificado.
9. [x] Validação em campo da Beta `v0.16.0` (impressão 58/80 mm e A4, Windows DPI 100/125/150%, leitor USB, importação CSV/XLSX, backup/restauração) e formalização dos padrões operacionais (`P3`–`P6`, `P12`, `P15`).
10. [x] Promoção para **`v1.0.0` (Estável / `Latest`)** com esquema SQLite congelado para upgrades compatíveis.

## Ciclo `v1.0.1` concluído (manutenção — `2026-12-08`)

1. [x] Correção do instalador Windows `.msi`: `Scope="perUser"` → `"perMachine"` (`P17`), eliminando os diálogos “Erro: 5” (`D:\Config.Msi\*.rbf`, `ACCESS_DENIED` no rollback) na desinstalação — Program Files x64 com UAC, `HKLM`, atalhos para todos os usuários. Instalação por usuário sem UAC mantida no `.exe` (Inno Setup). Ver `docs/releases/v1.0.1.md`.

## Evoluções opcionais futuras (linha `v1.x`)

- [ ] **Backup criptografado por senha (`P9`)** para proteger cópias em pendrive/nuvem.
- [ ] **Assinatura digital de instaladores** (Authenticode no Windows / Apple Developer no macOS) para eliminar avisos de SmartScreen/Gatekeeper.
- [ ] **Vale-crédito em devoluções (`P15`)** como opção configurável além do abatimento em parcelas.
- [ ] **Melhorias de multi-caixa** (tokens individuais por terminal e relatório por caixa).
- [ ] **Atualização de Actions no CI** para *runtime* Node.js 24 (`actions/checkout`, `actions/setup-python`).

> **Fora de escopo desta linha:** emissão fiscal (NFC-e/NF-e/SAT — ADR-029 / `P13`) e
> integração TEF/adquirente de cartão.
