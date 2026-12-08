"""Contratos do conteúdo de GitHub Releases (`docs/releases/`, `.github/release.yml`)."""

from __future__ import annotations

import re
from pathlib import Path

from bussola_pdv import __version__

RAIZ = Path(__file__).resolve().parent.parent
RELEASE_YML = RAIZ / ".github" / "release.yml"
PASTA_RELEASES = RAIZ / "docs" / "releases"
GUIA_RELEASES = RAIZ / "docs" / "RELEASES.md"
NOTAS_ATUAIS = PASTA_RELEASES / f"v{__version__}.md"
MODELO = PASTA_RELEASES / "TEMPLATE.md"
WORKFLOW_WINDOWS = RAIZ / ".github" / "workflows" / "windows.yml"
WORKFLOW_RELEASE = RAIZ / ".github" / "workflows" / "release.yml"

MARCADOR_INICIO = "<!-- SHA256SUMS:START -->"
MARCADOR_FIM = "<!-- SHA256SUMS:END -->"
BASE_DOWNLOAD = f"https://github.com/davidcreator/bussolapdv/releases/download/v{__version__}"


def test_configuracao_release_yml_tem_categorias() -> None:
    texto = RELEASE_YML.read_text(encoding="utf-8")
    assert "changelog:" in texto
    assert "categories:" in texto
    assert "Novidades" in texto
    assert "Correções" in texto


def test_notas_da_versao_atual_existem_e_citam_pacotes() -> None:
    assert NOTAS_ATUAIS.is_file(), f"Faltando notas de release para v{__version__}: {NOTAS_ATUAIS}"
    texto = NOTAS_ATUAIS.read_text(encoding="utf-8")
    for obrigatorio in (
        f"BussolaPDV-{__version__}-setup.exe",
        f"BussolaPDV-{__version__}-setup.msi",
        f"BussolaPDV-{__version__}-win64.zip",
        f"BussolaPDV-{__version__}-linux-x86_64.tar.gz",
        f"BussolaPDV-{__version__}-macos.dmg",
        f"BussolaPDV-{__version__}-macos.zip",
        "SHA256SUMS.txt",
        "ADR-029",
        "GPL-2.0-or-later",
        "CONTRIBUINDO.md",
        "contato@davidalmeida.xyz",
        "qr-pix.svg",
        MARCADOR_INICIO,
        MARCADOR_FIM,
    ):
        assert obrigatorio in texto, f"Ausente em {NOTAS_ATUAIS.name}: {obrigatorio}"
    assert texto.index(MARCADOR_INICIO) < texto.index(MARCADOR_FIM)


def test_notas_de_release_usam_urls_absolutas_em_midias() -> None:
    """GitHub Releases não resolve caminhos relativos em `<img src>` ou `<source srcset>`."""
    for arquivo in (NOTAS_ATUAIS, MODELO):
        texto = arquivo.read_text(encoding="utf-8")
        for url in re.findall(r'(?:src|srcset)="([^"]+)"', texto):
            assert url.startswith("https://"), f"URL relativa em {arquivo.name}: {url}"


def test_modelo_e_guia_de_releases_existem() -> None:
    modelo = MODELO.read_text(encoding="utf-8")
    assert "__VERSAO__" in modelo
    assert MARCADOR_INICIO in modelo
    assert MARCADOR_FIM in modelo

    guia = GUIA_RELEASES.read_text(encoding="utf-8")
    for item in ("pyproject.toml", "versao_info.txt", "instalador.iss", "instalador.wxs", "git tag"):
        assert item in guia, f"Ausente em docs/RELEASES.md: {item}"


def test_workflow_windows_usa_notas_versionadas() -> None:
    texto = WORKFLOW_WINDOWS.read_text(encoding="utf-8")
    assert r"docs\releases\$tag.md" in texto
    assert MARCADOR_INICIO in texto
    assert MARCADOR_FIM in texto
    assert "--notes-file" in texto
    assert "--draft" in texto
    assert "isDraft" in texto


def test_links_diretos_de_download_batem_com_a_versao() -> None:
    pacotes_todos = (
        f"BussolaPDV-{__version__}-setup.exe",
        f"BussolaPDV-{__version__}-setup.msi",
        f"BussolaPDV-{__version__}-win64.zip",
        f"BussolaPDV-{__version__}-linux-x86_64.tar.gz",
        f"BussolaPDV-{__version__}-macos.dmg",
        f"BussolaPDV-{__version__}-macos.zip",
        "SHA256SUMS.txt",
    )
    for caminho in (NOTAS_ATUAIS, RAIZ / "README.md", RAIZ / "docs" / "PACOTES.md"):
        texto = caminho.read_text(encoding="utf-8")
        for pacote in pacotes_todos:
            esperado = f"{BASE_DOWNLOAD}/{pacote}"
            assert esperado in texto, f"Link ausente em {caminho.name}: {esperado}"

    doc_win = (RAIZ / "docs" / "INSTALACAO_WINDOWS.md").read_text(encoding="utf-8")
    for pacote in (
        f"BussolaPDV-{__version__}-setup.exe",
        f"BussolaPDV-{__version__}-setup.msi",
        f"BussolaPDV-{__version__}-win64.zip",
        "SHA256SUMS.txt",
    ):
        assert f"{BASE_DOWNLOAD}/{pacote}" in doc_win


def test_workflow_publicar_release_reune_plataformas_com_seguranca() -> None:
    texto = WORKFLOW_RELEASE.read_text(encoding="utf-8")
    assert "workflow_dispatch:" in texto
    assert "bussolapdv-windows" in texto
    assert "bussolapdv-linux" in texto
    assert "bussolapdv-macos" in texto
    assert "SHA256SUMS.txt" in texto
    assert "REL_TAG: ${{ inputs.tag }}" in texto
    assert "shell=True" not in texto
