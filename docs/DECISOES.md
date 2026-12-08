# Decisões de arquitetura (ADRs) e pendências

Formato curto: contexto → decisão → consequência. Toda decisão aqui é reversível com migração e
registro no CHANGELOG; decisões marcadas **PENDENTE** dependem do responsável pelo projeto.

---

## ADR-001 — Dinheiro em inteiro de centavos, percentual em pontos-base

**Contexto.** O protótipo usa `Double` no VBA e valores com ponto flutuante nas células. Erro de
centavo é inaceitável em caixa.
**Decisão.** Todo valor monetário é `int` de centavos (`Dinheiro`); percentual é `int` de pontos-base
(`Percentual`, 1% = 100 bp); quantidade é inteiro escalonado em milésimos (`Quantidade`). `float` é
recusado na API. Arredondamento é explícito, meio-para-cima, em inteiros.
**Consequência.** 100% determinístico e testável; exige conversão na borda (UI, importação).

## ADR-002 — SQLite local com WAL, `foreign_keys` e `synchronous=FULL`

**Contexto.** Queda de energia não pode gravar meia venda; o padrão do SQLite desliga FKs.
**Decisão.** `PRAGMA foreign_keys=ON`, `journal_mode=WAL`, `synchronous=FULL`, `busy_timeout=5000` em
toda conexão, e transações com `BEGIN IMMEDIATE`.
**Consequência.** Durabilidade e serialização de escritores. Custo: escrita um pouco mais lenta.
**Limite declarado:** não é solução multi-caixa em rede; arquivo em compartilhamento não é suportado.

## ADR-003 — Um único turno aberto por caixa, garantido pelo banco

**Decisão.** Índice parcial `UNIQUE (caixa_id) WHERE status='ABERTO'`.
**Consequência.** A corrida "dois caixas abrindo ao mesmo tempo" é resolvida pelo banco, não por
checagem na UI.

## ADR-004 — Idempotência na própria venda

**Decisão.** `vendas.chave_idempotencia UNIQUE`; repetir a mesma solicitação devolve a venda original
com `ja_existia=True`, sem nova gravação e sem nova baixa de estoque.
**Consequência.** Duplo clique e retentativa após falha são seguros. A sequência de cupom pode
"pular" um número em caso de rollback — melhor que número duplicado.

## ADR-005 — Trilha de auditoria append-only com encadeamento de hash

**Contexto.** O prompt mestre exige trilha append-only e reconhece que SQLite não é imutável.
**Decisão.** Tabela `auditoria` protegida por triggers que abortam `UPDATE`/`DELETE`; cada evento
carrega `hash_anterior` e `hash` SHA-256 sobre uma serialização canônica (incluindo o hash anterior).
`AuditoriaRepositorio.verificar()` recalcula a cadeia.
**Consequência.** Alteração local é detectável; **não** impede um administrador de reescrever o
arquivo inteiro. Compensação: backup externo + verificação periódica + revisão.
**Não prometemos:** imutabilidade criptográfica, WORM ou "à prova de fraude".

## ADR-006 — Pagamento eletrônico nasce PENDENTE

**Decisão.** PIX/cartão são gravados como `PENDENTE` até confirmação humana registrada
(`confirmacao_manual=1`). Nenhum campo preenchido confirma recebimento.
**Consequência.** O fechamento lista pendências de forma explícita. Parâmetro
`venda.exigir_confirmacao_eletronica` permite bloquear a finalização enquanto houver pendência.
**PENDENTE:** integração com adquirente/TEF (fora de escopo até haver contrato e homologação).

## ADR-007 — Perfis e autorização autenticada, não "nome do gerente"

**Decisão.** `Perfil` (ATENDENTE 20 / CONTABILIDADE 30 / GERENTE 40 / ADMIN 70 / ADMIN_MASTER 100)
mapeia ações nomeadas (`Acao`). Ação excepcional exige **outro usuário autenticado** com a permissão;
senha via Argon2id; bloqueio por tentativas com parâmetros configuráveis.
**Consequência.** Desconto excepcional, sangria, estoque negativo, cancelamento e ajuste sempre têm
autorizador identificado no evento de auditoria. Bancos antigos (`OPERADOR`, `ADMINISTRADOR`) são
convertidos pela migração `0003`; os nomes antigos continuam como apelidos de leitura no código.

## ADR-008 — Crediário sem encargos inventados

**Decisão.** O sistema calcula principal, parcelas, vencimentos (com trava de fim de mês),
recebimentos parciais e aging. **Não** aplica juros/multa sem política aprovada.
**Consequência.** Nada de cobrança indevida por padrão. `encargos_centavos` existe como campo, mas só
é preenchido quando alguém informar valor explícito.
**PENDENTE:** política de juros, multa, carência e renegociação.

## ADR-009 — IDs UUID; cupom é sequência transacional

**Decisão.** Chaves primárias em UUID4 (texto). Número de cupom vem de `sequencias` com
`UPDATE ... RETURNING` dentro da transação, no formato `serie-número`.
**Consequência.** Integrações futuras não dependem de contador. Correlação por ID é estável.

## ADR-010 — Datas: instante em UTC, data comercial separada

**Decisão.** `criado_em`/`aberto_em` em UTC ISO-8601 com timezone; `data_negocio` em ISO no fuso da
loja (`America/Sao_Paulo` por padrão). Relógio é injetado (`RelogioFixo` em testes).
**Consequência.** Testes determinísticos e relatórios que não mudam com o fuso do computador.

## ADR-011 — Nada de exclusão de histórico

**Decisão.** Vendas canceladas permanecem com status `CANCELADA` + eventos compensatórios; títulos
recebidos com estorno geram evento inverso; itens de venda não podem ser alterados (trigger).
**Consequência.** Relatórios sempre reconciliam por ID e status.

## ADR-012 — UI só apresentação

**Decisão.** Nenhum cálculo financeiro em widget. A tela monta um carrinho de domínio e chama um caso
de uso; erros de domínio viram mensagens com código estável.
**Consequência.** Testes de domínio cobrem as regras; testes de UI só cobrem integração.

## ADR-013 — A matriz de permissões pertence ao Admin Master

**Decisão.** As permissões de cada perfil são **dados** (`permissoes_perfil`), não código. Somente
quem tem `PERMISSAO_GERENCIAR` (exclusivo do `ADMIN_MASTER`) concede ou revoga. A coluna do master é
sempre integral e não editável; a instalação mantém no máximo um master ativo (índice único parcial) e
recusa rotações que a deixem sem master.
**Consequência.** Não existe autoelevação: ninguém altera o próprio perfil, gerencia par ou quem está
acima, e toda mudança é auditada com antes/depois. Perder acesso tem efeito imediato — a sessão
recarrega o usuário ao abrir a área administrativa. Custo aceito: se o master perder a senha, a
recuperação é operacional (procedimento documentado), não uma tela de "esqueci a senha".

## ADR-014 — Marca e tema são parâmetros, não código

**Decisão.** Nome da loja, razão social, CNPJ, endereço, rodapé do comprovante, logo (PNG em data URI)
e a paleta de cores vivem na tabela `parametros` sob o prefixo `marca.` (cores em `marca.tema.*`).
A folha de estilo é gerada a partir da paleta em tempo de execução; se a leitura falhar, cai no tema
padrão embutido.
**Consequência.** Nenhuma recompilação para trocar a identidade visual, e a UI inteira segue a mesma
paleta. Contraste texto/superfície é conferido na tela (WCAG AA) antes de salvar. Marca exige
`MARCA_GERENCIAR`; cores exigem `TEMA_GERENCIAR` — o master decide quem recebe cada uma.

## ADR-015 — Diagnóstico administrativo calculado, nunca digitado

**Decisão.** A tela "Visão geral" executa checagens reais (versão de Python/PySide6/SQLite, presença do
Argon2id, `PRAGMA integrity_check`, `foreign_keys`, `journal_mode`, `synchronous`, versão do esquema ×
migrações disponíveis, espaço livre, tamanho real da base somando o WAL, contagens e existência de
master ativo) e classifica cada linha em OK / Atenção / Erro.
**Consequência.** A tela responde "esta instalação está saudável?" sem terminal e sem texto fixo; um
problema real aparece em vermelho com o motivo. Restauração de cópia é exclusiva do master, verifica a
cópia antes de sobrescrever e guarda uma cópia do estado anterior ao lado do banco.

