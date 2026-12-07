<#
.SYNOPSIS
    Compila o Bússola PDV para Windows (executável portátil, setup .exe e setup .msi).

.DESCRIPTION
    Executa o caminho completo em uma máquina Windows com Python 3.12+ (x64):

      1. cria/atualiza .venv
      2. instala o pacote com as dependências de empacotamento
      3. (opcional) roda testes (pytest) e lint (ruff)
      4. gera os ícones e imagens do assistente (gerar_icone.py) — idempotente
      5. roda PyInstaller com empacotamento\bussola.spec      -> dist\BussolaPDV\
      6. gera o pacote portátil (.zip)                        -> dist\BussolaPDV-<v>-win64.zip
      7. roda Inno Setup 6 (se instalado)                     -> dist\instalador\BussolaPDV-<v>-setup.exe
      8. roda WiX Toolset v5 (se instalado)                   -> dist\instalador\BussolaPDV-<v>-setup.msi
      9. gera hashes SHA-256                                  -> dist\instalador\SHA256SUMS.txt

    Requisitos:
      - Python 3.12+ x64 (https://www.python.org/downloads/windows/)
      - Para setup .exe: Inno Setup 6 (`winget install -e --id JRSoftware.InnoSetup`)
      - Para setup .msi: .NET SDK + WiX Toolset v5:
            dotnet tool install --global wix --version 5.0.2
            wix extension add -g WixToolset.UI.wixext/5.0.2

    IMPORTANTE: mantenha este arquivo em UTF-8 com BOM para compatibilidade com
    o Windows PowerShell 5.1.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1
    powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1 -SemTestes
    powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1 -SemMsi
    powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1 -SemInstalador
#>
[CmdletBinding()]
param(
    [switch]$SemInstalador,
    [switch]$SemExe,
    [switch]$SemMsi,
    [switch]$SemTestes,
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"
$Raiz = Split-Path -Parent $PSScriptRoot
Set-Location $Raiz

$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

function Passo($texto) {
    Write-Host "`n=== $texto ===" -ForegroundColor Cyan
}

function ChecarSaida($descricao) {
    if ($LASTEXITCODE -ne 0) {
        throw "Falhou: $descricao (código de saída $LASTEXITCODE)."
    }
}

function ResolverPython([string]$preferido) {
    if ($preferido) {
        $partes = $preferido.Trim().Split(" ", [System.StringSplitOptions]::RemoveEmptyEntries)
        return @{ Exe = $partes[0]; Args = @($partes | Select-Object -Skip 1) }
    }

    $candidatos = @(
        @{ Exe = "py";     Args = @("-3.12") },
        @{ Exe = "py";     Args = @("-3.13") },
        @{ Exe = "py";     Args = @("-3") },
        @{ Exe = "python"; Args = @() }
    )
    foreach ($c in $candidatos) {
        if (-not (Get-Command $c.Exe -ErrorAction SilentlyContinue)) { continue }
        try {
            $ok = & $c.Exe @($c.Args) -c "import sys, struct; print('OK' if sys.version_info >= (3, 12) and struct.calcsize('P') == 8 else 'NO')" 2>$null
            if ($LASTEXITCODE -eq 0 -and ($ok | Out-String).Trim() -eq "OK") {
                return $c
            }
        } catch {
            continue
        }
    }
    throw "Python 3.12+ (64 bits) não encontrado. Instale em https://www.python.org/downloads/windows/ marcando 'Add python.exe to PATH'."
}

Passo "Ambiente virtual"
$Py = Join-Path $Raiz ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) {
    $pyBase = ResolverPython $Python
    Write-Host "Usando: $($pyBase.Exe) $($pyBase.Args -join ' ')"
    & $pyBase.Exe @($pyBase.Args) -m venv .venv
    ChecarSaida "criação do ambiente virtual (.venv)"
}

& $Py -m pip install --upgrade pip wheel
ChecarSaida "atualização do pip/wheel"
& $Py -m pip install -e ".[empacotamento]"
ChecarSaida "instalação das dependências de empacotamento"

Passo "Versão do pacote"
$versao = (& $Py -c "import bussola_pdv; print(bussola_pdv.__version__)").Trim()
ChecarSaida "leitura da versão do pacote"
Write-Host "Versão: $versao"

if (-not $SemTestes) {
    Passo "Testes e análise estática"
    & $Py -m pip install -e ".[dev]"
    ChecarSaida "instalação das dependências de desenvolvimento"
    $env:QT_QPA_PLATFORM = "offscreen"
    $pastaFontes = Join-Path $env:WINDIR "Fonts"
    if (Test-Path $pastaFontes) {
        $env:QT_QPA_FONTDIR = $pastaFontes
    }
    & $Py -m pytest tests -q
    ChecarSaida "suíte de testes (pytest)"
    & $Py -m ruff check src tests
    ChecarSaida "lint (ruff)"
}

Passo "Ícone e imagens do assistente"
$env:QT_QPA_PLATFORM = "offscreen"
& $Py empacotamento\gerar_icone.py
ChecarSaida "geração de ícones"

Passo "PyInstaller (onedir)"
& $Py -m PyInstaller --noconfirm --clean empacotamento\bussola.spec
ChecarSaida "PyInstaller"
if (-not (Test-Path "dist\BussolaPDV\BussolaPDV.exe")) {
    throw "PyInstaller não produziu dist\BussolaPDV\BussolaPDV.exe"
}

Passo "Teste de fumaça do executável"
$saidaVersao = (& "dist\BussolaPDV\BussolaPDV-console.exe" --version 2>&1 | Out-String).Trim()
ChecarSaida "BussolaPDV-console.exe --version"
Write-Host $saidaVersao
if ($saidaVersao -notmatch "B.ssola") {
    throw "O executável não respondeu corretamente ao --version: $saidaVersao"
}

Passo "Pacote portátil (.zip)"
$pastaDist = Join-Path $Raiz "dist\BussolaPDV"
Copy-Item "empacotamento\AVISO.txt" (Join-Path $pastaDist "AVISO.txt") -Force
Copy-Item "empacotamento\LEIA-ME.txt" (Join-Path $pastaDist "LEIA-ME.txt") -Force
$pastaBackup = Join-Path $pastaDist "Backup"
New-Item -ItemType Directory -Path $pastaBackup -Force | Out-Null
Copy-Item "ferramentas\backup_externo.py" $pastaBackup -Force
Copy-Item "ferramentas\backup_externo.bat" $pastaBackup -Force
Copy-Item "docs\BACKUP.md" $pastaBackup -Force

$zip = Join-Path $Raiz "dist\BussolaPDV-$versao-win64.zip"
if (Test-Path $zip) { Remove-Item $zip -Force }
Compress-Archive -Path "$pastaDist\*" -DestinationPath $zip -CompressionLevel Optimal
Write-Host "Gerado: $zip"

$artefatos = [System.Collections.Generic.List[string]]::new()
$artefatos.Add($zip)

$dirInstalador = Join-Path $Raiz "dist\instalador"
New-Item -ItemType Directory -Path $dirInstalador -Force | Out-Null

if (-not $SemInstalador -and -not $SemExe) {
    Passo "Instalador .exe (Inno Setup 6)"
    $isccCmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue
    $iscc = if ($isccCmd) {
        $isccCmd.Source
    } else {
        @(
            "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
            "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
            "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
        ) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
    }

    if (-not $iscc) {
        Write-Warning "Inno Setup 6 não encontrado. Instale com:"
        Write-Warning "  winget install -e --id JRSoftware.InnoSetup"
    } else {
        Write-Host "Usando ISCC: $iscc"
        & $iscc "/DAppVersion=$versao" "empacotamento\instalador.iss"
        ChecarSaida "Inno Setup (ISCC.exe)"
        $setupExe = Join-Path $dirInstalador "BussolaPDV-$versao-setup.exe"
        if (-not (Test-Path $setupExe)) {
            throw "O Inno Setup não gerou $setupExe"
        }
        $artefatos.Add($setupExe)
        Write-Host "Gerado: $setupExe"
    }
}

if (-not $SemInstalador -and -not $SemMsi) {
    Passo "Instalador .msi (WiX Toolset v5)"
    $wixCmd = Get-Command wix.exe -ErrorAction SilentlyContinue
    $wix = if ($wixCmd) {
        $wixCmd.Source
    } else {
        @(
            "$env:USERPROFILE\.dotnet\tools\wix.exe",
            "$env:ProgramFiles\WiX Toolset v5\bin\wix.exe"
        ) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
    }

    if (-not $wix) {
        Write-Warning "WiX Toolset não encontrado. Para gerar o .msi, instale o .NET SDK e execute:"
        Write-Warning "  dotnet tool install --global wix --version 5.0.2"
        Write-Warning "  wix extension add -g WixToolset.UI.wixext/5.0.2"
    } else {
        Write-Host "Usando WiX: $wix"
        $setupMsi = Join-Path $dirInstalador "BussolaPDV-$versao-setup.msi"
        if (Test-Path $setupMsi) { Remove-Item $setupMsi -Force }
        $extList = (& $wix extension list -g 2>&1 | Out-String)
        if ($extList -notmatch "WixToolset\.UI\.wixext") {
            Write-Host "Instalando extensão WixToolset.UI.wixext..."
            & $wix extension add -g WixToolset.UI.wixext/5.0.2
            ChecarSaida "instalação da extensão WixToolset.UI.wixext"
        }
        & $wix build `
            -arch x64 `
            -culture pt-BR `
            -ext WixToolset.UI.wixext `
            -b (Join-Path $Raiz "empacotamento") `
            -d "AppVersion=$versao" `
            -d "SourceDir=$pastaDist" `
            -o $setupMsi `
            "empacotamento\instalador.wxs"
        ChecarSaida "WiX Toolset (wix build)"
        if (-not (Test-Path $setupMsi)) {
            throw "O WiX Toolset não gerou $setupMsi"
        }
        $artefatos.Add($setupMsi)
        Write-Host "Gerado: $setupMsi"
    }
}

Passo "Hashes SHA-256"
$arquivoHashes = Join-Path $dirInstalador "SHA256SUMS.txt"
$linhasHash = foreach ($item in $artefatos) {
    $h = (Get-FileHash -Path $item -Algorithm SHA256).Hash.ToLowerInvariant()
    "$h  $([System.IO.Path]::GetFileName($item))"
}
[System.IO.File]::WriteAllLines($arquivoHashes, $linhasHash, (New-Object System.Text.UTF8Encoding($false)))
Get-Content $arquivoHashes

Passo "Pronto"
Write-Host "Executável: dist\BussolaPDV\BussolaPDV.exe"
foreach ($item in $artefatos) {
    $mb = [Math]::Round((Get-Item $item).Length / 1MB, 1)
    Write-Host "Artefato:   $item ($mb MB)"
}
Write-Host "Checksums:  $arquivoHashes"
Write-Host "`nLembrete: sem assinatura digital o Windows SmartScreen vai exibir aviso no primeiro uso." -ForegroundColor Yellow
