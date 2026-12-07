"""Gera os ícones da instalação a partir dos **arquivos oficiais** do programa.

Antes (até a v0.10.1) este script desenhava uma bússola genérica com `QPainter`
porque não havia logo. Agora os arquivos oficiais ficam em
`src/bussola_pdv/recursos/` (`favicon-16x16.png`, `favicon-32x32.png`,
`icon-144x144.png`, `apple-touch-icon.png`, `icon-192x192.png`, `logo_mini.png`,
`icon-512x512.png` e `icon-1024x1024.png`). O script **não redesenha nada** —
aproveita o PNG nativo quando a resolução coincide e reduz a partir de
`icon-1024x1024.png` (sem *upscale*, com fallback para `logo_mini.png`) nos
demais tamanhos (ADR-028).

O que é produzido:

======================================  ======================================
`empacotamento/bussola.ico`             ícone do `.exe` e do atalho, 7 tamanhos
`empacotamento/bussola.icns`            ícone do `.app` no macOS, 5 tamanhos
`empacotamento/bussola.png`             PNG 256 para documentação/loja
`empacotamento/instalador_pequeno.bmp`  55×55 do assistente de instalação (Inno)
`empacotamento/instalador_lateral.bmp`  164×314 do assistente de instalação
======================================  ======================================

O `.ico` é montado com a biblioteca padrão (cada entrada é um PNG completo,
aceito desde o Windows Vista); não há dependência de Pillow.

Uso (na raiz do repositório)::

    QT_QPA_PLATFORM=offscreen PYTHONPATH=src python3 empacotamento/gerar_icone.py

Os arquivos gerados são versionados: o build no Windows não precisa rodar este
script de novo, mas `build_windows.ps1` roda por garantia.

Limite conhecido: abaixo de 32 px o desenho da bússola fica apertado (16 px tem
16×16 pixels para tudo). O ícone continua legível como silhueta — e por isso o
menu lateral usa 22 px e o executável usa a lista completa de tamanhos, deixando
o Windows escolher.
"""

from __future__ import annotations

import struct
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
TAMANHOS = (16, 24, 32, 48, 64, 128, 256)

#: Arquivos nativos por resolução em `src/bussola_pdv/recursos/`. Quando o lado
#: pedido coincide com um arquivo pronto, ele é usado diretamente (sem reescalar);
#: para tamanhos intermediários (24, 48, 64, 128, 256…), reduzimos a partir de
#: `icon-1024x1024.png` (evitando *upscale*).
ICONES_NATIVOS: dict[int, str] = {
    16: "favicon-16x16.png",
    32: "favicon-32x32.png",
    144: "icon-144x144.png",
    180: "apple-touch-icon.png",
    192: "icon-192x192.png",
    450: "logo_mini.png",
    512: "icon-512x512.png",
    1024: "icon-1024x1024.png",
}

#: Fundo das imagens do assistente de instalação. O Inno Setup desenha BMP sem
#: transparência; fundo branco é o do próprio assistente.
FUNDO_INSTALADOR = "#FFFFFF"
#: Medidas do assistente (Inno Setup, WizardStyle=modern).
LADO_PEQUENO = 55
LATERAL = (164, 314)


def _pasta_recursos() -> Path:
    """Resolve `bussola_pdv/recursos` sem exigir `pip install` prévio."""
    raiz_src = RAIZ / "src"
    if str(raiz_src) not in sys.path:
        sys.path.insert(0, str(raiz_src))
    from bussola_pdv.ui.identidade import pasta_de_recursos

    return pasta_de_recursos()


def _recursos():
    """Devolve a matriz quadrada de maior resolução (`icon-1024x1024.png` ou `logo_mini.png`)."""
    pasta = _pasta_recursos()
    mestre = pasta / "icon-1024x1024.png"
    if mestre.is_file():
        return mestre, mestre.name
    from bussola_pdv.ui.identidade import LOGO_MINI

    return pasta / LOGO_MINI, LOGO_MINI


def _garantir_aplicacao() -> None:
    """QPainter/QPixmap precisam de QGuiApplication (mesmo sem janela)."""
    from PySide6.QtGui import QGuiApplication

    if QGuiApplication.instance() is None:
        QGuiApplication(sys.argv[:1] or ["gerar-icone"])