## ADR-016 — Interface no vocabulário do AdminLTE, com cor vinda do banco

**Decisão.** A casca (sidebar recolhível, topbar, cabeçalho com trilha, cartões, *small-boxes*,
etiquetas) segue a linguagem do AdminLTE (MIT), reconstruída em PySide6: nenhum arquivo do projeto
original é copiado e os 21 ícones são SVGs próprios. A folha de estilo continua derivada da paleta
salva pela loja; a skin padrão passa a ser a do AdminLTE (azul `#0D6EFD`, sidebar `#343A40`, fundo
`#F4F6F9`), com preset novo `OCEANO`.
**Consequência.** Ganho de legibilidade e densidade sem quebrar a personalização por loja: trocar a
paleta repinta sidebar, cartões e indicadores. Custo aceito: a janela tem altura mínima ~760 px por
causa da densidade de informações do PDV; não há versão "mobile". O CSS do AdminLTE não é carregado
em tempo de execução — se um dia for, a licença MIT exige manter o aviso de copyright.

---

## ADR-017 — Distribuição no Windows: onedir + Inno Setup, dados fora da pasta do programa

**Decisão.** O Windows é o alvo de instalação. Três caminhos convivem: (1) rodar do código com
Python 3.12, (2) `.zip` portátil do PyInstaller, (3) instalador do Inno Setup 6. O PyInstaller roda
em modo **onedir**, com `console=False` no executável principal e um segundo binário com console para
diagnóstico; sem UPX e sem assinatura digital. A base e as cópias ficam no diretório de dados do
usuário (`%LOCALAPPDATA%\BussolaPDV`), nunca em `Program Files`; a desinstalação remove o programa e
preserva os dados por padrão. Quando não há base, o próprio programa abre o assistente de primeiro uso
em vez de exigir `bussola init` no terminal.

**Consequência.** Instalar deixa de exigir Python, e atualizar o programa não toca no banco. Custo
aceito: nenhum binário Windows é produzido no ambiente de desenvolvimento (Linux) — os artefatos saem
do runner `windows-latest` ou de uma máquina Windows, então este repositório versiona a **receita**,
não o `.exe`. Sem certificado de assinatura de código, o SmartScreen alerta no primeiro uso; o guia
assume isso e ensina a conferir o hash em vez de pedir que o usuário ignore o aviso. O caminho `.msi`
(WiX) fica documentado como alternativa não automatizada. Distribuir binário assinado é decisão de
quem publica, não do código.

---

## ADR-018 — Exportação como dado: um `Relatorio`, dois escritores, zero dependência nova

**Decisão.** Tela e arquivo descrevem o mesmo objeto `Relatorio` (`dominio/relatorio.py`): blocos
tabulares com colunas tipadas, indicadores, filtros, avisos e escopo. O `.xlsx` é escrito com a
biblioteca padrão (`zipfile` + XML), e o PDF com `QPdfWriter`/`QTextDocument` do PySide6 que já é
dependência de execução. Nenhuma biblioteca nova entra no caminho de execução. Exportar exige a
permissão que já existia (`EXPORTAR_DADOS`) e grava o evento `DADOS_EXPORTADOS` na trilha
append-only; o botão aparece apenas para quem tem a permissão, mas a autorização é reavaliada no
serviço.

**Alternativas descartadas.** `openpyxl`/`pandas` (duas dependências grandes, mais tempo de
instalação no Windows e mais superfície de CVE) e `reportlab`/`weasyprint` (biblioteca nativa extra
para paginação e fontes). As versões descartadas seriam mais rápidas de implementar, mas o formato
necessário aqui é pequeno e estável: tabelas, números e datas. `openpyxl` e `pypdf` **são** usadas
como dependências de teste, justamente para abrir o arquivo gerado com um leitor de verdade.

**Consequência.** O custo é manter os dois escritores (≈400 linhas) e aceitar o que eles não fazem:
sem fórmulas, gráficos, imagens, células mescladas, PDF/A ou assinatura. Em troca, o programa
continua com duas dependências de execução, o build do Windows fica menor e o arquivo não depende de
versão de biblioteca de terceiro para abrir. Datas e moedas são gravadas como tipos nativos (serial
do Excel e número em reais), não como texto — o que era o requisito prático de quem leva o
fechamento para o contador.

---

## ADR-019 — Tela de consulta desenha o relatório (uma consulta, dois destinos)

**Contexto.** As telas de Clientes, Crediário e Estoque estavam marcadas como não implementadas,
embora a API (`ServicoCrediario.listar`, `RepositorioClientes.listar`, `produtos.saldos`) já
existisse. O caminho óbvio era escrever, em cada tela, uma consulta própria e formatar os números
no widget — e repetir a lógica, mais uma vez, nos relatórios de exportação.

**Decisão.** Cada tela nova monta o `Relatorio` no `ServicoExportacao`
(`relatorio_clientes`, `relatorio_crediario`, `relatorio_estoque`) e **desenha a primeira tabela e os
indicadores** desse objeto; o `BotaoExportar` recebe um `lambda` que chama exatamente o mesmo método.
Formatação de célula vem de `infra.exportacao.formato.celula()` nos dois destinos, então moeda, data e
inteiro aparecem iguais no widget e na planilha.

**Consequências.**

- divergência tela × arquivo deixa de ser possível por construção: não há segundo cálculo para
  esquecer de atualizar;
- o custo é a tela depender do serviço de exportação (camada de aplicação) para ler — o que já era
  verdade para Fechamento e Vendas;
- relatórios com várias tabelas ficam limitados, na tela, à primeira (`tabelas[0]`); as demais
  (resumo por situação, contagem por denominação) só saem no arquivo, e isso está dito no cartão;
- um ajuste de cálculo é feito **uma vez** e aparece nos dois lugares — foi assim que o bug do título
  `PARCIAL` (que sumia do saldo em aberto) foi corrigido nos dois destinos de uma vez.

---

## ADR-020 — Pasta de dados escolhível, ponteiro fora dela e falha sempre visível

**Contexto.** Duas queixas de quem instalou o programa: (1) clicar em **Criar instalação** não fazia
nada; (2) não havia como escolher onde os dados ficam. A causa da primeira não era o botão: o diálogo
só tratava `ErroBussola`, e qualquer outra exceção (permissão de pasta, arquivo travado por
antivírus, base corrompida de uma tentativa anterior) escapava do slot do Qt. O PySide6 imprime isso
no `stderr` — e o executável do Windows roda **sem console**. O erro existia; ninguém podia vê-lo.

**Decisão.**

1. **Toda falha de inicialização é visível.** `ui/primeiro_uso._criar` captura `Exception`, mostra tipo
   e mensagem na própria caixa, grava o traceback em `logs/erros.log`; `ui/entrada.main` instala um
   `sys.excepthook` (`diagnostico.instalar_captura_de_erros`) que faz o mesmo para qualquer exceção não
   tratada. "Nada acontece" deixa de ser um estado possível.
2. **A pasta de dados é escolhida na instalação** e pode ser trocada depois (CLI `bussola dados`,
   Administração → Manutenção).
3. **O ponteiro da escolha mora fora da pasta de dados** (`%APPDATA%\BussolaPDV\instalacao.json`;
   `~/.config/bussola-pdv` no Linux). Se estivesse dentro da pasta de dados, mover os dados perderia o
   ponteiro e a instalação voltaria ao padrão em silêncio.
4. **Precedência fixa e explicável**: `BUSSOLA_DADOS` > pasta escolhida > padrão do sistema, com
   `origem_do_diretorio()` para a tela/CLI dizerem qual das três está valendo.
5. **A pasta é testada antes de abrir o banco.** Escolher uma pasta sem escrita falha com mensagem em
   português, não com `unable to open database file`.

**Alternativas descartadas.** *Guardar a escolha em tabela do próprio banco* — impossível: é preciso
saber onde está o banco para lê-la. *Config em arquivo dentro da pasta de dados* — quebra ao mover a
pasta. *Registro do Windows* — mais uma superfície específica de plataforma e sem ganho. *Mover os
arquivos automaticamente ao trocar a pasta* — decide sobre dados do lojista sem confirmação; a escolha
é registrar + avisar, e a cópia fica em `bussola dados --mover`, com verificação de integridade e sem
apagar a origem.

