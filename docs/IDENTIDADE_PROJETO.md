# Identidade do projeto

> **Projeto:** Bússola Sistema PDV Open Source

## Nome oficial
**Bússola Sistema PDV Open Source** é o nome de exibição definido para o projeto. Use a grafia com acento em títulos, documentação, tela inicial e comunicações.

## Identificadores técnicos
- Repositório GitHub: `davidcreator/bussolapdv` (`pyproject.toml`: `bussola-pdv`).
- Pacote Python/import: `bussola_pdv`.

## Marca e uso visual
A identidade visual oficial foi incorporada em `src/bussola_pdv/recursos/` (ver [ADR-028](DECISOES.md) e `src/bussola_pdv/recursos/__init__.py`), em tinta única azul-marinho **`#334476`** sobre fundo transparente:

- **Assinatura completa (horizontal):** `logo-bussola-pdv-completo.png` (3072×1352, matriz) e `logo_comercial.png` (1024×451, usada no login, primeiro uso e área administrativa).
- **Variante clara para tema escuro (documentação):** `docs/logo-bussola-pdv-claro.png` (1024×451, `#E6EDF3`), usada no `README.md` via `<picture>` com `prefers-color-scheme: dark`.
- **Símbolo e ícones multi-resolução:** `logo-bussolapdv-mini.png` (2547×2564, matriz), `logo_mini.png` (450×450), `icon-1024x1024.png`, `icon-512x512.png`, `icon-192x192.png`, `icon-144x144.png`, `apple-touch-icon.png` (180×180), `favicon-32x32.png` e `favicon-16x16.png`.
- **Artefatos de empacotamento (derivados por `empacotamento/gerar_icone.py`):** `empacotamento/bussola.ico` (Windows), `empacotamento/bussola.icns` (macOS), `empacotamento/bussola.png` (256×256) e `empacotamento/instalador_{pequeno,lateral}.bmp`.

Como os arquivos oficiais são monocromáticos com canal alfa, a interface desktop tinge o símbolo conforme a paleta da loja mantendo contraste mínimo WCAG (`3:1` no quadrado branco do menu lateral, [ADR-024](DECISOES.md)). A área administrativa exibe sempre a marca oficial do Bússola.

A existência do nome e dos arquivos de marca nesta documentação não representa registro formal de marca ou verificação de disponibilidade jurídica.

## Licença e autoria
O código e a documentação são licenciados sob **GPL-2.0-or-later** (ver `LICENSE` e `NOTICE.md`). A licença não cria direitos sobre marcas ou ativos de terceiros.
