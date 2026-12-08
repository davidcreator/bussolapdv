# Instalação no Windows

Guia para colocar o **Bússola Sistema PDV** em um computador Windows — do zero,
sem pressupor conhecimento de programação — e também para quem quiser **gerar o
próprio `.exe`/instalador**.

> **Antes de tudo, a parte honesta.** Esta é a versão **estável `v1.0.1`** (controle interno offline, sem emissão fiscal): serve para
> testar, demonstrar e desenvolver. Ela **não** emite documento fiscal (NF-e,
> NFC-e, SAT, cupom fiscal), **não** foi homologada por contador nem por órgão
> fiscal e **não** deve ser o único sistema de uma loja em operação. Use com
> dados fictícios até validar o que você precisa.

Três caminhos possíveis. Escolha **um**:

| Caminho | Para quem | Precisa de | Resultado |
| --- | --- | --- | --- |
| **A. Instalador pronto** (`.exe`) | quem só quer usar | nada instalado | programa no menu Iniciar |
| **B. Rodar do código** | quem vai usar e acompanhar o projeto | Python 3.12 | `bussola-pdv` no PowerShell |
| **C. Compilar o `.exe`/instalador** | quem quer o binário ou distribuir para a loja | Python 3.12 + Inno Setup | `.exe` portátil e instalador |

> **Atalho:** para gerar tudo com um comando (`python empacotamento/gerar_pacote.py`) e para
> Linux e macOS, veja [PACOTES.md](PACOTES.md). Este documento continua sendo o passo a passo
> detalhado do Windows — inclusive do instalador com Inno Setup.

## Requisitos (valem para os três caminhos)

- **Windows 10 (versão 1903 ou mais recente) ou Windows 11, 64 bits.** Windows 7/8
  e versões 32 bits não são suportados (o PySide6 6.x não publica binário para eles).
- **2 GB de RAM** livres (o programa em si usa ~150 MB).
- **300 MB de disco** para o código + ambiente virtual, ou **~250 MB** para a
  instalação empacotada.
- Não precisa de internet para **usar** o programa: ele é 100 % offline, sem
  telemetria e sem acesso à rede. Internet só é necessária para baixar/instalar.
- Não precisa de servidor de banco: o banco é um arquivo SQLite local.

---

## Caminho A — usar o instalador pronto