**Consequência.** O programa deixa de ter um diretório único e implícito: quem dá suporte precisa
rodar `bussola dados` para saber onde a base está (e por quê). Em troca, o dado pode morar na unidade
que o lojista quiser, sobrevive à desinstalação do programa e a instalação deixa de poder falhar em
silêncio.

---

## ADR-021 — Responsividade por faixa de largura, não por tamanho fixo

**Contexto.** A interface nasceu para 1280×820 e isso apareceu no balcão: em monitor de 1024×768 a
página de Produtos pedia 949 px de largura mínima e era cortada; em 800×600 os cartões de indicador se
sobrepunham e os grupos do PDV ficavam por baixo uns dos outros; as tabelas espremiam a coluna de
descrição até o cabeçalho virar "›escriçã". Os números estavam espalhados pelo código: `setFixedWidth`
na sidebar, `setMinimumWidth` em diálogos, `QHBoxLayout` com `addWidget(x, 1)` para quatro cartões.

**Decisão.** Uma única camada, `ui/responsivo.py`, com a régua de largura e as peças que reagem a ela:

* **faixas** — `classe_de_largura()` devolve `compacta` (< 900 px), `media` (< 1180 px) ou `ampla`.
  Nenhuma tela compara pixels por conta própria; todas perguntam a faixa;
* **indicadores** — `GradeDeIndicadores` troca `QHBoxLayout` por `QGridLayout` e reflui 4 → 3 → 2 → 1
  cartão por linha; a altura mínima acompanha as linhas (era a causa da sobreposição);
* **casca** — `CascaResponsiva` (herdado por `JanelaPrincipal` e `JanelaAdmin`) recolhe a sidebar na
  faixa compacta, esconde chip do usuário, trilha e lado direito do rodapé, e reduz a margem de 18 para
  10 px. O botão do menu continua mandando: a escolha manual vale até a janela mudar de faixa;
* **cartões** — o cabeçalho é uma grade: quando o cartão tem menos de 640 px, as ferramentas
  ("Exportar", resumo da consulta) descem para a segunda linha em vez de impor largura mínima à página;
* **tabelas** — `ColunasDaTabela` mede o conteúdo: se cabe, estica a coluna elástica; se não cabe,
  mantém a largura de cada coluna (nunca abaixo de `LARGURA_MINIMA_COLUNA = 84`) e liga a rolagem
  horizontal da própria tabela. O ajuste é adiado 150 ms para não travar o arraste da janela;
* **fileiras de botões** — `FluxoDeAcoes` posiciona os botões em linhas sucessivas: sete ações
  ("Aplicar perfil", "Ativar", "Desativar", "Redefinir senha", "Transferir propriedade…") não cabiam
  lado a lado e saíam pela borda. A geometria é calculada à mão porque guardar `QLayoutItem` em Python
  num `QLayout` próprio derrubava o processo com *segmentation fault* na destruição da janela;
* **diálogos** — `ajustar_dialogo()` limita largura e altura à tela disponível.

O conteúdo ganhou rolagem vertical própria (`QScrollArea` em volta da pilha de páginas) porque em
600 px de altura os formulários do PDV não cabem: sem ela, os grupos se sobrepunham em vez de rolar. A
área administrativa passou a usar `PilhaDePaginas` pelo mesmo motivo de fundo: com `QStackedWidget`
puro, a seção mais larga (856 px) impunha largura mínima às outras oito.

**Alternativas descartadas.** *Uma folha de estilo por resolução* — duplica manutenção e não resolve
mínimos de layout, que são cálculo e não pintura. *`QScrollArea` em cada tela* — o mesmo código dez
vezes e rolagem aninhada. *Layout livre com posições absolutas* — nenhum. *Recolher a sidebar só pelo
botão* — o operador de balcão não deveria precisar descobrir que existe um botão para ver a tela
inteira. *Deixar o `Stretch` espremer colunas* — corta cabeçalho, que é informação.

**Consequência.** A interface foi medida, não só olhada: `ferramentas/verificar_responsivo.py` abre as
duas janelas em 800×600, 1024×768, 1280×800, 1366×768 e 1920×1080 e falha (código 1) se uma página
pedir mais largura do que tem, se uma coluna descer do mínimo legível, se a sidebar recolher sem
motivo ou se a faixa da casca não bater com a largura. Em troca de mais código de layout, o número
1280 deixou de ser uma premissa: em 800×600 nada fica cortado e a janela pode ser reduzida até 720×480.


## ADR-022 — Impressão: documento neutro, grade de colunas e dois motores

**Contexto.** Com PDV, caixa, crediário e exportação funcionando, o que faltava era papel. A loja
típica tem uma térmica de balcão (58 ou 80 mm) e, no escritório, uma jato/laser. A tentação é montar
string em cada tela e mandar para o driver — foi assim que nasceu o problema do protótipo: o cupom do
PDV, o do recibo e o PDF divergiam na primeira manutenção, e o texto saía desalinhado porque a fonte do
sistema não é monoespaçada.

**Decisão.**

1. **O documento é dado, não texto de tela** (`dominio/impressao.py`): blocos (`Texto`, `Par`,
   `Divisor`, `Espaco`, `Item`, `CodigoDeBarras`) e uma única quebra em linhas de largura fixa
   (`DocumentoImpresso.layout()`), que acontece **uma vez** por papel. Os renderizadores só pintam.
2. **Papel é perfil de operação**, não número mágico: 58 mm = 32 colunas, 80 mm = 48, A4 = 80. Quem
   monta o cupom não decide coluna; pergunta ao perfil.
3. **Dois motores, um padrão honesto.** `SISTEMA` (driver do Windows/CUPS) é o padrão porque funciona
   em qualquer impressora e imprime A4; `ESCPOS` (bytes crus) existe porque corte automático, gaveta e
   código de barras nativo **não têm como passar pelo driver**. O motor é parâmetro auditado.
4. **Prévia obrigatória** antes de imprimir, no tamanho do papel escolhido, desenhada pelo mesmo
   código que imprime.
5. **Código de barras CODE 39** do número do cupom: único simbólico que a térmica ESC/POS imprime
   sozinha e que se desenha à mão no PDF.
6. **Toda impressão é auditada** (`IMPRESSAO_REALIZADA` / `IMPRESSAO_FALHOU`), com impressora, motor,
   papel e motivo da falha.

**Alternativas descartadas.** *Só ESC/POS* — loja com impressora comum ficaria de fora, e o projeto
tem que servir balcão e escritório. *Só driver* — sem corte e sem gaveta, que é justamente o que a
térmica tem de útil. *`python-escpos`/`reportlab`* — duas dependências novas para o que se resolve com
`QPrinter` (já presente por causa do PDF da v0.5.0) e ~30 linhas de comandos ESC/POS. *Texto corrido
com `drawText` da linha inteira* — desalinha valor à direita com fonte proporcional; *desenhar cada
caractere numa coluna* foi a solução. *Título em corpo dobrado no papel comum* — estourou a bobina de
58 mm e sobrepôs linhas na primeira versão; a ênfase virou negrito na mesma grade, e o "duplo" fica
só na térmica, onde é comando nativo. *Salvar cupom como imagem* — ilegível para leitor de tela e não
pesquisável.

**Consequência.** O cupom do PDV, a 2ª via (F8), o comprovante de fechamento do turno e o PDF/txt
saem do mesmo documento, e o teste compara os três papéis coluna por coluna. A documentação separa o
que é verificado automaticamente do que só se confirma em impressora real: **não houve teste em
hardware** neste ambiente (sem CUPS, sem impressora), e `docs/IMPRESSAO.md` descreve o roteiro manual
de conferência. Custo: um pacote de impressão a mais para manter e a necessidade de escolher o motor
certo por loja.

---

## ADR-023 — Backup em arquivo + manifesto, e uma ferramenta que não depende do app

**Contexto.** O relato foi direto: *"gere um recurso para backups caso seja necessário reinstalar o
programa e gere uma forma de fazer backup mesmo que o programa não esteja funcionando ou corrompeu"*.
Até a v0.8.2 existia cópia manual verificada, mas ela morava dentro do aplicativo — o que é
exatamente o pior lugar quando o aplicativo é o que quebrou.

**Decisão.**

