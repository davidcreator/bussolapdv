"""Imagens da identidade visual do programa (empacotadas junto do código).

Por que estão dentro do pacote, e não em `docs/` ou na raiz:

* o executável do Windows carrega os arquivos por caminho relativo ao pacote
  (ver `empacotamento/bussola.spec`) — se ficassem fora, o `.exe` abriria sem
  logo;
* a interface não depende de rede nem de arquivo do usuário para desenhar a
  marca oficial.

Arquivos principais usados em tempo de execução:

``logo_mini.png``
    Bússola com o "B" (450×450, fundo transparente, tinta única `#334476`). É o
    símbolo do menu lateral e uma das resoluções do ícone da janela.
``logo_comercial.png``
    Assinatura horizontal "Bussola PDV · sua loja sempre no rumo certo"
    (1024×451, fundo transparente, `#334476`, derivada de
    `logo-bussola-pdv-completo.png`). Aparece no login, no primeiro uso e na
    área administrativa, nítida em monitores HiDPI e dentro do limite de 200 KB.

Matrizes em alta resolução e conjunto de ícones multi-resolução (usados no
`QIcon` da janela e por `empacotamento/gerar_icone.py` sem *upscale*):

``logo-bussola-pdv-completo.png``
    Assinatura horizontal mestre (3072×1352, fundo transparente, `#334476`).
``logo-bussolapdv-mini.png``
    Símbolo mestre em alta resolução (2547×2564, fundo transparente, `#334476`).
``icon-1024x1024.png``, ``icon-512x512.png``, ``icon-192x192.png``, ``icon-144x144.png``
    Ícones quadrados dedicados por resolução.
``favicon-32x32.png``, ``favicon-16x16.png``, ``apple-touch-icon.png``
    Ícones pequenos (16×16, 32×32) e ícone de atalho (180×180).
``mini-logo.png``
    Cópia de referência do símbolo 450×450 (mesmo conteúdo de `logo_mini.png`).

Todos são monocromáticos (azul-marinho `#334476`) com alfa: por isso a interface
pode tingi-los com a cor da paleta sem perder desenho — ver `ui/identidade.py`.
"""
