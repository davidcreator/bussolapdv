# Avisos de licença, autoria e terceiros

> **Projeto:** Bússola Sistema PDV Open Source

```text
Copyright (C) 2026 David Lima de Almeida
SPDX-License-Identifier: GPL-2.0-or-later
```

O código-fonte e a documentação original do **Bússola Sistema PDV Open Source** são
distribuídos sob a licença **GNU General Public License v2.0 or later**
(`GPL-2.0-or-later`). O arquivo [`LICENSE`](LICENSE) reproduz o texto completo da GPL
versão 2; a permissão de uso sob qualquer versão posterior publicada pela Free Software
Foundation é concedida por este aviso e pelo identificador SPDX em `pyproject.toml`.

## Marca e identidade visual

Os logotipos e ícones oficiais empacotados em `src/bussola_pdv/recursos/` e a variante
para tema escuro em `docs/logo-bussola-pdv-claro.png` fazem parte do projeto (ver
[`docs/IDENTIDADE_PROJETO.md`](docs/IDENTIDADE_PROJETO.md) e ADR-028). A existência do
nome e dos arquivos visuais não constitui registro formal de marca.

## Contribuições

Contribuições enviadas ao repositório (código, testes ou documentação) só são aceitas sob
os mesmos termos (`GPL-2.0-or-later`), pressupondo que o autor detém direitos para
licenciá-las. Veja [`CONTRIBUINDO.md`](CONTRIBUINDO.md).

## Dependências e ferramentas de terceiros

Os pacotes instaláveis distribuem ou utilizam componentes de terceiros que conservam suas
próprias licenças e avisos de direitos autorais:

| Componente | Uso | Licença |
|---|---|---|
| **Python 3.12+** | Interpretador e biblioteca padrão | `PSF-2.0` |
| **PySide6-Essentials / Qt 6** | Interface gráfica desktop | `LGPL-3.0-only` / `GPL-2.0-only` / `GPL-3.0-only` |
| **argon2-cffi** (e `_argon2_cffi_bindings`) | Derivação/hash de senhas Argon2id | `MIT` (libargon2: `CC0-1.0` / `Apache-2.0`) |
| **tzdata** | Base de fusos horários IANA (Windows) | `Apache-2.0` (dados IANA em domínio público) |
| **PyInstaller** *(build)* | Empacotamento executável *onedir* | `GPL-2.0-or-later` com exceção de bootloader |
| **Inno Setup 6** *(build Windows)* | Instalador `.exe` | Licença Inno Setup (software livre/modificada) |
| **WiX Toolset v5** *(build Windows)* | Instalador `.msi` | `MS-RL` / Open Source Maintenance Fee |

> **Aviso de garantia:** conforme os termos da GPL, este software é distribuído **sem
> qualquer garantia**, implícita ou explícita, incluindo adequação a um fim específico.
> Este documento não constitui aconselhamento jurídico ou fiscal.