1. **A cópia é um arquivo SQLite + um JSON ao lado.** Nada de formato proprietário, nada de índice
   interno: `pdv-AAAAMMDD-HHMMSS.db` e `*.manifesto.json`. Qualquer ferramenta SQLite abre; qualquer
   editor de texto lê o manifesto.
2. **Manifesto com o que se pergunta no desespero:** quando, de que versão, de que esquema, quantos
   registros e `sha256`. Sem o manifesto, quem acha o arquivo no pen drive três meses depois não sabe
   se ele serve.
3. **Cópia automática diária** ao abrir (uma por 24 h, mantendo as 14 últimas). Manual nunca é podada
   pelo programa — quem guardou, guardou por algum motivo.
4. **A ferramenta de recuperação não importa o pacote.** `ferramentas/backup_externo.py` usa só a
   biblioteca padrão (Python 3.9+) e é o que vai na pasta `Backup\` do programa. Custo aceito:
   duplicar ~200 linhas de descoberta de pasta e verificação; benefício: continua funcionando quando
   `bussola_pdv` não importa, quando a atualização parou no meio e quando o Python do sistema mudou.
5. **Instalação e dados nunca se misturam.** Reinstalar não apaga a base porque a base não mora na
   pasta do programa (ADR anterior). O checklist está em `docs/BACKUP.md`.

**Consequências.** O app ganha 4 arquivos novos e um serviço; a pasta `copias` deixa de ser relativa
(não havia escrita em `Program Files`) e passa a `<pasta de dados>\copias`. A restauração com o
programa aberto continua sendo do `ServicoManutencao` (API do SQLite, auditada); a do backup externo é
de arquivo e **exige o programa fechado** — está escrito nos dois lugares.

**Não decidido aqui:** criptografia da cópia (P9 continua aberta) e envio automático para fora da
máquina (o projeto é offline por princípio).

---

## ADR-024 — Cor com contraste medido, não com luminosidade "a olho"

**Contexto.** O relato: *"as cores de algumas áreas do PDV estão gerando problemas de leitura"*. Duas
causas distintas, ambas de leitura:

1. **Tema do sistema vazando.** O Qt 6.5+ segue o modo escuro do Windows. Como a folha de estilo
   deixava `QScrollArea` transparente, o preto do sistema aparecia atrás dos cartões e atrás das
   faixas de título de seção — com texto escuro por cima, ou claro demais.
2. **Tinta escolhida por luminosidade média.** `lightnessF() > 0.6` no amarelo `#FFC107` dá 0,51 e
   escolhia texto branco: **1,63:1**. Legível no papel do código, invisível na tela.

**Decisão.**

- A aplicação **fixa** estilo `Fusion` e `QPalette` clara derivada da marca; a folha pinta
  `QScrollArea`, o viewport e `#pagina`. O tema do sistema deixa de influenciar.
- A tinta de texto sobre cor vem de `tinta_sobre()` (maior razão de contraste WCAG), não de
  luminosidade.
- O cinza do texto secundário é **corrigido até 4,5:1** por `garantir_contraste()`: a loja continua
  livre para escolher o cinza que quiser, mas a interface não deixa o texto cair abaixo de AA.
- O valor padrão de `texto_suave` passou de `#6C757D` (4,33:1 sobre o fundo) para `#5F686F` (5,25:1).

**Consequências.** As telas ficam iguais em qualquer tema do Windows — inclusive nos testes e nas
capturas, que agora rodam com paleta escura forçada para provar isso. Custo: quem quiser o
"cinza Bootstrap exato" não vai vê-lo na tela; ganha-se legibilidade.

---

## ADR-025 — A janela se mede pela tela do Windows, não por um número no código

**Contexto.** O relato: *"a janela não está tendo todas as alterações de tamanhos e ajustes responsivos
do Windows"*. A ADR-021 já fazia a interface reagir à largura, mas ela reagia a uma largura que o
programa **inventava**: `resize(1280, 820)` e `setMinimumSize(720, 480)` fixos, medidos numa tela
grande. Medindo as duas janelas, o piso real era outro:

| Janela | Mínimo declarado | Mínimo **real** (o que o layout cobrava) |
|---|---|---|
| Operação | 720×480 | **737×210** |
| Administração | 700×460 | **946×203** |

946 px não cabem em 1366×768 com escala de 125% (1093×614 lógicos) com folga, e muito menos a 150%
(911×512). O que somava essa largura não era conteúdo: era **texto**. Rodapé (585 px), cabeçalho do
cartão (título + ferramentas: 614 px na Auditoria), status do turno do caixa (600 px) e a fileira do
"04 · Finalizar" do PDV (731 px).

**Decisão.**

1. O tamanho inicial vem de `availableGeometry()` (`abrir_no_tamanho_da_tela()`): 92% da área útil,
   centralizado, e **nunca abaixo do mínimo** — o pedido é teto, não promessa.
2. O mínimo das duas janelas é **640×440**, que cabe em 911×512 (1366×768 a 150%) e em 1024×768.
3. Texto longo não dita largura: `RotuloElastico` corta com "…" (rodapé, barra superior, nome da loja e
   do operador) e o status do turno ganhou quebra de linha.
4. O que pode empilhar não soma: `Cartao.minimumSizeHint()` considera título **ou** ferramentas, nunca
   os dois; a fileira de finalização do PDV virou `FluxoDeAcoes`.
5. Campo largo não é campo melhor: o bloco de pagamento tem teto de 620 px (combo ≤ 300, valor ≤ 420) e
   a quantidade saiu de 80 px fixos para a faixa 56–88.
6. Diálogos altos rolam (`RolagemDeCartao`) em vez de serem cortados em tela baixa.

**Consequências.** A janela passa a abrir inteira em qualquer combinação de resolução e escala do
Windows, e `make responsivo` mede isso em oito tamanhos, incluindo 640×440 e 911×512 — e falha se a
janela abrir maior do que a área útil. Custo aceito: em tela menor que 640 px de largura a janela não
encolhe mais (abaixo disso a operação deixa de ser segura) e o conteúdo passa a rolar na vertical, o que
já era o comportamento. Nada disso substitui o teste no Windows real com escala de 125% e 150% — a
medição é offscreen, e o offscreen limita a tela a 800×800.

---

## ADR-026 — Cor calculada em todo lugar, e nunca folha de estilo por widget

**Contexto.** Dois prints do Windows: a faixa "Bússola Sistema PDV" do login em branco sobre branco
(com o botão "Entrar" idem) e o campo de quantidade da conferência de gaveta cortado, com o dígito
debaixo das setas.

A faixa tinha **duas** causas somadas: `color: #FFFFFF` fixo no QSS e — a principal — uma folha de
estilo local que a v0.9.1 pôs no `QScrollArea` do cartão do diálogo (`background: transparent`). No Qt,
uma folha definida num widget **vale para aquele widget e para todos os filhos**: o `background:
transparent` apagava o fundo da faixa e dos botões. Nada no código dizia "branco"; o fundo é que tinha
desaparecido, e a tinta branca do texto ficou sobre o branco do cartão (1,0:1).

O campo de quantidade estava numa coluna dimensionada por `ResizeToContents`, que olha o **texto das
células** e não o `cellWidget`: a coluna ficava com a largura do cabeçalho "Quantidade" (~70 px) e o
`QSpinBox` era desenhado maior do que a célula.

**Decisão.**

1. **Nada de `setStyleSheet()` em widget com filhos** para mudar fundo/aparência de conjunto — regra
   global na folha, por `objectName`. A única folha local aceita é a de um widget-folha (uma `QLabel`
   sem filhos, como a prévia de cor).
2. **Tinta é calculada, nunca literal**: `tinta_sobre()` no QSS (`#loginMarca`, botões) e
   `tinta_do_botao()` para ícones, que lê a paleta em vigor (`Highlight` = primária, `WindowText` =
   texto da loja).
3. **Coluna com `cellWidget` tem largura própria**, não `ResizeToContents`: 132 px para o campo de
   quantidade, com mínimo de 96×30 e `padding-right` para as setas do `QSpinBox`.
4. **Tabela de conferência abre mostrando as 13 denominações**; em tela baixa o teto do
   `ajustar_dialogo()` volta a mandar.

**Consequências.** Um teste percorre os filhos do diálogo de login e falha se algum tiver folha local —
o defeito não volta sem alguém perceber. Custo: mais regras na folha global (com `objectName`), e a
necessidade de lembrar do `#rolagemDialogo` ao criar outro diálogo rolável.