1. Baixe da página de *Releases* do repositório oficial
   (<https://github.com/davidcreator/bussolapdv/releases/tag/v1.0.1> — ou
   <https://github.com/davidcreator/bussolapdv/releases>) **um** destes arquivos:
   - [`BussolaPDV-1.0.1-setup.exe`](https://github.com/davidcreator/bussolapdv/releases/download/v1.0.1/BussolaPDV-1.0.1-setup.exe) — instalador recomendado (Inno Setup 6,
     assistente em português com escolha de pasta e atalho na Área de Trabalho);
   - [`BussolaPDV-1.0.1-setup.msi`](https://github.com/davidcreator/bussolapdv/releases/download/v1.0.1/BussolaPDV-1.0.1-setup.msi) — instalador padrão Windows Installer
     (WiX Toolset v5, também em português; ideal para instalação silenciosa em
     lote com `msiexec /i BussolaPDV-1.0.1-setup.msi /qn` **executado como administrador**.
     **Atenção:** a partir da `v1.0.1` o `.msi` instala **por máquina** em
     `C:\Program Files\BussolaPDV` (pede UAC) e **não migra** a instalação por
     usuário da `v1.0.0` — desinstale o `.msi` antigo antes; veja
     [Desinstalação](#desinstalação);
   - [`BussolaPDV-1.0.1-win64.zip`](https://github.com/davidcreator/bussolapdv/releases/download/v1.0.1/BussolaPDV-1.0.1-win64.zip) — versão portátil, para rodar sem instalar
     (descompacte em uma pasta sua, por exemplo `C:\BussolaPDV`, e dê dois
     cliques em `BussolaPDV.exe`);
   - [`SHA256SUMS.txt`](https://github.com/davidcreator/bussolapdv/releases/download/v1.0.1/SHA256SUMS.txt) — hashes SHA-256 para conferir a integridade do download.
2. Se baixou o `setup.exe`, execute-o. Vai aparecer um aviso azul do Windows
   (“O Windows protegeu o computador”) porque **o arquivo não tem assinatura
   digital** — veja [SmartScreen e antivírus](#smartscreen-e-antivírus) antes de
   decidir. O instalador **não pede senha de administrador**: ele instala só para
   o seu usuário.
3. Avance as telas (`Avançar` → `Instalar` → `Concluir`). Marque “Criar atalho na
   Área de Trabalho” se quiser o ícone na área de trabalho.
4. O programa abre sozinho no fim. Na **primeira execução** ele pede:
   - **nome da loja** (aparece na interface e no rodapé do comprovante);
   - **usuário e nome** do responsável (o *Admin Master*, dono da instalação);
   - **senha** (mínimo 8 caracteres).

   Anote a senha. Ela é guardada com Argon2id e **não há como recuperá-la** — só
   redefinir por outro Admin Master.
5. Pronto: entre com o usuário criado e comece a cadastrar produtos em
   *Administração* (ícone de engrenagem na barra lateral).

Com o `setup.exe`, o programa fica em `%LOCALAPPDATA%\Programs\BussolaPDV` (por
usuário, sem UAC); com o `.msi` da `v1.0.1` em diante, fica em
`C:\Program Files\BussolaPDV` (por máquina, com UAC). Os dados ficam em
`%LOCALAPPDATA%\BussolaPDV` nos dois casos. Para desinstalar, veja
[Desinstalação](#desinstalação).

---

## Caminho B — rodar do código-fonte no Windows (passo a passo)

### B.1 Instalar o Python 3.12 (64 bits)

1. Abra o **Prompt de Comando** (tecle `Win`, digite `cmd`, `Enter`) e verifique
   se já existe:

   ```bat
   py -3.12 --version
   ```

   Se responder algo como `Python 3.12.x`, pule para o passo B.2.

2. Baixe em <https://www.python.org/downloads/windows/> o instalador
   **“Windows installer (64-bit)”** da linha 3.12.x.
3. Execute o instalador e **marque a caixa “Add python.exe to PATH”** na primeira
   tela. Depois clique em `Install Now`.
4. Feche e reabra o Prompt de Comando e confirme:

   ```bat
   py -3.12 --version
   where py
   ```

   Se `py` não for reconhecido, use o “Python 3.12” do Menu Iniciar (ele abre um
   terminal com o Python já no PATH) ou reinstale marcando a caixa do PATH.

> Não use o Python 3.13+ para esta versão: o projeto declara `requires-python >=3.12`
> e é testado em 3.12 e 3.13 no Linux, mas o caminho Windows documentado aqui é o
> 3.12, que é o que o build/testes usam.

### B.2 Baixar o código

Com Git instalado (<https://git-scm.com/download/win>):

```bat
cd %USERPROFILE%
git clone https://github.com/davidcreator/bussolapdv.git
cd bussolapdv
```

Sem Git: baixe o ZIP em `Code` → `Download ZIP`, descompacte e entre na pasta
pelo Prompt de Comando com `cd` até ela (a pasta que contém `pyproject.toml`).

### B.3 Criar o ambiente virtual e instalar os pacotes

Dentro da pasta do projeto:

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -e .
```

A última linha baixa e instala exatamente **três** pacotes de execução (o resto é
dependência deles, 0 ou 1 nível):

| Pacote | Versão | Para que serve |
| --- | --- | --- |
| `PySide6-Essentials` | `>=6.6,<7` | interface gráfica (Qt 6). Traz o Qt inteiro nos *wheels*: **não é preciso instalar Qt à parte no Windows** |
| `argon2-cffi` | `>=23.1,<26` | derivação de senha Argon2id (com `cffi`, instalado automaticamente) |
| `tzdata` | `>=2024.1` | base IANA de fusos horários. **O Windows não tem essa base no sistema**: sem este pacote, `ZoneInfo("America/Sao_Paulo")` falha e o primeiro uso não conclui |

Para desenvolver ou rodar a suíte de testes, acrescente o extra `dev`:

```bat
python -m pip install -e ".[dev]"
```

| Pacote (extra `dev`) | Versão | Para que serve |
| --- | --- | --- |
| `pytest` | `>=8,<10` | testes |
| `pytest-cov` | `>=5` | cobertura |
| `ruff` | `>=0.6` | lint/formatação |
| `mypy` | `>=1.11` | checagem de tipos |

E, só se for gerar o executável (Caminho C), o extra `empacotamento`:

| Pacote (extra `empacotamento`) | Versão | Para que serve |
| --- | --- | --- |
| `pyinstaller` | `>=6.10,<7` | transforma o programa em `.exe` |

**Dependências de sistema:** nenhuma além do próprio Windows. Os *wheels* do
PySide6 para Windows já incluem as DLLs do Qt. Em uma instalação **muito** limpa
pode faltar o *Microsoft Visual C++ Redistributable 2015-2022 (x64)*; se o
programa reclamar de `VCRUNTIME140_1.dll` ou `MSVCP140.dll`, instale-o em
<https://aka.ms/vs/17/release/vc_redist.x64.exe>.

### B.4 Criar a base e abrir o programa

Primeiro uso, criando a base com um Admin Master:

```bat
bussola init --banco dados\pdv.db --admin-login master --admin-nome "Seu Nome"
```

O comando pede a senha (ela não aparece na tela). Alternativa para automação,
sem prompt interativo:

```bat
set BUSSOLA_SENHA_ADMIN=uma-senha-forte-aqui
bussola init --banco dados\pdv.db --admin-login master --admin-nome "Seu Nome"
set BUSSOLA_SENHA_ADMIN=
```

Abra a interface:

```bat
bussola-pdv --banco dados\pdv.db
```

ou, equivalente:

```bat
bussola ui --banco dados\pdv.db
```

Para conhecer o programa antes de cadastrar qualquer coisa, use a base fictícia:

```bat
bussola demo --banco dados\demo.db
bussola ui --banco dados\demo.db
```

Usuários da demonstração: `master`, `admin`, `gerente`, `contabilidade`,
`operador` — senha `Bussola#2026`. **São dados fictícios; não use essa base em
operação real.**

### B.5 Atalho na Área de Trabalho / Menu Iniciar (opcional)

Crie o arquivo `abrir-pdv.cmd` na pasta do projeto:

```bat
@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
bussola-pdv --banco dados\pdv.db
```

Clique com o botão direito nele → **Enviar para** → **Área de trabalho (criar
atalho)**. Nas propriedades do atalho, em *Alterar ícone*, aponte para o
`empacotamento\bussola.ico` do projeto.

### B.6 Atualizar depois

```bat
cd %USERPROFILE%\bussolapdv
git pull
.venv\Scripts\activate
python -m pip install -e . --upgrade
```

As migrações do banco são aplicadas automaticamente ao abrir a base. **Faça uma
cópia de segurança antes** de atualizar (próxima seção).

---

## Caminho C — compilar o `.exe` e o `.msi`

Isto gera:

```
dist\BussolaPDV\BussolaPDV.exe                 ← programa (sem janela de console)
dist\BussolaPDV\BussolaPDV-console.exe         ← mesmo programa, com console (diagnóstico)
dist\BussolaPDV-<versão>-win64.zip             ← versão portátil
dist\instalador\BussolaPDV-<versão>-setup.exe  ← instalador .exe (Inno Setup 6)
dist\instalador\BussolaPDV-<versão>-setup.msi  ← instalador .msi (WiX Toolset v5)
dist\instalador\SHA256SUMS.txt                 ← hashes SHA-256 dos artefatos
```

### C.1 Preparar

```bat
:: Python 3.12+ x64 (obrigatório)
winget install -e --id Python.Python.3.12

:: Para o instalador .exe (Inno Setup 6)
winget install -e --id JRSoftware.InnoSetup

:: Para o instalador .msi (WiX Toolset v5 — requer .NET SDK)
winget install -e --id Microsoft.DotNet.SDK.8
dotnet tool install --global wix --version 5.0.2
wix extension add -g WixToolset.UI.wixext/5.0.2
```

### C.2 Um clique (ou um comando) faz tudo

Dê **duplo clique** em `empacotamento\gerar_instalador.bat`, ou execute no terminal:

```bat
powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1
```

O script detecta automaticamente o Python 3.12+ x64, cria `.venv`, instala as
dependências, roda testes e lint, gera os ícones (`empacotamento\gerar_icone.py`),
roda o PyInstaller (`empacotamento\bussola.spec`), cria o `.zip` portátil,
compila o `setup.exe` (se Inno Setup 6 estiver instalado), compila o `setup.msi`
(se WiX Toolset v5 estiver instalado) e grava `SHA256SUMS.txt`. Variações:

```bat
powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1 -SemTestes
powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1 -SemMsi
powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1 -SemExe
powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1 -SemInstalador
```

### C.3 Só o PyInstaller (sem instalador)

```bat
python empacotamento\gerar_icone.py
python -m PyInstaller --noconfirm --clean empacotamento\bussola.spec
```

Escolhas da receita (`empacotamento\bussola.spec`), e por quê:

- **`onedir`** em vez de `--onefile`: `--onefile` descompacta o Qt em uma pasta
  temporária **a cada** execução (abertura lenta, antivírus reclamando de
  auto-extração). Empacotado em `onedir`, o programa abre rápido e o instalador
  cuida da pasta.
- **`console=False`** no executável principal: nada de janela preta atrás do PDV.
  O `-console.exe` existe justamente para quando algo falha em silêncio.
- **`upx=False`**: compressão UPX em binário Qt aumenta muito o falso positivo de
  antivírus.
- **`version=` (`empacotamento\versao_info.txt`)**: preenche as propriedades do
  arquivo no Windows (versão, produto, licença). A versão ali é conferida por
  `tests/test_empacotamento.py`.
- **`icon=` (`empacotamento\bussola.ico`)**: ícone multi-resolução 16→256 px,
  **derivado de `src/bussola_pdv/recursos/logo_mini.png`** (o logo oficial enviado pelo
  responsável) por `empacotamento/gerar_icone.py` — nenhum arquivo de terceiro, e nenhum
  desenho feito à mão no código. O mesmo script gera `bussola.png` (256²) e os dois BMP do
  assistente (`WizardImageFile`/`WizardSmallImageFile`).
- **`datas`**: além das migrações SQL, leva `src/bussola_pdv/recursos` para
  `bussola_pdv/recursos` dentro do pacote. Sem essa linha o executável abre **sem logo**
  (`ui/identidade.py` procura em `sys._MEIPASS`).

### C.4 Instaladores (`.exe` com Inno Setup e `.msi` com WiX)

**Inno Setup 6 (`.exe`):**

```bat
"%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" /DAppVersion=1.0.1 empacotamento\instalador.iss
```

O `.iss` (salvo em **UTF-8 com BOM** para preservar os acentos em pt-BR) instala
**por usuário** por padrão (`PrivilegesRequired=lowest`, em
`%LOCALAPPDATA%\Programs\BussolaPDV`), permite optar por todos os usuários no
diálogo (`{autopf}` troca automaticamente para `C:\Program Files\BussolaPDV`),
cria atalhos no Menu Iniciar (inclusive o modo Diagnóstico e a pasta de dados) e
na Área de Trabalho, registra a desinstalação em *Aplicativos instalados* e
**não apaga a base** ao desinstalar.

**WiX Toolset v5 (`.msi`):**

```bat
wix build -arch x64 -culture pt-BR -ext WixToolset.UI.wixext ^
    -b empacotamento -d AppVersion=1.0.1 -d SourceDir="%CD%\dist\BussolaPDV" ^
    -o dist\instalador\BussolaPDV-1.0.1-setup.msi ^
    empacotamento\instalador.wxs
```

O `.wxs` gera um único `.msi` com CAB embutido, assistente `WixUI_InstallDir` em
português do Brasil (`pt-BR`) e instalação **por máquina** em
`C:\Program Files\BussolaPDV` (`Scope="perMachine"`, exige UAC). Os atalhos vão
para o Menu Iniciar e a Área de Trabalho **de todos os usuários**, e a
desinstalação preserva `%LOCALAPPDATA%\BussolaPDV`.

> **Por que por máquina?** Até a `v1.0.0` o `.msi` era por usuário. Numa máquina
> com UAC e a instalação em outra unidade, o Windows Installer não conseguia
> definir a segurança dos arquivos de rollback (`D:\Config.Msi\*.rbf`) e
> exibia centenas de diálogos “Erro: 5” na desinstalação. Elevado, o problema
> não ocorre. O instalador `.exe` (Inno Setup) continua por usuário, sem UAC.
>
> **Migrando da `v1.0.0`:** o Windows Installer não migra entre escopos
> (por usuário → por máquina). Desinstale o `.msi` antigo **antes** de instalar
> a `v1.0.1` — veja [Desinstalação](#desinstalação).

Para instalação silenciosa em lote (prompt **como administrador**):

```bat
msiexec /i BussolaPDV-1.0.1-setup.msi /qn
msiexec /i BussolaPDV-1.0.1-setup.msi INSTALLFOLDER="D:\Programas\BussolaPDV" /qn
```

### C.5 Compilar pelo GitHub Actions (sem Windows em casa)

O workflow [`.github/workflows/windows.yml`](../.github/workflows/windows.yml)
roda em `windows-latest` a cada push na `main`, tag `v*` ou manualmente
(*Actions* → **Windows** → *Run workflow*). Ele:

1. instala Python 3.12 x64 e as dependências;
2. roda a suíte de testes (`pytest`), lint (`ruff`) e tipagem (`mypy`);
3. gera os ícones e compila o binário com PyInstaller;
4. executa testes de fumaça (`--version`, `relogio`, `demo`, `info`, exportação `.xlsx` e `.pdf`);
5. compila `setup.exe` (Inno Setup 6) e `setup.msi` (WiX Toolset v5);
6. valida instalação e desinstalação silenciosa do `.exe` e do `.msi` no próprio runner, conferindo que `%LOCALAPPDATA%\BussolaPDV` permanece intacta;
7. empacota o `.zip` portátil, gera `SHA256SUMS.txt` e publica tudo em **Artifacts** → `bussolapdv-windows` (retenção 30 dias);
8. quando disparado por uma tag `v*` (ex.: `git tag v1.0.1 && git push origin v1.0.1`), cria automaticamente uma **Release em rascunho** (*draft*) com os quatro arquivos anexados.

### C.6 O que foi de fato gerado e testado

Transparência sobre este repositório:

| Item | Situação |
| --- | --- |
| Receitas PyInstaller (`bussola.spec`), Inno Setup (`instalador.iss`), WiX v5 (`instalador.wxs`), `build_windows.ps1` e `gerar_instalador.bat` | versionados e validados por `tests/test_empacotamento.py` |
| Ícone `.ico` e imagens `.bmp` | **gerados** por `empacotamento/gerar_icone.py` a partir do logo oficial |
| Suíte completa (`pytest`), `ruff` e `mypy` em `windows-latest` | **verificados** no workflow `windows.yml` |
| `BussolaPDV.exe`, `BussolaPDV-1.0.1-win64.zip`, `setup.exe` e `setup.msi` | **gerados e validados em `windows-latest`** (incluindo fumaça `--version`, `relogio` com `tzdata`, `demo`, `info`, exportação `.xlsx`/`.pdf` e instalação/desinstalação silenciosa preservando a pasta de dados) |
| Instalação interativa com tela gráfica e impressora física em Windows de balcão | **não** executada no CI; trate o checklist abaixo como roteiro de validação manual |

---

## Onde ficam o programa e os dados (e como escolher)

São **duas** escolhas diferentes, e é de propósito:

| O quê | Padrão | Dá para escolher? |
| --- | --- | --- |
| **Programa** (`.exe`, DLLs) — instalador `.exe` | `%LOCALAPPDATA%\Programs\BussolaPDV` | **Sim**, na tela “Selecionar pasta de destino” do instalador |
| **Programa** (`.exe`, DLLs) — instalador `.msi` (`v1.0.1`+) | `C:\Program Files\BussolaPDV` (por máquina, com UAC) | **Sim**, na tela “Selecionar pasta de destino” ou via `INSTALLFOLDER=...` |
| **Dados** (base, cópias, relatórios, logs) | `%LOCALAPPDATA%\BussolaPDV` | **Sim**, na tela de primeiro uso (“Pasta dos dados”) ou depois em *Administração → Manutenção* |
| Código + `.venv` (Caminho B) | onde você clonou | Sim, é só a pasta de onde você roda |

Por que separar: atualizar ou desinstalar o programa não pode levar junto a base
da loja. Por isso o dado mora fora da pasta do programa — e por isso também a
desinstalação **não apaga** a base por padrão.

### Escolher a pasta do programa (instalador)

Ao rodar `BussolaPDV-<versão>-setup.exe`, o assistente mostra “Selecionar pasta
de destino”. Troque ali para a unidade que quiser, por exemplo
`D:\Programas\BussolaPDV`. O padrão (`%LOCALAPPDATA%\Programs`) não pede senha
de administrador; pastas em `C:\Program Files` pedem UAC e **não** são
recomendadas para o `.exe` (por usuário). Já o `.msi` da `v1.0.1` em diante
instala **por máquina** em `C:\Program Files\BussolaPDV`, sempre com UAC —
nesse caso, escolher outra pasta de destino (ex.: `D:\Programas\BussolaPDV`)
continua possível, inclusive via `msiexec /i ... INSTALLFOLDER="D:\Programas\BussolaPDV"`,
e é a recomendação quando o disco do sistema é pequeno.

### Escolher a pasta dos dados (primeiro uso)

Na primeira execução, o campo **Pasta dos dados** já vem preenchido com o padrão e
tem o botão *Procurar…*. Escolha, por exemplo, `D:\BussolaDados` (outra unidade,
um SSD separado, uma pasta sincronizada). A escolha é validada na hora — se a
pasta não aceita escrita, aparece o motivo antes de criar qualquer coisa — e fica
gravada em `%APPDATA%\BussolaPDV\instalacao.json`, **fora** da pasta de dados.

Base, cópias, relatórios e logs passam a ficar em subpastas dessa pasta:

| O quê | Caminho típico |
| --- | --- |
| Banco do PDV (SQLite, com WAL) | `<pasta escolhida>\pdv.db` |
| Cópias de segurança | `<pasta escolhida>\copias\` |
| Relatórios exportados (Excel/PDF) | `<pasta escolhida>\relatorios\` |
| Logs de erro | `<pasta escolhida>\logs\erros.log` |

Para abrir a pasta de dados rapidamente: tecle `Win+R`, cole
`%LOCALAPPDATA%\BussolaPDV` (ou a pasta escolhida) e `Enter`.

### Mudar depois de instalado

1. Salve e feche o programa (a sessão aberta continua na base antiga).
2. Copie a base para a pasta nova — o comando faz isso com verificação de
   integridade e **não apaga** a pasta antiga:

```bat
BussolaPDV-console.exe dados --definir "D:\BussolaDados" --mover
```

3. Abra o programa de novo. `BussolaPDV-console.exe dados` mostra onde está a
   base e **por que** está ali (`padrao`, `configuracao` ou `BUSSOLA_DADOS`).
4. Para voltar ao padrão: `BussolaPDV-console.exe dados --padrao`.

Quem prefere a interface: *Administração → Manutenção → Pasta de dados da
instalação → Alterar pasta dos dados…* (só o Admin Master; a mudança fica na
trilha de auditoria).

A variável de ambiente `BUSSOLA_DADOS` continua ganhando de tudo — é o que
permite rodar duas instalações lado a lado ou uma demonstração em pendrive:

```bat
set BUSSOLA_DADOS=D:\BussolaDados
bussola-pdv
```

### Atalho no Menu Iniciar continua funcionando?

Sim. O atalho aponta para o **programa**, não para a base: mudar a pasta de dados
não quebra atalho nem desinstalação.

### Backup

```bat
bussola backup --banco "%LOCALAPPDATA%\BussolaPDV\pdv.db" --destino "%LOCALAPPDATA%\BussolaPDV\copias"
```

O comando copia de forma consistente (usa a API de backup do SQLite, não um
copiar-colar do arquivo com o programa aberto) e verifica a integridade do
destino. **Restaurar** = fechar o programa e substituir `pdv.db` pela cópia
escolhida (renomeie a atual antes, para poder voltar atrás).

Coloque a pasta `copias` em um pendrive ou na nuvem da loja. Três avisos:

- **Não** deixe a base dentro de pastas sincronizadas pelo OneDrive/Google Drive
  enquanto o programa roda: a sincronização briga com os arquivos `-wal`/`-shm`.
  Sincronize a pasta de **cópias**, não a base viva.
- **Não** abra a mesma base por dois computadores em pasta de rede: SQLite com WAL
  não é seguro sobre SMB.
- Faça a cópia no fim do expediente, depois do fechamento do caixa.

---

### Impressora (térmica ou comum)

O programa **não instala driver**: ele usa a impressora que o Windows já enxerga em
*Configurações → Bluetooth e dispositivos → Impressoras e scanners*. Antes de configurar no
sistema, confira que a impressora aparece ali e que o Windows imprime a página de teste.

1. **Instale a impressora** com o driver do fabricante. Para térmicas de bobina, escolha o
   driver do próprio modelo (POS-58/POS-80, Elgin, Bematech, Epson TM) e, nas propriedades,
   defina o **tamanho de papel** como 58 mm ou 80 mm — se ficar em A4, o driver corta o cupom
   no meio.
2. **No Bússola PDV**: *Administração → Parâmetros → grupo Impressão*. Escolha o papel
   (Bobina 58 / Bobina 80 / A4), a impressora na lista e o motor:
   - **SISTEMA** para começar — funciona em qualquer impressora, inclusive jato/laser em A4;
   - **ESCPOS** se a impressora for térmica compatível e você quiser corte automático, gaveta
     e código de barras nativo.
3. **Confira o nome exato** da impressora (é o que aparece na lista) em
   `Painel de Controle → Dispositivos e Impressoras`. Nome com acento e espaço funciona, mas
   precisa ser idêntico.
4. **Teste pelo próprio programa**: no PDV, finalize uma venda e use *Imprimir cupom*; a prévia
   mostra exatamente o que vai sair. Se estiver certo, clique em *Imprimir*.
5. **Problemas na impressão** são registrados na auditoria (`IMPRESSAO_FALHOU`, com o motivo),
   e há tabela de sintomas em [IMPRESSAO.md](IMPRESSAO.md#5-problemas-comuns).

> Nota honesta: o projeto foi validado com o driver em modo arquivo/PDF; a conferência em
> impressora física é manual e está descrita em [IMPRESSAO.md](IMPRESSAO.md#4-o-que-foi-testado--e-o-que-não-foi).

---

## SmartScreen e antivírus

O `.exe` e o instalador **não são assinados digitalmente** (assinatura de código
exige certificado pago, adquirido por pessoa jurídica; o projeto não tem um). Três
consequências previsíveis:

1. **SmartScreen no navegador (ao baixar):** por ser um executável sem assinatura
   (`Fornecedor: Desconhecido`) e recente (*“não é normalmente baixado”*), o
   navegador pode pausar o download com o aviso *“Verifique se você confia antes
   de abrir”*:
   - **Microsoft Edge:** passe o mouse sobre o arquivo na lista de downloads →
     clique em **`...`** → **Manter** → **Mostrar mais** → **Manter mesmo assim**.
   - **Google Chrome:** clique na seta ao lado do arquivo → **Manter** /
     **Manter arquivo incomum**.
2. **SmartScreen do Windows (ao executar):** mostra “O Windows protegeu o
   computador” na primeira execução. Confira que o arquivo veio das *Releases*
   oficiais do repositório e clique em **Mais informações** → **Executar assim
   mesmo**. O SHA-256 de cada artefato fica no corpo da Release (e em
   `SHA256SUMS.txt`); compare com
   `Get-FileHash .\BussolaPDV-1.0.1-setup.exe -Algorithm SHA256` (o PowerShell
   imprime em maiúsculas, o que é equivalente).
3. **Antivírus** pode sinalizar o executável do PyInstaller por heurística
   (“programa desconhecido que cria outros arquivos”). Isso é comportamento
   normal de binário Python congelado sem assinatura. Se a política da sua loja
   exige, adicione a pasta do programa como exceção — ou use o Caminho B (rodar do
   código), que não passa por empacotamento.

Nenhum desses casos significa que o programa faça algo escondido: ele não acessa
a rede. O código é público e auditável — essa é a razão de o projeto ser aberto.

---

## Checklist de validação após instalar

Faça isso no computador da loja, antes de usar para valer:

- [ ] O programa abre pelo atalho do Menu Iniciar (sem terminal aparecendo).
- [ ] O nome da loja digitado no primeiro uso aparece na barra lateral.
- [ ] Login com o Admin Master funciona; senha errada é recusada.
- [ ] `Administração` → cadastrar um produto, um cliente e um segundo usuário
      (ex.: perfil `Atendente`).
- [ ] Abrir o caixa, registrar uma venda fictícia de R$ 1,00, finalizar.
- [ ] Fechar o caixa e conferir o relatório de fechamento do dia.
- [ ] No Fechamento, usar **Exportar → Excel (.xlsx)** e **Exportar → PDF**: os dois arquivos precisam
      abrir e mostrar os mesmos valores da tela (detalhes em [EXPORTACAO.md](EXPORTACAO.md)).
- [ ] `bussola info --banco "%LOCALAPPDATA%\BussolaPDV\pdv.db"` (ou
      `BussolaPDV-console.exe info`) mostra integridade OK.
- [ ] Fazer o backup e conferir o arquivo gerado na pasta `copias`.
- [ ] Reiniciar o Windows e repetir a abertura (confirma que nada depende do
      terminal aberto).
- [ ] Testar a impressão do comprovante **interno** (não é documento fiscal).

---

## Desinstalação

**Instalador (Caminho A/C):** *Configurações* → *Aplicativos* → *Aplicativos
instalados* → **Bússola Sistema PDV** → *Desinstalar*.

A desinstalação remove **o programa** e mantém a base em
`%LOCALAPPDATA%\BussolaPDV`. Os detalhes por instalador:

- **`.exe` (Inno Setup)** — desinstala por usuário, sem UAC, sem tocar na base.
- **`.msi` da `v1.0.1` em diante (por máquina)** — a desinstalação pede UAC
  (elevação automática) e preserva a base e os atalhos de todos os usuários.
- **`.msi` da `v1.0.0` ou anterior (por usuário) — "Erro: 5" nos arquivos
  `D:\Config.Msi\*.rbf`:** em algumas máquinas a desinstalação exibia uma
  sequência interminável de diálogos “Não foi possível definir segurança de
  arquivo para o arquivo …Config.Msi\<nome>.rbf. Erro: 5.”. É uma limitação do
  Windows Installer: a instalação por usuário não é elevada e o serviço não
  consegue definir a segurança dos arquivos de rollback `.rbf` quando a pasta
  `Config.Msi` vai parar numa unidade não-sistema (por exemplo `D:\`, a unidade
  com mais espaço livre no momento, ou unidade de onde você abriu o `.msi`).
  Para remover o `.msi` antigo:

  1. Feche o Bússola PDV e qualquer janela dele em segundo plano; se preciso:

     ```bat
     taskkill /F /IM BussolaPDV.exe /IM BussolaPDV-console.exe
     ```

  2. Descubra o código do produto (GUID) na própria tela de *Aplicativos
     instalados* (ou, no PowerShell):

     ```powershell
     Get-CimInstance Win32_Product -Filter "Name like '%ssola%'" |
         Select-Object Name, IdentifyingNumber
     ```

  3. Desinstale **pelo mesmo usuário que instalou**, em um Prompt de Comando
     normal (sem elevar), desligando o rollback:

     ```bat
     msiexec /x {GUID-DO-PRODUTO} /qb DISABLEROLLBACK=1
     ```

     `DISABLEROLLBACK=1` pula a criação dos `.rbf` — seguro aqui porque a
     desinstalação remove só o programa, nunca a base em
     `%LOCALAPPDATA%\BussolaPDV`.

  4. Se ainda falhar, um **administrador** precisa remover a pasta de rollback
     corrompida e repetir o passo 3:

     ```bat
     rd /s /q D:\Config.Msi
     ```

     (apague `<unidade>\Config.Msi` da unidade indicada no erro — por exemplo
     `D:\Config.Msi`. Essa pasta não contém dados pessoais seus: são arquivos
     temporários de rollback de instalações anteriores.)

  5. Instale a `v1.0.1` (`.msi` por máquina, com UAC) ou o `setup.exe` por
     usuário. A base continua intocada. Para apagar também os dados (irreversível): apague
essa pasta depois de guardar a cópia de segurança. Se quiser zerar a instalação
mantendo o programa, apague apenas `pdv.db`, `pdv.db-wal` e `pdv.db-shm` — na
próxima abertura o programa volta ao assistente de primeiro uso.

**Código (Caminho B):** `deactivate` e apague a pasta do projeto; a base fica em
`%LOCALAPPDATA%\BussolaPDV` (Caminho A) ou em `dados\` dentro do projeto
(Caminho B), dependendo do `--banco` que você escolheu.

---

## Reinstalar o programa sem perder os dados

A base **não** fica na pasta do programa (fica em `%LOCALAPPDATA%\BussolaPDV` ou
na pasta escolhida no primeiro uso). Desinstalar e reinstalar não apaga os dados.
Para não depender da sorte:

1. **Antes de desinstalar**, gere uma cópia: `Backup\backup_externo.bat` (na
   pasta do programa) ou *Administração › Manutenção › Gerar cópia agora*.
2. **Leve a cópia para fora da máquina** (pen drive). A pasta de dados também
   pode ser copiada inteira com o programa fechado.
3. Anote a pasta de dados em uso: `bussola dados --mostrar`.
4. Desinstale/reinstale. O instalador não toca na pasta de dados.
5. Abra o programa; se ele não achar a base esperada, aponte a pasta em
   *Administração › Manutenção › Alterar pasta dos dados…*.
6. Confira **Vendas** do dia e **Fechamento do dia** antes de voltar a vender.

Se o programa **não abrir**, o backup continua possível: `Backup\backup_externo.bat`
usa só o Python padrão e não depende do aplicativo. O guia completo, com
recuperação de base danificada e migração para outro computador, está em
[docs/BACKUP.md](BACKUP.md).

---

## Fuso horário (a causa do `WinError 32` no primeiro uso)

O PDV grava instantes em UTC e mostra tudo no fuso da loja
(`America/Sao_Paulo` por padrão). Para isso usa `zoneinfo`, que busca a base
IANA — **o Windows não traz essa base**: ela vem no pacote `tzdata`.

Sem `tzdata` o primeiro uso falhava assim (versões até 0.8.1):

```
ZoneInfoNotFoundError: No time zone found with key America/Sao_Paulo
```
…e, por causa de onde a exceção nascia, a tela mostrava outra coisa:

```
PermissionError: [WinError 32] O arquivo já está sendo usado por outro processo:
'D:\pdv\pdv.db' -> 'D:\pdv\pdv.db.antigo-20261112-143800'
```

A partir da **0.8.2** isso não trava mais nada:

1. `tzdata` é dependência de execução e vai dentro do `.exe` (ver
   `empacotamento/bussola.spec`).
2. Se ainda faltar, o programa **continua abrindo** com deslocamento fixo
   (`UTC-03:00` para São Paulo) e grava o aviso em `logs/erros.log`.
3. Só base realmente inutilizável é posta de lado: um erro de fuso não move mais
   o `pdv.db`.

Confira o ambiente com:

```bat
bussola relogio
```

Saída esperada: `Fuso em uso: America/Sao_Paulo` e `Base IANA de fusos: OK`.
Se aparecer `Aviso: … falta o pacote tzdata`, rode `python -m pip install tzdata`.

> **Recuperando a base que foi movida pela versão antiga.** As versões até 0.8.1
> podiam empurrar uma base boa para `pdv.db.antigo-AAAAAMMDD-HHMMSS`. Para voltar:
> feche o programa, apague o `pdv.db` novo (se estiver vazio) e renomeie o
> `.antigo-…` para `pdv.db`.

---

## Problemas comuns

| Sintoma | Causa provável | O que fazer |
| --- | --- | --- |
| `'py' não é reconhecido...` | Python fora do PATH | reinstale marcando “Add python.exe to PATH”, ou use o atalho *Python 3.12* do Menu Iniciar |
| `'bussola' não é reconhecido...` | ambiente virtual não ativado | `.venv\Scripts\activate` antes de qualquer comando `bussola` |
| `ImportError: DLL load failed while importing QtCore` | falta o *Visual C++ Redistributable* ou wheel corrompido | instale `vc_redist.x64.exe`; depois `python -m pip install --force-reinstall PySide6-Essentials` |
| Duplo clique no `.exe` não abre nada | erro silencioso em app sem console | rode `BussolaPDV-console.exe` no Prompt de Comando e leia a mensagem |
| `database is locked` | outra instância aberta, ou base em pasta sincronizada/rede | feche as outras instâncias; mova a base para disco local |
| “Nenhuma cópia automática” em Manutenção | pasta de cópias sem permissão de escrita (por exemplo, escolhida dentro de `Program Files`) | escolha outra pasta em *Manutenção › Destino das cópias* |
| Ainda tenho os dados, mas o programa não abre | base corrompida ou atualização interrompida | `Backup\backup_externo.bat recuperar` e depois `verificar`; se não servir, restaure a cópia mais recente ([docs/BACKUP.md](BACKUP.md)) |
| `ModuleNotFoundError: No module named 'tzdata'` ou `ZoneInfoNotFoundError: No time zone found with key America/Sao_Paulo` | Python do Windows sem a base IANA de fusos | `python -m pip install tzdata` (ou reinstale com `pip install -e .`). Nas versões até 0.8.1 o erro aparecia como **`PermissionError: [WinError 32] … pdv.db já está sendo usado`** — era só o sintoma |
| Mensagem `A base anterior não estava utilizável … guardada como pdv.db.antigo-AAAA…DB` | a base aberta não era um SQLite válido (instalação interrompida) | se havia vendas nela, pare o programa, renomeie o `.antigo-…` de volta para `pdv.db` e peça suporte; senão, ignore |
| “Não há nenhum usuário” na tela de login | base criada mas sem Admin Master | rode `bussola init --forcar` (apaga a base) ou, no executável, apague `pdv.db` e reabra |
| Esqueci a senha do Admin Master | Argon2id não é reversível | entre como outro Admin Master e redefina; se não houver, a base só pode ser recriada (perde-se o histórico) |
| Instalador avisa “não assinado” | sem certificado de assinatura de código | ver [SmartScreen e antivírus](#smartscreen-e-antivírus) |
| Tela cortada em notebook 1366×768 | janela mínima é 803×760 + barra de tarefas | recolha a barra lateral (botão de menu) e use a janela maximizada; a resolução mínima confortável é 1366×768 |
| Impressora térmica sai com caracteres estranhos | driver/acentuação da impressora | teste a impressão de texto puro no Windows; o projeto não homologou modelos de impressora |

Se o problema não estiver aqui, abra uma issue em
<https://github.com/davidcreator/bussolapdv/issues> com: versão (`--version`),
saída do `BussolaPDV-console.exe`, versão do Windows e o que você fez antes.

---

## Resumo em uma tela

**Usar:** baixar `BussolaPDV-<versão>-setup.exe` → executar → “Mais informações /
Executar assim mesmo” → instalar → informar loja, usuário e senha → entrar.

**Rodar do código:**

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
bussola init --banco dados\pdv.db --admin-login master --admin-nome "Seu Nome"
bussola-pdv --banco dados\pdv.db
```

**Compilar:**

```bat
python -m pip install -e ".[empacotamento]"
powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1
```

Voltar ao [README](../README.md).
