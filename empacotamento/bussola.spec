# -*- mode: python ; coding: utf-8 -*-
"""Receita PyInstaller do Bússola PDV (modo onedir, sem console).

Rodar a partir da raiz do repositório:

    pip install -e ".[empacotamento]"
    pyinstaller --noconfirm --clean empacotamento/bussola.spec

Saída: ``dist/BussolaPDV/`` com ``BussolaPDV.exe`` e ``BussolaPDV-console.exe``.

Por que **onedir** e não ``--onefile``: o onefile descompacta Qt em pasta
temporária a cada execução (abertura de 5–15 s e antivírus reclamando do
executável automático). Onedir abre rápido e o instalador empacota a pasta.
"""

import sys
from pathlib import Path

from PyInstaller.utils.hooks import (
    collect_data_files,
    collect_dynamic_libs,
    collect_submodules,
)

RAIZ = Path(SPECPATH).resolve().parent  # noqa: F821 - variável do PyInstaller
EMPACOTAMENTO = RAIZ / "empacotamento"
ICONE = EMPACOTAMENTO / "bussola.ico"
VERSAO = EMPACOTAMENTO / "versao_info.txt"

analise = Analysis(  # noqa: F821
    [str(EMPACOTAMENTO / "entrada.py")],
    pathex=[str(RAIZ / "src")],
    binaries=[
        # Biblioteca nativa do Argon2id (em argon2-cffi >= 21.2 fica em pacote próprio).
        *collect_dynamic_libs("_argon2_cffi_bindings"),
    ],
    # Ícones (SVG) e folha de estilo (QSS) são strings dentro do pacote, mas as
    # migrações do banco são arquivos .sql lidos por caminho relativo a
    # `migrador.py`. Sem esta linha o executável abre e falha em "no such table".
    datas=[
        (
            str(RAIZ / "src" / "bussola_pdv" / "infra" / "sqlite" / "migracoes"),
            "bussola_pdv/infra/sqlite/migracoes",
        ),
        # Fuso horário: o Windows não tem base IANA, `zoneinfo` lê o pacote
        # `tzdata`. Sem estas linhas o executável abre e morre no primeiro uso
        # com `ZoneInfoNotFoundError: America/Sao_Paulo`.
        *collect_data_files("tzdata"),
        # Logos oficiais (ADR-028). Ficam dentro do pacote porque a interface os
        # lê por caminho: sem esta linha o executável abre sem logo nenhum.
        (
            str(RAIZ / "src" / "bussola_pdv" / "recursos"),
            "bussola_pdv/recursos",
        ),
        # Backup externo: fica ao lado do executável para o dia em que o
        # programa não abre (não importa `bussola_pdv`, só a stdlib).
        (str(RAIZ / "ferramentas" / "backup_externo.py"), "Backup"),
        (str(RAIZ / "ferramentas" / "backup_externo.bat"), "Backup"),
        (str(RAIZ / "docs" / "BACKUP.md"), "Backup"),
    ],
    hiddenimports=[
        "bussola_pdv",
        "bussola_pdv.cli",
        "bussola_pdv.caminhos",
        "bussola_pdv.ui.app",
        "bussola_pdv.ui.primeiro_uso",
        # Imports tardios do Qt (impressão de cupom e ícones SVG).
        "PySide6.QtPrintSupport",
        "PySide6.QtSvg",
        # Argon2id é importado indiretamente pelo argon2-cffi via cffi.
        "_cffi_backend",
        *collect_submodules("argon2"),
        *collect_submodules("_argon2_cffi_bindings"),
        "tzdata",
        "zoneinfo",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "unittest",
        "doctest",
        "pydoc",
        "pytest",
        "ruff",
        "mypy",
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtMultimedia",
        "PySide6.Qt3DCore",
        "PySide6.QtCharts",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(analise.pure)  # noqa: F821

# Interface: sem janela de console preta atrás do PDV.
exe = EXE(  # noqa: F821
    pyz,
    analise.scripts,
    [],
    exclude_binaries=True,
    name="BussolaPDV",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # UPX + Qt = falso positivo de antivírus
    console=False,
    disable_windowed_traceback=False,
    icon=str(ICONE) if ICONE.exists() else None,
    version=str(VERSAO) if VERSAO.exists() else None,
)

# Diagnóstico: mesmo código, com console, para ver erro de inicialização.
exe_console = EXE(  # noqa: F821
    pyz,
    analise.scripts,
    [],
    exclude_binaries=True,
    name="BussolaPDV-console",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    icon=str(ICONE) if ICONE.exists() else None,
    version=str(VERSAO) if VERSAO.exists() else None,
)

pasta = COLLECT(  # noqa: F821
    exe,
    exe_console,
    analise.binaries,
    analise.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="BussolaPDV",
)

# macOS: o COLLECT acima é uma pasta; no macOS o que se abre com duplo clique é um
# `.app` (bundle). Só é criado quando a receita roda no macOS — no Windows e no
# Linux este bloco não existe.
if sys.platform == "darwin":
    ICONE_MACOS = EMPACOTAMENTO / "bussola.icns"
    V = ".".join(str(parte) for parte in __import__("bussola_pdv").__version__.split(".")[:3])
    aplicativo = BUNDLE(  # noqa: F821
        pasta,
        name="BussolaPDV.app",
        icon=str(ICONE_MACOS) if ICONE_MACOS.exists() else None,
        bundle_identifier="org.bussolapdv.pdv",
        info_plist={
            "CFBundleName": "Bússola PDV",
            "CFBundleDisplayName": "Bússola PDV",
            "CFBundleShortVersionString": V,
            "CFBundleVersion": V,
            "CFBundleInfoDictionaryVersion": "6.0",
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",
            "LSApplicationCategoryType": "public.app-category.business",
        },
    )