---

## ADR-027 — O mentor aponta pelo nome do widget, e nunca cobre a tela

**Contexto.** O pedido foi *"gerar um mentor que irá explicar como as telas e os campos dentro do PDV
funcionam"*, junto com *"deixar no menu a opção ajuda onde tenha o guia completo"* e a possibilidade de
*"ativar novamente o uso orientado"*. Três decisões de implementação aparecem na hora:

1. **Como o mentor encontra o campo do passo?** Guardar coordenadas, guardar ponteiros para os widgets,
   ou guardar o **nome do atributo** e resolver com `getattr` na tela aberta.
2. **Onde ele aparece?** Máscara escura com recorte em volta do campo (o padrão de *tour* de site) ou uma
   faixa própria, sem sobrepor nada.
3. **Onde mora a preferência** de ligado/desligado, e o que acontece quando o operador manda parar.

**Decisão.**

1. **O passo guarda o nome do atributo** (`Passo.alvo = "campo_codigo"`); o painel resolve com
   `getattr(tela, alvo)` e aplica a propriedade `destaqueMentor`, que a folha de estilo transforma em
   borda. Consequências que valem o preço: não há estado de geometria para manter em dia (a tela é
   responsiva e reorganiza a cada `resize`); renomear um campo vira erro visível — `tests/test_ajuda.py`
   percorre as telas reais e falha se o alvo não existir; e um alvo ausente **não quebra** o mentor, só
   deixa o passo como texto. Quando o campo está fora da área visível, o painel rola o `QScrollArea`
   ancestral até ele.
2. **Faixa no rodapé do conteúdo, sem sobreposição.** Máscara escura esconde exatamente aquilo que o
   operador precisa ver, atrapalha quem já sabe fazer metade do caminho e é a primeira coisa a quebrar
   em tela pequena. A faixa usa `FluxoDeAcoes` (a fileira quebra em linhas) e o destaque é borda, não
   realce de fundo — borda não desloca layout.
3. **Preferência em `parametros`** (`ajuda.guiado`, `ajuda.versao`), sem auditoria, porque é
   preferência de interface e não regra de negócio. "Parar" grava `0` e o mentor não volta nas próximas
   telas; "Reativar o uso orientado" (na Ajuda) grava `1` e reinicia no primeiro passo. A versão do guia
   é gravada ao concluir o tour, o que permite reapresentar o mentor quando o texto mudar de verdade —
   sem repetir a cada abertura. O serviço **não faz cache**: o mesmo parâmetro pode ser editado na tela
   de Parâmetros com o programa aberto.

**Consequências.** Explicação e código passam a envelhecer juntos: um teste amarra os alvos às telas e
o teste de conteúdo amarra os temas aos módulos do menu. Custo: cada tela nova que ganhar mentor precisa
de teste de alvo (já coberto pelo teste genérico), e o `getattr` exige atributo com nome estável — foi o
motivo de transformar o botão "Verificar cadeia de hashes" da Auditoria de variável local em
`self.botao_verificar`.

---

## ADR-028 — Dois logos oficiais, e a área administrativa não veste a marca da loja

**Contexto.** O responsável enviou duas imagens e definiu o uso: uma **mini** (símbolo quadrado com o
"B" dentro da rosa dos ventos) e uma **comercial** (assinatura horizontal com o nome e o slogan). O
pedido, nas palavras dele: o logo mini no menu lateral, no **ícone oficial do programa** e no
**assistente de instalação**; o comercial na instalação, no login e nas telas do programa *"na parte do
usuário, até a loja colocar logo próprio"*; e — a parte que decide o resto — *"a área administrativa
nunca troca"*. Antes disso, o canto do menu desenhava **a inicial do nome da loja** num quadrado branco:
funcionava, mas não era o logo de ninguém.

**Decisão.**

1. **Os dois arquivos são versionados no pacote**, em `src/bussola_pdv/recursos/` — não são gerados no
   build nem baixados. O `.ico`, os BMPs do assistente e a versão 256 px para documentação são
   *derivados* de `logo_mini.png` por `empacotamento/gerar_icone.py`; o comando é determinístico e pode
   ser rodado de novo a qualquer momento. Consequência: o executável precisa dos PNG no bundle
   (`datas` no `bussola.spec`) e a leitura em tempo de execução procura em `sys._MEIPASS` antes de
   procurar ao lado do código-fonte — sem isso o `.exe` abre sem logo.
2. **No quadrado branco do menu, o símbolo é tingido com a cor primária da paleta.** Duas alternativas
   foram descartadas pelo responsável — manter as cores originais e trocar o quadrado por um logo
   "solto" — porque o quadrado branco é o que garante contraste em qualquer tema. Como o arquivo é de
   tinta única sobre transparência, pintar preserva exatamente o desenho. E, para não trocar um problema
   por outro, a tinta passa por `tinta_do_simbolo`: se a primária escolhida for clara demais para
   aparecer no branco, ela é escurecida **o mínimo** necessário para 3:1 (o mesmo critério de elemento
   gráfico da ADR-024). Sem isso, uma loja com tema "quase branco" ficaria com o logo invisível.
3. **O logo da loja vence o oficial em todo lugar do programa do usuário** — login, primeiro uso, telas
   internas e menu lateral — e **não é tingido**: pode ser colorido, e a cor é de quem enviou. O oficial
   só aparece quando não há logo enviado.
4. **A área administrativa é a exceção**: ali o logo do Bússola é fixo. A barra lateral recebe
   `definir_logo("")` na construção e a cada gravação de *Marca e tema*, e o topo da coluna mostra a
   assinatura comercial oficial. O `logo_data_uri` da loja é ignorado — inclusive porque é por essa
   tela que se troca o logo, e ver o resultado *antes* de salvar é o que o Admin Master precisa.
5. **Na faixa do login, o logo comercial fica sozinho e maior (48 px).** A assinatura traz o nome e o
   slogan em corpo pequeno: a 34 px o slogan viraria borrão, e repetir o título "Bússola Sistema PDV"
   ao lado seria dizer a mesma coisa duas vezes. Nos diálogos de ação (*Confirmar ação*, *Ação
   excepcional*) o título é a informação e fica ao lado do logo, em 34 px.

**Consequências.** Identidade deixou de ser texto e passou a ser arquivo: os testes de interface
verificam pixmap, tinta e tamanho, não a inicial — e o teste de empacotamento falha se o `datas` do
`spec` perder os PNG. O logo é bitmap (não há vetor por trás): acima de ~296 px de largura o comercial
perde nitidez, por isso o assistente usa a maior cópia disponível e o ícone do programa sai do arquivo
quadrado de 450 px, reduzido com suavização. Registrado também o que **não** foi feito: nenhuma cor,
traço ou texto do logo foi redesenhado — os arquivos são os enviados.

---

## ADR-029 — Escopo fechado: bazar de ONG, controle interno e nenhuma emissão fiscal

**Contexto.** O responsável delimitou o uso do projeto: a fase de operação é o **bazar de uma ONG**,
onde **não há emissão de nota fiscal**. O objetivo do programa ali é outro — **controle interno**, sair
das anotações em caderneta e ter caixa, estoque e crediário em um lugar só. Ele também deixou claro que
há assuntos interessantes em volta (fiscal, multi-caixa, integrações), mas que eles **não são deste
projeto**: o escopo, a partir daqui, está fechado.

Até esta decisão, a documentação tratava a emissão fiscal como a **pendência P1** — algo que faltava e
que um dia seria feito. Isso tinha dois efeitos ruins: (a) sugeria que o programa estava incompleto
para o uso a que se destina, quando ele já cobre o que o bazar precisa; (b) prometia um caminho
(fornecedor fiscal + homologação) que ninguém decidiu percorrer.

**Decisão.**

1. **Emissão de documento fiscal sai da lista de pendências e entra em "fora de escopo".** O que a
   operação do bazar precisa — venda, caixa, estoque, crediário, fechamento, relatórios em Excel/PDF,
   impressão de comprovante interno, auditoria e backup — é o escopo. Nota fiscal, homologação com
   contador e integração com fornecedor fiscal **não são**.
2. **O aviso de que o papel não é documento fiscal continua** — no rodapé do cupom, no cabeçalho dos
   relatórios exportados e no manual. Deixar de tratar fiscal como pendência **não** é fingir que o
   comprovante vale como nota: é dizer, sem rodeio, que ele é controle interno.
