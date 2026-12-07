# Como publicar uma Release no GitHub

Este guia padroniza a criação de versões em
[github.com/davidcreator/bussolapdv/releases](https://github.com/davidcreator/bussolapdv/releases),
aproveitando a automação já pronta no repositório.

## 1. Arquivos onde a versão precisa estar sincronizada

Antes de criar uma tag `vX.Y.Z`, confirme que os **5 arquivos** abaixo trazem exatamente a mesma
versão (`X.Y.Z`) — os testes em `tests/test_empacotamento.py` falham se algum divergir:

1. `pyproject.toml` (`version = "X.Y.Z"`)
2. `src/bussola_pdv/__init__.py` (`__version__ = "X.Y.Z"`)
3. `empacotamento/versao_info.txt` (`filevers`, `prodvers`, `FileVersion`, `ProductVersion`)
4. `empacotamento/instalador.iss` (`#define AppVersion "X.Y.Z"`)
5. `empacotamento/instalador.wxs` (`<?define AppVersion = "X.Y.Z" ?>`)

Atualize também o badge/cabeçalho de versão no `README.md` e promova a seção `## [Não lançado]` no
`CHANGELOG.md` para `## [X.Y.Z] — AAAA-MM-DD`.

## 2. Escrever as notas da release

Crie `docs/releases/vX.Y.Z.md` a partir de [`docs/releases/TEMPLATE.md`](releases/TEMPLATE.md):

- **Use URLs absolutas** (`https://raw.githubusercontent.com/davidcreator/bussolapdv/main/...` para
  imagens e `https://github.com/davidcreator/bussolapdv/blob/main/...` para links de documentação),
  porque o GitHub Releases não resolve caminhos relativos como o `README.md`.
- **Mantenha os marcadores** `<!-- SHA256SUMS:START -->` e `<!-- SHA256SUMS:END -->`: o workflow
  `.github/workflows/windows.yml` substitui automaticamente o miolo pelos hashes reais de
  `SHA256SUMS.txt` gerados no build.
- O arquivo [`.github/release.yml`](../.github/release.yml) categoriza automaticamente PRs em pt-BR
  caso você clique em **Generate release notes** na interface do GitHub.

## 3. Conferir CI verde na `main`

Antes de taguear, confirme que os três workflows passaram no último commit da `main`:

- **CI** (`ci.yml` — Python 3.12 e 3.13: `ruff`, `mypy`, `pytest` e migrações)
- **Windows** (`windows.yml` — testes + `.exe` + `.msi` + `.zip` + `SHA256SUMS.txt`)
- **Pacotes** (`pacotes.yml` — testes + Linux `.tar.gz` + macOS `.dmg`/`.zip`)

## 4. Criar e enviar a tag `vX.Y.Z`

```bash
git checkout main
git pull --ff-only origin main
git tag -a v0.15.1 -m "Bússola Sistema PDV v0.15.1 (pré-alfa)"
git push origin v0.15.1
```

Ao receber a tag `v*`:

1. **`windows.yml`** compila, valida e **cria (ou atualiza) a Release em rascunho (`--draft`)**
   automaticamente, usando `docs/releases/vX.Y.Z.md`, injetando os hashes de `SHA256SUMS.txt` e
   anexando:
   - `BussolaPDV-X.Y.Z-setup.exe`
   - `BussolaPDV-X.Y.Z-setup.msi`
   - `BussolaPDV-X.Y.Z-win64.zip`
   - `SHA256SUMS.txt`
2. **`pacotes.yml`** compila e publica os artefatos de Linux e macOS no próprio run (*por contrato
   testado em `tests/test_pacotes.py`, ele não publica release sozinho*):
   - `bussolapdv-linux` → `BussolaPDV-X.Y.Z-linux-x86_64.tar.gz` (e `.AppImage`, se gerado)
   - `bussolapdv-macos` → `BussolaPDV-X.Y.Z-macos.dmg` e `BussolaPDV-X.Y.Z-macos.zip`

## 5. Anexar Windows, Linux e macOS em um clique (`Publicar Release`)

O workflow manual [`.github/workflows/release.yml`](../.github/workflows/release.yml) (**Actions →
Publicar Release → Run workflow**) automatiza a reunião dos três sistemas operacionais em ~30 s,
mantendo `pacotes.yml` sem publicação automática (contrato de `tests/test_pacotes.py`):

1. Baixa `bussolapdv-windows`, `bussolapdv-linux` e `bussolapdv-macos` dos runs mais recentes na
   `main` (ou dos IDs informados em `run_windows`, `run_linux`, `run_macos`; use `pular` se quiser
   omitir alguma plataforma temporariamente).
2. Calcula e gera um **`SHA256SUMS.txt` unificado** com todos os pacotes.
3. Atualiza o corpo da Release com `docs/releases/<tag>.md` e injeta os hashes reais entre
   `<!-- SHA256SUMS:START -->` e `<!-- SHA256SUMS:END -->`.
4. Anexa todos os arquivos com `--clobber` mantendo como **rascunho** (`publicar: false`) ou
   publicando imediatamente (`publicar: true`).

Via CLI:

```bash
gh workflow run release.yml -f tag=v0.15.1 -f publicar=false
# Para publicar direto (ativa os links /releases/download/v0.15.1/...):
gh workflow run release.yml -f tag=v0.15.1 -f publicar=true
```

### Alternativa manual (sem usar `release.yml`)

1. Baixe os artefatos `bussolapdv-linux` e `bussolapdv-macos` no run de `Pacotes` (via navegador ou
   `gh run download <RUN_ID>`).
2. Anexe os arquivos ao rascunho em **Releases → Edit draft** (ou via CLI):
   ```bash
   gh release upload v0.15.1 \
     BussolaPDV-0.15.1-linux-x86_64.tar.gz \
     BussolaPDV-0.15.1-macos.dmg \
     BussolaPDV-0.15.1-macos.zip \
     --clobber
   ```
3. *(Opcional)* Se quiser incluir os hashes de Linux e macOS no `SHA256SUMS.txt`, gere-os com
   `sha256sum` e reenvie `SHA256SUMS.txt` com `--clobber`.
4. Revise o texto no modo claro e no modo escuro, confira se a opção **Set as a pre-release** está
   marcada (enquanto o projeto for `0.x` pré-alfa) e clique em **Publish release**.
