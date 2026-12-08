# Checklist de publicação no GitHub

> **Projeto:** Bússola Sistema PDV Open Source
> **Repositório:** <https://github.com/davidcreator/bussolapdv>
> **Estado atual:** **publicado** — primeira pré-release multiplataforma publicada em `v0.15.1` (2026-12-07); linha atual em **`v0.16.0` (Beta)**.

## Itens concluídos
- [x] Nome oficial definido: **Bússola Sistema PDV Open Source** (`davidcreator/bussolapdv`).
- [x] Licença `GPL-2.0-or-later` declarada em `LICENSE`, `pyproject.toml`, `NOTICE.md` e `README.md`.
- [x] Titularidade e aviso de terceiros preenchidos em [`NOTICE.md`](../NOTICE.md) (`Copyright (C) 2026 David Lima de Almeida`).
- [x] Política de divulgação de vulnerabilidades atualizada em [`SECURITY.md`](../SECURITY.md) (`contato@davidalmeida.xyz` + GitHub Security Advisories).
- [x] Guia de contribuição publicado em [`CONTRIBUINDO.md`](../CONTRIBUINDO.md) (com ponte em [`CONTRIBUTING.md`](../CONTRIBUTING.md)).
- [x] Ausência de dados reais, segredos ou bancos de produção; pastas legadas (`compactados/`, `py/`, `uploads/`) removidas na `v0.16.0`.
- [x] CI ativo (`.github/workflows/ci.yml`: `ruff`, `mypy`, `pytest` em Python 3.12 e 3.13).
- [x] Builds nativos multiplataforma (`windows.yml`, `pacotes.yml`) e publicação unificada (`release.yml`) com `SHA256SUMS.txt` e categorização `.github/release.yml`.
- [x] Proteção em `windows.yml` para não sobrescrever `SHA256SUMS.txt` de releases já publicadas.

## Itens contínuos / recomendados para o mantenedor
- [ ] Confirmar na interface do GitHub que **Private vulnerability reporting** está ativado em *Settings → Code security*.
- [ ] Configurar regra de proteção da branch `main` exigindo CI verde (`ci.yml`) antes de *merge*.
- [ ] Revisar *templates* de *issue* e *Pull Request* conforme chegarem relatos da fase Beta.
- [ ] Avaliar certificado de assinatura digital (Authenticode / Apple Developer) antes da `v1.0.0`.