3. **O texto muda de tom nos três lugares onde a pessoa lê primeiro**: o README (estado e limites), o
   manual do usuário (capítulo 1) e a tabela de pendências deste documento. "Não faz ainda / pendência
   P1" vira **"não faz, por decisão"**, com o motivo (uso interno) ao lado.
4. **Assuntos vizinhos ficam registrados, sem virar promessa.** Multi-caixa em rede (P2), encargos de
   crediário (P3), importação da planilha (P10) e o resto da tabela seguem como estão: cada um é uma
   decisão futura de quem mantém o projeto, e nenhum deles é pré-requisito para o bazar funcionar.

**Consequências.** O critério de "pronto" do projeto passa a ser **o bazar operando sem caderneta**, e
não a conformidade fiscal — o que muda o que se testa e o que se documenta. Quem chegar ao repositório
vindo de uma loja que precisa de nota fiscal é avisado já no primeiro parágrafo de que este não é o
programa para isso, em vez de descobrir no meio da instalação. E a lista de pendências volta a conter
só o que depende de decisão de alguém para **este** uso — o que a torna curta e acionável.

---

## ADR-030 — Escrever pela tela sem duplicar regra: permissão, autorização e auditoria

**Contexto.** Até a v0.11.0 a interface era de leitura: cadastrar produto, cadastrar cliente, lançar
entrada de estoque, ajustar saldo e receber parcela do crediário só aconteciam chamando o serviço de
aplicação — o que, na prática, exigia alguém com acesso técnico e colocava o projeto em contradição
com o próprio escopo (ADR-029: o bazar deve operar sozinho, sem caderneta e sem ajuda externa). A
tentação, ao abrir a escrita na UI, é fazer a tela calcular: somar quantidade, conferir limite,
ratear frete, decidir se pode ou não pode.

**Decisão.**

1. **A tela não calcula nem valida regra de negócio.** Todo diálogo de escrita
   (`ui/cadastros.py`) coleta texto, converte o mínimo (vírgula → centavos) e chama o serviço de
   aplicação já testado: `ServicoEstoque.criar_produto/alterar_produto/registrar_entrada/ajustar`,
   `ServicoClientes.criar_cliente/alterar_cliente`, `ServicoCrediario.receber`. Regra duplicada na UI
   é regra que diverge do domínio e do relatório.
2. **Permissão por ação, botão que não aparece sem ela.** Cada operação exige a ação correspondente —
   `CADASTRO_PRODUTO`, `CADASTRO_CLIENTE`, `ESTOQUE_ENTRADA`, `ESTOQUE_AJUSTAR`,
   `TITULO_RECEBER` — e o botão só é criado para quem a tem. A checagem real continua no serviço;
   esconder o botão é cortesia, não segurança.
3. **O ajuste de estoque continua exigindo um segundo usuário.** A tela pede login e senha de um
   autorizador com `ESTOQUE_AJUSTAR` **diferente do operador**, e a recusa vem do domínio. Quem conta
   não valida a própria contagem — inclusive no saldo inicial do bazar.
4. **Antes e depois na auditoria.** Alterar produto e alterar cliente gravam
   `PRODUTO_ALTERADO` / `CLIENTE_ALTERADO` com os valores anteriores e posteriores. Entrada de
   mercadoria mantém a chave **fornecedor + documento** única: nota repetida é recusada, não somada.
5. **Onde a tela pode errar, ela explica em vez de sumir.** Erro de validação aparece como mensagem
   dentro do diálogo; o diálogo não fecha, o campo continua preenchido e nada é gravado. Receber
   parcela sem turno de caixa aberto é recusado com o motivo (o dinheiro entraria numa gaveta que não
   existe).

**Consequências.** O manual do usuário deixa de ter a seção "o que ainda não tem botão" como lista de
quatro buracos e passa a ter dois lados: o que já se faz sozinho (e como) e o que sobrou de fora
(cancelar entrada lançada, importar planilha, juros de atraso, multi-caixa, nota fiscal). Ganha-se
uma responsabilidade nova: cada método de escrita da aplicação passa a ser exercitado **pelo caminho
da tela** em teste offscreen (`tests/test_cadastros_ui.py`), porque o serviço testado sozinho não
prova que o diálogo grava o que o usuário digitou.

---

## ADR-031 — Devolução é documento próprio: tipo, prazo e destino do valor

**Contexto.** O programa tinha um caminho só para desfazer venda: cancelar tudo
(`VENDA_CANCELAR`), com autorização e estorno integral. O balcão real faz outra coisa:
o cliente volta com **um** item, três dias depois, porque o produto veio com defeito,
ou porque desistiu — e o dinheiro pode voltar em espécie, abater a parcela do
crediário ou virar troca. Tratar isso como "cancelamento parcial" obrigaria a
reescrever a venda, o que destrói o histórico que a auditoria existe para preservar.

**Decisão.**

1. **Devolução é um documento novo** (`devolucoes` + `devolucao_itens`) que aponta
   para a venda. A venda **não** é alterada: continua `CONCLUIDA` com o que foi
   cobrado. Somar devoluções é consulta, não reescrita.
2. **Tipo obrigatório, com prazo**: arrependimento (7 dias, CDC art. 49), defeito
   (90 dias, CDC art. 26), garantia (prazo do produto, cadastrado em
   `produtos.garantia_dias`) e erro de operação (sem prazo). A garantia contratual
   **só aumenta** o prazo legal.
3. **Fora do prazo não é proibido — é autorizado**: exige segundo usuário com
   `VENDA_DEVOLVER` e fica registrado com `fora_do_prazo` na devolução e na auditoria.
4. **Destino explícito do valor**: dinheiro (caixa aberto **e** autorizador), crédito
   no crediário (abate parcelas em aberto como recebimento na forma `VALE`) ou troca
   (sem movimento financeiro). O programa não "adivinha" a forma de pagamento original
   e não divide automaticamente um cupom com três formas — quem decide é quem atende,
   e a escolha fica registrada.
5. **Estoque volta como movimento**, não como edição de saldo; e o valor devolvido usa
   o **valor unitário com desconto do item**, nunca o preço de tabela atual.
6. **Imutabilidade**: triggers recusam `UPDATE` e `DELETE` em devoluções. Corrigir é
   registrar outra devolução.
7. **Recusa honesta**: se o crédito passar do saldo em aberto do cliente, o serviço
   recusa e pede dinheiro/troca. "Crédito a favor" sem controle é dívida invisível.

**Consequências.** Passam a existir dois caminhos com nomes distintos — cancelar (a
venda inteira não valeu) e devolver (parte voltou, com motivo) — e o manual explica a
diferença. O fechamento do dia passa a mostrar estorno de devolução separado de
sangria, e o relatório de vendas continua falando de faturamento bruto, com o total
devolvido no detalhe da venda. Custo aceito: uma devolução por item dá mais cliques
que um "desfazer"; em troca, cada centavo devolvido tem motivo, prazo e responsável.

---

## ADR-032 — O que entra agora e o que fica como ponto de construção

**Contexto.** O responsável pediu, na mesma rodada: documentar a homologação fiscal,
abrir o caminho para vários caixas em rede, criar a calculadora de encargos, preparar
compatibilidade com AWS/Azure e expor uma API — com prioridade para cancelamento,
estorno e devolução tipada. Isso reabre parte do escopo congelado no ADR-029. Fazer
tudo de uma vez significaria entregar cinco frentes pela metade; fazer só a
prioridade significaria ignorar o pedido de "deixar os caminhos prontos".

**Decisão.** Separa-se **o que funciona** de **o que está preparado**:

| Frente | Nesta versão (v0.13.0) | Caminho |
|---|---|---|
| Cancelamento, estorno e devolução tipada | **pronto e testado**, pela tela e pela API | `docs/DEVOLUCOES.md` |
| API HTTP | **pronta e testada**, local, com token e credenciais | `docs/API.md` |
| Encargos de atraso | **calculadora pronta e testada**, não cobrada | `docs/ENCARGOS.md` |
| Fiscal | **contrato + recusa explícita**, emissão desligada | `docs/FISCAL.md` |
| Nuvem AWS/Azure | **contrato + configuração**, sem SDK instalado | `docs/NUVEM.md` |
| Vários caixas em rede | **arquitetura decidida** (servidor central + terminais), API pronta | `docs/REDE.md` |