def _imagem(tamanho: int):
    """Logo oficial em `tamanho`×`tamanho`: usa PNG nativo quando existe ou reduz da matriz."""
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage, QPainter, QPixmap

    pasta = _pasta_recursos()
    nome_nativo = ICONES_NATIVOS.get(tamanho)
    origem = pasta / nome_nativo if nome_nativo and (pasta / nome_nativo).is_file() else _recursos()[0]
    fonte = QPixmap(str(origem))
    if fonte.isNull():  # pragma: no cover - arquivo corrompido no repositório
        raise SystemExit(f"Logo do programa ilegível: {origem}")

    if fonte.width() == tamanho and fonte.height() == tamanho:
        return fonte.toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)

    # A matriz é quadrada (1024×1024) com folga transparente em volta: reduzir
    # direto para o quadro mantém a mesma margem e nitidez em todos os tamanhos.
    escalado = fonte.scaled(
        tamanho,
        tamanho,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    imagem = QImage(tamanho, tamanho, QImage.Format.Format_ARGB32_Premultiplied)
    imagem.fill(Qt.GlobalColor.transparent)
    pintor = QPainter(imagem)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pintor.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    pintor.drawPixmap(
        (tamanho - escalado.width()) // 2, (tamanho - escalado.height()) // 2, escalado
    )
    pintor.end()
    return imagem


def _png(imagem) -> bytes:
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice

    dados = QByteArray()
    buffer = QBuffer(dados)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    imagem.save(buffer, "PNG")
    buffer.close()
    return bytes(dados)


def montar_ico(destino: Path, tamanhos: tuple[int, ...] = TAMANHOS) -> Path:
    """Escreve um `.ico` multi-resolução contendo PNGs."""
    _garantir_aplicacao()
    imagens = [(t, _png(_imagem(t))) for t in tamanhos]
    cabecalho = struct.pack("<HHH", 0, 1, len(imagens))
    entradas = b""
    corpo = b""
    deslocamento = len(cabecalho) + 16 * len(imagens)
    for tamanho, dados in imagens:
        # 0 significa 256 no campo de largura/altura do formato ICO.
        medida = 0 if tamanho >= 256 else tamanho
        entradas += struct.pack(
            "<BBBBHHII", medida, medida, 0, 0, 1, 32, len(dados), deslocamento
        )
        deslocamento += len(dados)
        corpo += dados
    destino.write_bytes(cabecalho + entradas + corpo)
    return destino


#: Tipos de *chunk* do ICNS que aceitam PNG (Apple): 16, 32, 128, 256 e 512 px,
#: mais as variantes @2x. Só os quadrados que existem na origem são usados.
CHUNKS_ICNS = (
    ("icp5", 32),
    ("ic07", 128),
    ("ic08", 256),
    ("ic09", 512),
    ("ic10", 1024),
)


def montar_icns(destino: Path, tamanhos: tuple[tuple[str, int], ...] = CHUNKS_ICNS) -> Path:
    """Escreve um `.icns` (contêiner da Apple) com PNGs dentro.

    O formato é simples: a assinatura `icns`, o tamanho total em big-endian e, na
    sequência, blocos de `tipo (4 bytes) + tamanho (4 bytes) + PNG`. O Finder lê
    PNG desde o Mac OS X 10.7, então não é preciso converter para o formato
    antigo (RGB cru) nem usar `iconutil` — que só existe no macOS.
    """
    _garantir_aplicacao()
    corpo = b""
    for tipo, lado in tamanhos:
        dados = _png(_imagem(lado))
        corpo += tipo.encode("ascii") + struct.pack(">I", len(dados) + 8) + dados
    destino.write_bytes(b"icns" + struct.pack(">I", len(corpo) + 8) + corpo)
    return destino


def desenhar_bmp(destino: Path, largura: int, altura: int, *, altura_do_logo: int) -> Path:
    """Imagem do assistente de instalação: logo centralizado sobre fundo branco.

    O Inno Setup **não aceita PNG transparente** em `WizardImageFile`; ele quer
    BMP. Então o fundo é pintado de branco e o logo entra por cima, preservando o
    canal alfa no desenho.
    """
    from PySide6.QtGui import QColor, QImage, QPainter

    _garantir_aplicacao()
    imagem = QImage(largura, altura, QImage.Format.Format_RGB32)
    imagem.fill(QColor(FUNDO_INSTALADOR))
    pintor = QPainter(imagem)
    pintor.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    pintor.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    logo = _imagem(altura_do_logo)
    pintor.drawImage((largura - altura_do_logo) // 2, (altura - altura_do_logo) // 2, logo)
    pintor.end()
    if not imagem.save(str(destino), "BMP"):  # pragma: no cover - falha de escrita
        raise SystemExit(f"Não foi possível gravar {destino}")
    return destino


def main() -> int:
    ico = montar_ico(AQUI / "bussola.ico")
    icns = montar_icns(AQUI / "bussola.icns")
    _imagem(256).save(str(AQUI / "bussola.png"), "PNG")
    pequeno = desenhar_bmp(
        AQUI / "instalador_pequeno.bmp", LADO_PEQUENO, LADO_PEQUENO, altura_do_logo=44
    )
    lateral = desenhar_bmp(
        AQUI / "instalador_lateral.bmp", LATERAL[0], LATERAL[1], altura_do_logo=120
    )
    _, nome = _recursos()
    print(f"Origem: {nome}")
    print(f"Ícone gerado: {ico} ({ico.stat().st_size / 1024:.1f} kB, {len(TAMANHOS)} tamanhos)")
    print(f"Ícone do macOS: {icns} ({icns.stat().st_size / 1024:.1f} kB, {len(CHUNKS_ICNS)} tamanhos)")
    print(f"PNG de referência: {AQUI / 'bussola.png'}")
    print(f"Assistente (pequeno): {pequeno}")
    print(f"Assistente (lateral): {lateral}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