1. **Nada é anunciado como pronto sem teste.** Fiscal e nuvem recusam com mensagem e
   ponteiro de documentação; rede tem o documento e a API, não o modo cliente.
2. **A prioridade do pedido vira prioridade do código**: devolução/cancelamento
   entraram primeiro e completos.
3. **Dependência nova só com decisão**: nenhum SDK de nuvem, nenhum framework web —
   a API usa a biblioteca padrão (`http.server`), para não aumentar a superfície de
   instalação no Windows.
4. **O escopo fecha de novo**: o que está na coluna "caminho" só entra com decisão
   específica (contador, conta de nuvem, ou server). Não vira promessa de release.

**Consequências.** O ADR-029 deixa de valer como "escopo congelado" e passa a valer
como "uso é interno, sem emissão fiscal **hoje**": a documentação mantém o aviso de
que o cupom não é documento fiscal, e o manual ganha a seção "o que está em
construção" em vez de "o que não existe". Ganho: quem mantém o projeto sabe exatamente
onde cada frente começa; risco aceito: três frentes com contrato e sem implementação —
mitigado pelo fato de cada uma **falhar alto**, nunca em silêncio.

---

## ADR-033 — Encargo de atraso é receita separada, e a cobrança nasce desligada

**Contexto.** A calculadora de encargos existia desde a v0.13.0 e não cobrava nada. O
responsável decidiu cobrar, e a pergunta que faltava era **onde o dinheiro do encargo
aparece**: dentro do título (aumentando a dívida) ou como linha própria no recebimento.

**Decisão.** O encargo é **receita identificada**, nunca acréscimo ao título:

1. `titulos` fica intacto — o cliente quita o principal que deve; multa e juros não
   viram dívida retroativa em documento que ele já assinou;
2. multa, juros e dias de atraso são gravados em `recebimentos` (colunas próprias);
3. o dinheiro do encargo entra na gaveta como `RECEBIMENTO_ENCARGOS`, tipo próprio de
   movimento de caixa — o fechamento mostra "recebimentos" e "encargos" em linhas
   diferentes (`encargos_centavos` no resumo do turno);
4. a cobrança nasce **desligada** (`encargos.cobrar = 0`): ligar é decisão da loja,
   registrada na auditoria de parâmetros;
5. **perdoar** encargo exige autorizador com `TITULO_ENCARGO_DISPENSAR` (gerente ou
   admin) **e motivo escrito**; o recebimento guarda `encargos_dispensados = 1` e a
   auditoria guarda quanto foi perdoado, quem autorizou e por quê.

**Consequências.** O contador consegue somar receita de mercadoria e receita de encargo
separadamente, o que é o que se pede numa conferência. Risco aceito: duas linhas no
fechamento em vez de uma — resolvido com rótulo explícito. Efeito colateral bom: como
o título não muda, nenhum histórico é reescrito e nenhum relatório antigo passa a
mostrar número diferente.

---

## ADR-034 — Nuvem com `hmac` e `hashlib`, não com SDK

**Contexto.** O contrato de armazenamento existia desde a v0.13.0 e falhava ao ser
usado, porque não havia cliente. As saídas eram instalar `boto3`/`azure-storage-blob`
(mais peso na instalação do Windows, versão que quebra, download no cliente) ou
escrever as assinaturas.

**Decisão.** Escrever as assinaturas em biblioteca padrão:

- **AWS Signature V4** (`infra/nuvem/assinatura.py`) — conferida byte a byte contra o
  exemplo publicado da AWS (o `Authorization` com `Signature=5d672d79…`);
- **Azure Shared Key** — o `StringToSign` é comparado com o exemplo publicado da
  Microsoft, caractere por caractere, porque é ali que erro de formato se esconde;
- credencial **só** em variável de ambiente; sem as variáveis o cliente **não nasce** e
  a mensagem diz qual falta;
- `bussola backup --nuvem aws|azure` cria e **verifica** a cópia local primeiro; falha
  de nuvem nunca invalida a cópia local (código de saída 2, mensagem explicando);
- teste de ida e volta contra um servidor HTTP local que exige assinatura e guarda os
  bytes — prova o caminho inteiro sem conta de nuvem e sem internet.

**Consequências.** Zero dependência nova e um teste que roda em qualquer máquina. Risco
aceito: quando a AWS mudar a assinatura (SigV4 é estável há mais de uma década),
alguém vai precisar mexer aqui — mitigado pelo teste de vetor oficial, que quebra na
hora se a canonicalização mudar. Multipart upload e retry automático ficaram de fora
(backup de bazar é pequeno; rede caiu, o comando falha dizendo o motivo).

---

## ADR-035 — Servidor de rede com TLS gerado pelo programa e terminal identificado

**Contexto.** O multi-caixa estava decidido (servidor central + terminais) e a API
existia, mas: (a) ligar em `0.0.0.0` mandaria token e senha do operador em claro; (b)
pedir certificado a uma autoridade ou instalar OpenSSL no Windows é o tipo de passo
que ninguém faz; (c) com uma base só, "quem fez isso" deixa de ser óbvio.

**Decisão.**

1. **TLS obrigatório fora do loopback**: `bussola api --host 0.0.0.0` **sem** `--tls`
   falha na subida com mensagem; não existe "abrir sem criptografia por descuido".
2. **Certificado autoassinado gerado pelo programa** (`infra/rede/certificado.py`,
   RSA 2048 + X.509 v3 com SAN para `localhost`, o nome da máquina e os IPs), em
   Python puro — sem `openssl`, sem `cryptography`. Gerado uma vez em `<dados>/tls` e
   reaproveitado; a impressão digital SHA-256 aparece na subida para o operador
   conferir no terminal. **Não** serve para internet.
3. **Identidade de terminal por requisição**: cabeçalho `X-Bussola-Terminal` (padrão
   `--terminal`), gravado em `vendas.terminal_id` e `turnos.terminal_id` (migração
   0006) e no log de acesso.
4. **Log de acesso JSONL** (quando, terminal, IP, rota, status, latência) ligado por
   padrão no modo servidor — é o que permite reconstruir disputa entre caixas.
5. **Rotas de escrita completas**: venda, turno (abrir/fechar), recebimento (com
   encargo) e entrada de estoque, sempre chamando os mesmos serviços da tela.
6. **Concorrência testada**, não supõe: dois terminais vendendo o último item ao mesmo
   tempo — uma venda passa, a outra é recusada, estoque termina em zero.

**Consequências.** O servidor pode ser ligado hoje e usado por qualquer cliente HTTP
(planilha, totem, script). O que **não** existe é a tela do balcão falando com ele: o
programa continua abrindo a base direto. Isso fica explícito em `docs/REDE.md`, junto
com a ordem do que falta — prometer "multi-caixa pronto" sem tela cliente seria
justamente o tipo de anúncio que o projeto evita.

---

## Pendências que exigem decisão do responsável

| # | Assunto | Situação atual no código | Precisa de |
|---|---|---|---|
| ~~P1~~ | ~~Emissão fiscal~~ | **Fora de escopo por decisão (ADR-029)** — uso interno de bazar de ONG; a UI e o cupom seguem dizendo "não é documento fiscal" | nada nesta fase; se um dia virar produto fiscal, é projeto separado |
| ~~P2~~ | ~~Multi-caixa em rede~~ | **Entregue na v0.15.0 (ADR-036)**: servidor (ADR-035) + janela completa em modo cliente, configuração no primeiro uso com digital fixada e fila offline | nada nesta fase; falta apenas operar em loja real |
| ~~P3~~ | ~~Encargos de crediário~~ | **Padrão oficial v1.0.0 (ADR-033)**: cobrança implementada e **desligada de fábrica**; cada loja liga e ajusta percentuais em Parâmetros se desejar (`docs/ENCARGOS.md`) | nada para a linha `1.0.0` |
| ~~P4~~ | ~~Limites de desconto~~ | **Padrão oficial v1.0.0**: **5%** operador / **15%** gerente (ajustáveis em Parâmetros; acima disso exige autorizador) | nada para a linha `1.0.0` |
| ~~P5~~ | ~~Estoque negativo~~ | **Padrão oficial v1.0.0**: permitido **somente** com autorização de gerente e registro em auditoria | nada para a linha `1.0.0` |
| ~~P6~~ | ~~Retenção/LGPD~~ | **Padrão oficial v1.0.0**: dados mínimos e documento mascarado na UI; a loja/ONG operadora é a controladora responsável pelo prazo de guarda e base legal (`SECURITY.md`) | responsabilidade de cada instalação |
| ~~P7~~ | ~~Licença/titularidade~~ | **Concluído na v0.16.0 / v1.0.0**: `Copyright (C) 2026 David Lima de Almeida`, `GPL-2.0-or-later` e tabela de licenças de terceiros em `NOTICE.md`; contato `contato@davidalmeida.xyz` em `SECURITY.md` | nada |
| ~~P8~~ | ~~Distribuição~~ | **Pacotes nativos em produção (v0.15.1 → v1.0.0)**: `.exe` (Inno), `.msi` (WiX v5), `.zip` Windows, `.tar.gz` Linux, `.dmg`/`.zip` macOS com `SHA256SUMS.txt` unificado (`release.yml`) | opcional futuro (`1.x`): assinatura digital (Authenticode / Apple Developer) |
| P9 | Backup criptografado | Backup com manifesto e `sha256`; **sem criptografia automática** (limitação documentada em `SECURITY.md`) | melhoria opcional futura (`1.x`) |
| ~~P11~~ | ~~Recuperação do Admin Master~~ | **Entregue na v0.16.0 / v1.0.0**: `bussola recuperar-master` (CLI exclusivamente local, fora da API HTTP, exige motivo, valida senha Argon2id, faz cópia preventiva, desbloqueia/reativa e audita `MASTER_RECUPERADO`) | definir na loja quem tem acesso físico à máquina |
| ~~P10~~ | ~~Importação da planilha~~ | **Entregue na v0.16.0 / v1.0.0**: `Produtos → Importar planilha` e `bussola importar-produtos` (`.csv`/`.xlsx` stdlib-only, modelo CSV, prévia linha a linha, zero `float`, transação atômica, atualização seletiva e saldo inicial apenas em novos) | nada |
| P13 | Homologação fiscal | **Fora de escopo (ADR-029)**; contrato do emissor pronto e desligado | projeto separado se um dia virar produto fiscal (`docs/FISCAL.md`) |
| P14 | Nuvem AWS/Azure | **Clientes S3 e Azure funcionando (ADR-034)**, sem SDK; uso opcional conforme conta da loja | opcional por instalação (`docs/NUVEM.md`) |
| ~~P15~~ | ~~Crédito a favor do cliente~~ | **Padrão oficial v1.0.0**: devolução abate apenas parcela em aberto, sem geração automática de vale-crédito (`docs/DEVOLUCOES.md`) | eventual expansão em `1.x` |
| ~~P16~~ | ~~TLS do servidor em rede~~ | **Resolvido pela fixação da digital (ADR-036, item 5)**: o terminal guarda o SHA-256 no primeiro uso e recusa outro certificado | nada; instalar o `.crt` como confiável no Windows deixou de ser necessário |
| ~~P12~~ | ~~Escala do Windows medida de verdade~~ | **Validado para v1.0.0 (2026-12-08)**: conferência em campo confirmada pelo responsável (100/125/150%), somada ao teste automatizado `make responsivo` | nada para a linha `1.0.0` |
| ~~P17~~ | ~~Escopo de instalação do `.msi`~~ | **Resolvido na v1.0.1 (2026-12-08)**: o `.msi` (WiX v5) passou de `Scope="perUser"` para `Scope="perMachine"` (Program Files x64, UAC, `HKLM`, atalhos para todos os usuários) — elimina os diálogos “Erro: 5” (`SetFileSecurity` — `ACCESS_DENIED` nos arquivos de rollback `.rbf` em unidades não-sistema, ex.: `D:\Config.Msi`) durante a desinstalação; o modo por usuário sem UAC segue no `.exe` (Inno Setup) | desinstalar o `.msi` da v1.0.0 antes (Windows Installer não migra entre escopos) — ver `docs/INSTALACAO_WINDOWS.md` e `docs/releases/v1.0.1.md` |

---

## ADR-036 — A janela inteira é cliente: um executor, não sessenta endpoints

**Contexto.** O ADR-035 entregou o servidor e deixou explícito o que faltava: a tela
do balcão continuava abrindo a base direto. A pergunta não era *se* fazer o caixa
remoto, e sim **quanto** dele fazer: uma tela enxuta de PDV (vender e fechar) ou a
mesma janela completa, com cadastros, crediário, devolução, estoque, relatórios e
administração. O responsável escolheu **a janela completa**, com configuração por
tela no primeiro uso, fixação da digital do certificado e fila offline para a venda
quando a rede cai.

**Decisão.**

1. **Um executor único no lugar de um endpoint por tela.** O terminal manda
   `POST /v1/executar {servico, metodo, argumentos}`; o servidor instancia o **mesmo
   serviço de aplicação** que a tela usaria localmente e devolve o resultado no
   formato de `infra/api/contrato.py`. A lista de serviços é **fechada** (`SERVICOS`)
   e só métodos públicos, sem `_`. Não é SQL por HTTP: é chamada de caso de uso.
2. **A assinatura do método é o contrato.** O proxy no terminal (`ServicoRemoto`) lê
   a assinatura e as anotações de tipo da própria classe de serviço, liga posicionais
   a nomes e pede o resultado já convertido (`Dinheiro.centavos`,
   `Quantidade.milesimos`, `Percentual.bp` são inteiros na fronteira; `Enum` viaja
   pelo nome). Um endpoint por chamada exigiria dois vocabulários — e a divergência
   apareceria como bug no balcão.
3. **Identidade é do servidor.** Argumentos de ator (`operador`, `usuario`,
   `autorizador`) são descartados e substituídos pelo usuário da sessão; pedir para
   vender em nome de outro é recusado, não obedecido. Autorização de exceção exige a
   senha do gerente **conferida no servidor**, trocada por credencial de 5 minutos.
4. **Leitura de tela tem lista própria e curta.** O que a interface lia direto no
   repositório virou `Consultas` (caixas, turno, movimentos, parâmetros, produtos,
   saldos, clientes, vendas, entradas, auditoria, usuários) — cada uma nomeada, com
   tipo de retorno, sem consulta arbitrária.
5. **Configuração no primeiro uso, fixada por impressão digital (TOFU).** Tela pede
   endereço, token e nome do caixa, mostra o SHA-256 do certificado do servidor e
   exige confirmação; o certificado é gravado em `servidor-do-caixa.crt` na pasta de
   dados e **passa a ser a única raiz aceita**. Servidor com digital diferente é
   recusado — inclusive se alguém apagar o `.crt` para "resolver" o problema.
6. **Rede caiu: a venda não se perde.** `ServicoPDVRemoto.finalizar_venda` guarda a
   solicitação em `vendas-pendentes.db` (SQLite na pasta do caixa) e devolve
   `VENDA_NA_FILA`; a tela limpa o carrinho (senão o operador venderia de novo) e
   avisa. O reenvio usa a **mesma `chave_idempotencia`**, então venda repetida não
   duplica: o servidor devolve `ja_existia`. Recusa de negócio no reenvio (estoque,
   limite, turno fechado) **não apaga** a venda: fica como pendência com o motivo, e
   só quem fez a venda pode reenviar.
7. **Físico fica no caixa.** Impressão sai na impressora local (documento montado no
   servidor), relatório é baixado para a pasta do operador, e a manutenção
   (cópia/restauração/pasta de dados) é do servidor — a tela do terminal diz isso em
   vez de fingir que faz.

**Consequências.** A janela não tem dois códigos: as telas continuam escritas como
sempre e recebem `servicos_de(contexto)`, que devolve serviços locais ou proxies.
Modo é decidido pelo **computador** (existência de `terminal.json`), não por opção de
tela — quem instala não escolhe errado no meio do expediente. O custo aceito: a fila
offline guarda a venda com o preço do momento, então um preço alterado no servidor
entre a queda e o reenvio não muda a venda guardada (é o preço que o cliente pagou),
e o cupom sai depois, na hora do envio — o comprovante do caixa é a via provisória.

**O que este ADR não decide.** Emissão fiscal continua fora (ADR-029), e o
certificado autoassinado não serve para internet: é rede local da loja (ADR-035).
