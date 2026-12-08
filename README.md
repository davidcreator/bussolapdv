<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo-bussola-pdv-claro.png">
    <source media="(prefers-color-scheme: light)" srcset="src/bussola_pdv/recursos/logo-bussola-pdv-completo.png">
    <img src="src/bussola_pdv/recursos/logo-bussola-pdv-completo.png" alt="Bússola Sistema PDV Open Source — Sua loja sempre no rumo certo" width="440">
  </picture>
</p>

<h1 align="center">Bússola Sistema PDV Open Source</h1>

<p align="center">
  PDV desktop <strong>offline</strong>, em Python + PySide6 + SQLite, para varejo brasileiro e controle interno de bazares/ONGs.
</p>

<p align="center">
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/vers%C3%A3o-0.16.0%20beta-334476" alt="Versão 0.16.0 Beta"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-GPL--2.0--or--later-blue" alt="Licença GPL-2.0-or-later"></a>
  <img src="https://img.shields.io/badge/python-3.12%2B-3776AB" alt="Python 3.12+">
  <a href="https://github.com/davidcreator/bussolapdv/actions/workflows/ci.yml"><img src="https://github.com/davidcreator/bussolapdv/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/davidcreator/bussolapdv/actions/workflows/windows.yml"><img src="https://github.com/davidcreator/bussolapdv/actions/workflows/windows.yml/badge.svg" alt="Windows"></a>
  <a href="#doacoes"><img src="https://img.shields.io/badge/Apoie%20via%20PIX-Doa%C3%A7%C3%B5es-32BCAD?style=flat&logo=pix&logoColor=white" alt="Apoie via PIX — Doações"></a>
</p>

<p align="center">
  <a href="https://github.com/davidcreator/bussolapdv/releases">Releases (Downloads)</a> ·
  <a href="docs/INSTALACAO_WINDOWS.md">Instalação Windows</a> ·
  <a href="docs/PACOTES.md">Linux e macOS</a> ·
  <a href="manual/index.html">Manual do usuário</a> ·
  <a href="#o-que-já-funciona">Recursos</a> ·
  <a href="CONTRIBUINDO.md">Contribuir</a> ·
  <strong><a href="#doacoes">Doações (PIX)</a></strong> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

---

> **Estado: Beta (v0.16.0).** Indicado para controle interno offline (1 caixa, sem emissão fiscal — ADR-029). O núcleo de domínio, a persistência, os casos de uso de
> venda/caixa/crediário/estoque/fechamento, a trilha de auditoria, a interface inicial e a área
> administrativa com hierarquia de perfis e tema da loja existem e têm testes automatizados.
> Há caminho completo de instalação no Windows — rodando do código **ou** por instalador `.exe`
> (Inno Setup 6), `.msi` (WiX v5) e `.zip` portátil, ver
> [docs/INSTALACAO_WINDOWS.md](docs/INSTALACAO_WINDOWS.md) — e pacote para **Linux e
> macOS**, com um comando só: [docs/PACOTES.md](docs/PACOTES.md). Todo relatório sai em **Excel e PDF**
> ([docs/EXPORTACAO.md](docs/EXPORTACAO.md)), inclusive das telas de clientes, crediário, estoque e
> do turno de caixa. Também imprime em **impressora comum (A4)** e em **térmica de bobina 58/80 mm**,
> com prévia, corte, gaveta e código de barras ([docs/IMPRESSAO.md](docs/IMPRESSAO.md)).
> Tem **backup automático diário com manifesto verificado**, restauração na interface e uma
> ferramenta de backup que **não depende do programa** ([docs/BACKUP.md](docs/BACKUP.md)).
> **Onde ele é usado:** no bazar de uma ONG, para **controle interno** de caixa, estoque e crediário
> no lugar das cadernetas de papel — sem emissão de documento fiscal, por **decisão de escopo**
> ([ADR-029](docs/DECISOES.md)), não por pendência. O cupom e os relatórios dizem, no rodapé, que
> não são documento fiscal. Não há homologação externa (fiscal ou de contador) e não substitui
> sistema fiscal certificado: o contrato do emissor existe e está **desligado**, com o roteiro de
> homologação em [docs/FISCAL.md](docs/FISCAL.md). Vários caixas em rede têm **servidor pronto**:
> API de escrita completa, HTTPS com **certificado gerado pelo programa**, terminal identificado por
> cabeçalho, log de acesso e concorrência testada, e desde a v0.15.0 **a janela inteira funciona como
> cliente**: cada caixa se liga ao servidor pelo primeiro uso (digital do certificado conferida e
> fixada) e, se a rede cair no meio da venda, a venda fica guardada no caixa para reenvio
> ([docs/REDE.md](docs/REDE.md), [docs/API.md](docs/API.md), ADR-036). O backup agora sobe para **AWS S3 ou
> Azure Blob** sem SDK, só com biblioteca padrão ([docs/NUVEM.md](docs/NUVEM.md)), e o crediário
> **cobra multa e juros de atraso como receita separada** — desligado de fábrica, ligado em Parâmetros
> ([docs/ENCARGOS.md](docs/ENCARGOS.md)).
> Leia [docs/PLANO_IMPLEMENTACAO.md](docs/PLANO_IMPLEMENTACAO.md) e [docs/DECISOES.md](docs/DECISOES.md)
> antes de qualquer uso com dados reais.

<a id="doacoes"></a>
## Apoie o projeto — Doações e contribuições

> [!TIP]
> **O Bússola PDV é 100% gratuito e software livre (`GPL-2.0-or-later`).** Se o programa ajuda o seu
> bazar, ONG ou comércio, você pode contribuir **com código, testes e relatos de defeito** ou apoiar
> o desenvolvimento com uma **doação espontânea via PIX** de qualquer valor.

<table>
  <tr>
    <td align="center" width="230">
      <img src="docs/doacoes/qr-pix.svg" alt="QR Code do PIX para apoiar o Bússola PDV" width="190"><br>
      <sub>Escaneie no app do seu banco</sub>
    </td>
    <td>
      <strong>Doação via PIX (sem valor mínimo)</strong><br><br>
      <table>
        <tr><td><strong>Chave PIX</strong></td><td><code>contato@davidalmeida.xyz</code></td></tr>
        <tr><td><strong>Tipo de chave</strong></td><td><code>Email</code></td></tr>
        <tr><td><strong>Titular</strong></td><td><code>David Lima de Almeida</code></td></tr>
        <tr><td><strong>Cidade</strong></td><td><code>São Paulo - SP</code></td></tr>
      </table>
      <br>
      <sub>
        <strong>Transparência:</strong> a doação é espontânea e <strong>sem contrapartida</strong> —
        <strong>não</strong> compra funcionalidade sob medida, prioridade na fila, versão "pro" nem
        suporte com prazo. Também é possível apoiar contribuindo com código, revisão, documentação ou
        relatos de uso real.
      </sub><br><br>
      <a href="CONTRIBUINDO.md"><strong>Ler guia completo de contribuição e doações (CONTRIBUINDO.md) →</strong></a>
    </td>
  </tr>
</table>

A implementação em Python e o material de especificação/protótipo que a originou vivem **no mesmo
diretório**, separados por papel: código em `src/` e `tests/`; documentação vigente em `docs/`;
material histórico e planilhas em `prototipo/` (que **não** é executado nem é fonte de verdade).
O diagnóstico do que existia antes está em [docs/ANALISE_REPOSITORIO.md](docs/ANALISE_REPOSITORIO.md)
e o inventário do material antigo em [prototipo/README.md](prototipo/README.md).

![Tela do PDV](docs/capturas/02_pdv_com_itens.png)

![Área administrativa](docs/capturas/11_admin_permissoes.png)

## O que já funciona

- **Venda atômica e idempotente**: venda, itens, pagamentos, saída de estoque, títulos e auditoria
  entram na mesma transação. Falha em qualquer etapa → rollback total (testado com falha injetada).
- **Pagamento dividido em até 3 formas**, com troco limitado a dinheiro; PIX/cartão nascem
  `PENDENTE` e exigem confirmação registrada.
- **Caixa por turno**: um único turno aberto por caixa (garantido por índice no banco), sangria com
  autorização, suprimento, contagem por denominação e fechamento com justificativa de diferença.
- **Crediário**: parcelas com trava de fim de mês, recebimento parcial/total, aging 1–30/31–60/61–90/
  >90, limite e bloqueio por atraso — sem encargos inventados.
- **Estoque** por movimentos assinados, status ruptura/baixo/reposição/OK, rateio de frete com soma
  exata em centavos.
- **Auditoria append-only** com triggers que abortam `UPDATE`/`DELETE` e cadeia SHA-256 verificável.
- **Segurança**: Argon2id, bloqueio por tentativas, autorização por ação exige autenticação de outro
  usuário com permissão.
- **Janela que se mede pela tela do Windows**: o tamanho inicial vem da área útil do monitor (nunca
  maior do que ela) e o piso é 640×440 — cabe em 1366×768 com escala de 150%. Campos têm teto e piso,
  textos longos cortam com "…" em vez de alargar a janela, e `make responsivo` mede oito resoluções.
- **Hierarquia de cinco perfis** (`ADMIN_MASTER > ADMIN > GERENTE > CONTABILIDADE > ATENDENTE`) com
  matriz de permissões editável **apenas pelo Admin Master**, aplicada na hora e auditada.
- **Marca e tema da loja** editáveis no painel (nome, razão social, CNPJ, endereço, rodapé do cupom,
  logo) e paleta de cores com presets claro/escuro — o tema vale para a interface inteira.
- **Área administrativa** com diagnóstico real de dependências, cadastros, parâmetros, cópias de
  segurança verificadas e restauração.
- **Consultas de operação**: telas de **Clientes** (limite, em aberto, disponível, vencido),
  **Crediário** (parcelas, atraso em dias, saldo por título), **Estoque** (saldo, mínimo, ponto de
  pedido, situação, valor a custo) e **Entradas** (notas de fornecedor, itens e frete), cada uma com
  busca, exportação em Excel/PDF e impressão.
- **Devolução e estorno com tipo e prazo** (Vendas → *Devolver / estornar itens*): devolve item a
  item, com motivo (arrependimento, defeito, garantia, erro de operação), prazo conferido contra a
  data da venda (com a garantia do produto), e destino do valor — dinheiro na gaveta, crédito que
  abate parcela do crediário ou troca. Fora do prazo exige autorização de outro usuário
  ([docs/DEVOLUCOES.md](docs/DEVOLUCOES.md)).
- **API HTTP local** para integrações (`bussola api`): leitura de produtos, estoque, vendas,
  crediário, devoluções e relatórios; escrita de devolução e cancelamento, com token e login/senha
  do operador ([docs/API.md](docs/API.md)).
- **Cadastro pela tela**, sem depender de acesso técnico: **novo/alterar produto** (preço, custo,
  mínimo, ponto de pedido, categoria, unidade), **novo/alterar cliente** (documento conferido, limite
  de crediário), **entrada de mercadoria** (itens com frete rateado no custo), **ajuste de estoque**
  (contagem, avaria, saldo inicial — com motivo e senha de outro usuário) e **baixa de parcela do
  crediário** (total ou parcial, exigindo turno de caixa aberto). Toda escrita passa pelo serviço de
  aplicação, exige a permissão da ação e deixa antes/depois na auditoria.
- **Leitura garantida por contraste**: a paleta do Qt é fixada pela marca (tema escuro do Windows não
  deixa faixa preta atrás dos cartões), a tinta de cada etiqueta colorida vem da razão de contraste
  WCAG e o texto secundário é corrigido até 4,5:1 — mesmo quando a loja escolhe um cinza fraco.
- **Interface no vocabulário do AdminLTE**: barra lateral recolhível com ícones desenhados no
  projeto, barra superior, trilha de navegação, cartões, indicadores (*small-box*), etiquetas de
  status e rodapé — tudo pintado pela paleta da loja.
- **Backup que sobrevive à reinstalação**: cópia pela API do SQLite com **manifesto** (data, versões,
  contagem de registros e `sha256`), **automática uma vez por dia** ao abrir o programa (mantém as 14
  últimas), restauração na interface guardando a base anterior — e `ferramentas/backup_externo.py`,
  que faz tudo isso **sem depender do programa** (só biblioteca padrão), inclusive recuperar base
  danificada. Ver [docs/BACKUP.md](docs/BACKUP.md).
- **Pasta de dados escolhível**: na primeira execução (com validação de escrita), depois em
  *Administração → Manutenção* ou por `bussola dados --definir "D:\PDV" --mover`; a escolha fica em
  `%APPDATA%\BussolaPDV\instalacao.json` e a origem é sempre reportada.
- **Falha nunca é silenciosa**: erro na inicialização aparece em tela e vai para `logs/erros.log` —
  o executável não tem console para mostrar traceback.
- **Impressão para os dois mundos**: cupom de venda, 2ª via (F8) e conferência do turno saem em
  bobina de 58/80 mm ou em folha A4, pelo driver do sistema (funciona em qualquer impressora) ou por
  ESC/POS direto (corte, gaveta e código de barras nativo). Há pré-visualização no tamanho do papel
  antes de gastar papel, e "Salvar PDF/TXT" quando não há impressora à mão. Toda impressão é auditada.
- **Demonstração offline** com 16 produtos, 5 clientes, 16 vendas em 3 dias, uma venda cancelada e um
  crediário de 3 parcelas — tudo fictício.

## Hierarquia de perfis

O nível é um número; quem está acima gerencia quem está abaixo, e ninguém edita o próprio acesso.

| Perfil | Nível | Em uma frase |
|---|---|---|
| **Admin Master** | 100 | proprietário da instalação: define o que cada perfil acessa, faz backup e restauração |
| **Admin** | 70 | opera o sistema inteiro (cadastros, parâmetros, usuários abaixo dele), sem mexer na matriz |
| **Gerente** | 40 | autoriza desconto acima do limite, sangria, estoque negativo, cancelamento e fechamento |
| **Contabilidade** | 30 | só leitura: relatórios, fechamentos, títulos, auditoria — não vende, não cancela |
| **Atendente** | 20 | frente de caixa: vende, consulta preço e abre/fecha o próprio turno |

A matriz de permissões tem uma linha por ação (venda, caixa, cadastro, relatório, administração) e uma
coluna por perfil. **A coluna do Admin Master é intocável** — ele tem acesso integral por garantia de
código, não por configuração. Só o master abre a matriz; toda concessão/revogação gera evento de
auditoria com antes/depois, e a instalação recusa ficar sem nenhum master ativo.

## Área administrativa

Aberto pelo menu **Administração** (ou `bussola ui --admin`) e só aparece para quem tem a permissão
de acesso; as seções aparecem conforme o perfil, então um Admin vê cinco e o master vê seis.

| Seção | O que faz |
|---|---|
| Visão geral | diagnóstico executado na hora: Python, PySide6, Argon2id, SQLite, versão do esquema, integridade, WAL, `synchronous`, espaço livre, tamanho real da base, contagens |
| Marca e tema | identidade da loja, logo PNG opcional, paleta com prévia de contraste (WCAG AA) e presets |
| Usuários | criar, ativar/desativar, trocar perfil (respeitando o nível) e redefinir senha |
| Perfis e permissões | matriz do que cada perfil pode fazer — exclusiva do Admin Master |
| Parâmetros | descontos, crediário, caixa e segurança, com faixa válida por parâmetro |
| Manutenção | cópia de segurança verificada, verificação de integridade/cadeia de auditoria, otimização e restauração (master) |

Nada ali é maquete: cada linha do diagnóstico vem de uma consulta ao ambiente ou ao banco, e o rodapé
informa quantas seções o perfil tem liberadas.

![Diagnóstico de dependências](docs/capturas/08_admin_dependencias.png)
![Marca e tema](docs/capturas/09_admin_marca.png)

## Interface

A casca é inspirada no [AdminLTE](https://github.com/ColorlibHQ/AdminLTE) (MIT) — barra lateral
escura com a marca no topo, painel do usuário, menu com ícones, barra superior com botão de recolher,
cabeçalho de página com trilha, cartões e *small-boxes* de indicador. Nada do projeto original é
copiado: o CSS do AdminLTE não entra aqui, e os ícones são 26 SVGs desenhados neste repositório.
Como a folha de estilo é gerada a partir da paleta da loja, trocar o tema no painel administrativo
repinta a interface inteira — sidebar, cartões, tabelas e indicadores.

| Tela | Indicadores exibidos |
|---|---|
| PDV | itens no cupom, desconto aplicado, situação do pagamento (falta / troco / completo) |
| Caixa | fundo de troco, esperado na gaveta, movimentos do turno |
| Produtos | ativos, sem estoque, abaixo do mínimo |
| Vendas | cupons do período, faturamento, ticket médio |
| Fechamento / Auditoria | relatório e trilha dentro de cartões, com ferramentas no cabeçalho |
| Clientes | clientes ativos, limite concedido, em aberto e vencido |
| Crediário | títulos em aberto, saldo a receber, atraso e saldo vencido |
| Estoque | em ruptura, abaixo do mínimo, valor a custo |
| Entradas | notas lançadas, itens recebidos, frete lançado |

**Parâmetros** é a única página ainda marcada como não implementada — nada ali é simulado; os
parâmetros de operação ficam na área administrativa.

Detalhes de tokens, componentes e regras em [docs/INTERFACE.md](docs/INTERFACE.md).

![Menu recolhido](docs/capturas/15_menu_recolhido.png)

## Ajuda e modo guiado

Quem chega ao balcão sem ter visto o sistema não precisa de manual na gaveta: o programa explica a
si mesmo, em dois níveis.

- **Mentor (uso orientado)** — uma faixa no rodapé do conteúdo conduz o operador pela tela aberta, passo
  a passo, e **destaca o campo de cada passo** (borda na cor de destaque) rolando a tela até ele. É
  ligado no primeiro uso. Dá para avançar, voltar, concluir ou parar — e "parar" desliga o modo guiado
  para as próximas telas.
- **Guia completo (Ajuda, no menu, ou `F1`)** — 14 temas com busca sem acento: cada tela, cada campo,
  atalhos, backup, mensagens de erro e o que fazer. O texto é escrito a partir das telas deste
  programa (nomes de campo, botões e atalhos reais), e um teste amarra os dois lados: se um campo for
  renomeado e o guia não acompanhar, a suíte falha.
- **Reativar o uso orientado** — é o botão no rodapé da Ajuda. A escolha fica gravada na base
  (`ajuda.guiado`) e sobrevive a fechar o programa; "Começar do primeiro passo" religa e recomeça.
- **Salvar o guia (.md)** — o guia inteiro em Markdown, para imprimir, colar no wiki da loja ou mandar
  para quem está sendo treinado.

![Mentor conduzindo o PDV](docs/capturas/30_mentor_pdv.png)

![Guia completo](docs/capturas/32_ajuda_guia.png)

## Manual do usuário (web)

O guia dentro do programa resolve a dúvida do momento; o **manual** é o documento inteiro, para
quem está aprendendo do zero e para quem quer entender o que o programa faz por baixo.

**[`manual/index.html`](manual/index.html)** — um arquivo só, 22 capítulos, sem internet, sem
instalação: abra no navegador (duplo clique) ou leia no celular. Vem versionado no repositório, então
funciona também quando o programa ainda não está instalado.

- **Duas trilhas no mesmo texto** — cada capítulo começa com o que a pessoa vê na tela, sem jargão;
  o que é técnico (linha de comando, banco, variáveis de ambiente) fica num bloco recolhido
  **"Para usuário avançado"**.
- **Feito do próprio programa** — o passo a passo, os campos e os atalhos de cada tela são lidos do
  guia que vive no código (`aplicacao/ajuda.py`); se uma tela muda, o manual é regerado a partir dela.
- **Imagens de verdade** — 25 capturas das telas reais (`docs/capturas/`), embutidas no HTML: clique
  para ampliar.
- **Demonstrações que respondem** — calculadora de troco (até três formas de pagamento), o caminho de
  uma venda em cinco passos, a **matriz de permissões real** dos cinco perfis (32 ações, filtrável) e
  a tabela de atalhos com busca.
- **Leitura confortável** — sumário lateral com o capítulo atual marcado, busca no texto inteiro com
  destaque, tema claro/escuro, funciona em tela pequena e imprime/exporta em PDF pelo próprio
  navegador.

Regenerar depois de mudar telas ou o guia:

```bash
make manual      # escreve manual/index.html
python3 ferramentas/gerar_manual.py --sem-imagens   # versão leve, sem as capturas
```


## Exportação (Excel e PDF)

Todo relatório tem o botão **Exportar** no cabeçalho do cartão, com dois formatos:

| Tela | Relatório | Conteúdo |
| --- | --- | --- |
| Fechamento | Fechamento do caixa | resumo, por forma de pagamento, por operador, conciliação, turnos, pendentes, estoque, crediário |
| Vendas | Vendas do período | cupons do período com total, aplicado e status |
| Produtos | Catálogo e estoque | saldo, custo, preço e situação por produto |
| Auditoria | Trilha de auditoria | eventos com ator, entidade e motivo |
| Caixa | Fechamento do turno | fundo, vendas em dinheiro, recebimentos, sangrias, suprimentos, esperado, contado, diferença, movimentos e contagem por denominação |
| Clientes | Clientes | limite, em aberto, disponível e vencido por cliente (documento mascarado) |
| Crediário | Crediário | títulos com vencimento, principal, recebido, saldo, atraso e status |
| Estoque | Estoque | saldo, mínimo, ponto de pedido, situação e valor a custo + resumo por situação |

- **Excel (.xlsx)**: aba `Resumo` + uma aba por tabela, com filtro automático, cabeçalho congelado,
  **valores como número** (dá para somar) e **datas como data**.
- **PDF**: A4 com identificação da loja, indicadores, tabelas, avisos e rodapé `página X de Y`.
- Exportar exige a permissão `EXPORTAR_DADOS` (master, admin, gerente e contabilidade) e **fica na
  trilha de auditoria** com autor, formato, filtros e nome do arquivo.
- Arquivos de exemplo (dados fictícios): [`fechamento-exemplo`](docs/exemplos/fechamento-exemplo.pdf),
  [`turno-exemplo`](docs/exemplos/turno-exemplo.pdf) e [`estoque-exemplo`](docs/exemplos/estoque-exemplo.pdf),
  cada um em `.pdf` e `.xlsx`.

Pela linha de comando (senha em `BUSSOLA_SENHA` ou no prompt):

```bash
bussola exportar --banco dados/pdv.db --tipo fechamento --data 2026-11-11 \
    --formato pdf --login master
bussola exportar --banco dados/pdv.db --tipo vendas --de 2026-11-01 --ate 2026-11-11 \
    --formato xlsx --login gerente
bussola exportar --banco dados/pdv.db --tipo estoque --formato xlsx --login gerente
bussola exportar --banco dados/pdv.db --tipo turno --formato pdf --login master
```

Tipos disponíveis: `fechamento`, `vendas`, `catalogo`, `auditoria`, `crediario`, `clientes`,
`estoque` e `turno` (`--turno <id>` para um turno específico, `--incluir-pagos` no crediário).

Detalhes, limites e checklist de conferência em [docs/EXPORTACAO.md](docs/EXPORTACAO.md).

![Fechamento com o botão Exportar](docs/capturas/05_fechamento.png)

![Carteira de clientes com exportação](docs/capturas/16_clientes.png)

## Impressão

O mesmo documento impresso em três suportes — sem uma linha de texto duplicada no código:

| Suporte | Colunas | Onde sai |
|---|---|---|
| Bobina 58 mm | 32 | térmica de mesa (POS-58, MP-58) |
| Bobina 80 mm | 48 | térmica de balcão (POS-80, Elgin, Bematech, Epson TM) — padrão |
| Folha A4 | 80 | jato de tinta ou laser comum |

- **Dois motores**: `SISTEMA` (driver do Windows/CUPS — funciona em qualquer impressora e imprime
  A4) e `ESCPOS` (bytes crus: corte automático, gaveta e código de barras nativo na térmica).
- **Prévia antes do papel**: papel, impressora e cópias escolhidos no diálogo, desenho feito pelo
  mesmo código que imprime. `Salvar PDF` e `Salvar TXT` quando não há impressora à mão.
- **Onde imprimir**: cupom ao finalizar a venda, **F8** para a 2ª via da última venda, "Reimprimir
  cupom" na tela de **Vendas** (qualquer venda do período), "Imprimir turno" no Caixa, o comprovante
  de fechamento logo depois de fechar o turno e **"Imprimir" em toda tela de relatório** (fechamento,
  vendas, catálogo, auditoria, clientes, crediário, estoque) — sempre ao lado do "Exportar" e pela
  mesma consulta.
- **Código de barras CODE 39** com o número do cupom (`1-000012`), desenhado módulo a módulo no papel
  e nativo na térmica.
- **Cada impressão é auditada** (`IMPRESSAO_REALIZADA` / `IMPRESSAO_FALHOU`). Cupom exige
  `CUPOM_REIMPRIMIR` (atendente tem); relatório exige `EXPORTAR_DADOS` (o atendente não tem).
- Cupom é **documento interno, não fiscal** — o aviso vai impresso nele.

Exemplos (dados fictícios): [`cupom 58 mm`](docs/exemplos/cupom-exemplo-bobina58.pdf),
[`cupom 80 mm`](docs/exemplos/cupom-exemplo-bobina80.pdf),
[`cupom em A4`](docs/exemplos/cupom-exemplo-a4.pdf) e
[`cupom em texto`](docs/exemplos/cupom-exemplo-58mm.txt).
Pela linha de comando (senha em `BUSSOLA_SENHA` ou no prompt):

```bash
bussola imprimir --banco dados/pdv.db --tipo cupom --venda 1-000012 --login atendente1
bussola imprimir --banco dados/pdv.db --tipo turno --papel BOBINA_58 --login gerente
bussola imprimir --banco dados/pdv.db --tipo fechamento --data 2026-11-11 \
    --saida /mnt/pendrive/fechamento.pdf --login master
```

Sem `--saida`, imprime na impressora configurada; com `--saida .pdf` ou `.txt`, grava arquivo e não
gasta papel.

Configuração, arquitetura, roteiro de teste em impressora real e tabela de problemas comuns em
[docs/IMPRESSAO.md](docs/IMPRESSAO.md).

![Prévia de impressão](docs/capturas/24_impressao_previa.png)

## Instalação

Há dois caminhos. O guia completo, com passo a passo para leigo, solução de
problemas e checklist de validação, está em
**[docs/INSTALACAO_WINDOWS.md](docs/INSTALACAO_WINDOWS.md)**.

### Downloads prontos — `v0.16.0` (Windows, Linux e macOS)

Todos os pacotes ficam publicados em **[GitHub Releases (`v0.16.0`)](https://github.com/davidcreator/bussolapdv/releases/tag/v0.16.0)** (ou veja [todas as releases](https://github.com/davidcreator/bussolapdv/releases)):

| Sistema | Pacote | Observação |
|---|---|---|
| **Windows (x64)** | [`BussolaPDV-0.16.0-setup.exe`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/BussolaPDV-0.16.0-setup.exe) | **Recomendado** — Inno Setup 6, assistente pt-BR, por usuário |
| **Windows (x64)** | [`BussolaPDV-0.16.0-setup.msi`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/BussolaPDV-0.16.0-setup.msi) | WiX Toolset v5 — suporta `msiexec /i ... /qn` |
| **Windows (x64)** | [`BussolaPDV-0.16.0-win64.zip`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/BussolaPDV-0.16.0-win64.zip) | Portátil — extraia e abra `BussolaPDV.exe` |
| **Linux (x86_64)** | [`BussolaPDV-0.16.0-linux-x86_64.tar.gz`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/BussolaPDV-0.16.0-linux-x86_64.tar.gz) | Extraia e execute `./Instalar.sh` (sem `sudo`) |
| **macOS** | [`BussolaPDV-0.16.0-macos.dmg`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/BussolaPDV-0.16.0-macos.dmg) · [`.zip`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/BussolaPDV-0.16.0-macos.zip) | Arraste `BussolaPDV.app` para *Aplicativos* |
| **Integridade** | [`SHA256SUMS.txt`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/SHA256SUMS.txt) | Hashes SHA-256 para conferir antes de executar |

### Windows — instalador (mais simples)

Baixe [`BussolaPDV-0.16.0-setup.exe`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/BussolaPDV-0.16.0-setup.exe) (Inno Setup), [`BussolaPDV-0.16.0-setup.msi`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/BussolaPDV-0.16.0-setup.msi)
(Windows Installer) ou o [`.zip` portátil](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/BussolaPDV-0.16.0-win64.zip) nas
[Releases](https://github.com/davidcreator/bussolapdv/releases), execute e siga o assistente.
Na primeira abertura o próprio programa pede o nome da loja e cria o Admin Master.
O binário **não é assinado digitalmente**: o SmartScreen avisa na primeira execução — o guia
explica por quê e como conferir o [`SHA256SUMS.txt`](https://github.com/davidcreator/bussolapdv/releases/download/v0.16.0/SHA256SUMS.txt).

Os artefatos saem do workflow [`.github/workflows/windows.yml`](.github/workflows/windows.yml)
(runner `windows-latest`, inclusive criando rascunho de Release ao enviar uma tag `v*`) ou do seu
próprio build, em uma máquina Windows (ou dê duplo clique em `empacotamento\gerar_instalador.bat`):

```bat
powershell -ExecutionPolicy Bypass -File empacotamento\build_windows.ps1
```

Saída: `dist\BussolaPDV\BussolaPDV.exe`, `dist\BussolaPDV-<versão>-win64.zip`,
`dist\instalador\BussolaPDV-<versão>-setup.exe` (Inno Setup 6),
`dist\instalador\BussolaPDV-<versão>-setup.msi` (WiX Toolset v5) e `SHA256SUMS.txt`.

### Windows — rodando do código

Requer [Python 3.12 x64](https://www.python.org/downloads/windows/) — marque
**“Add python.exe to PATH”** no instalador.

```bat
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install -e .

bussola init --banco dados\pdv.db --admin-login master --admin-nome "Seu Nome"
bussola-pdv --banco dados\pdv.db
```

Pacotes de execução (o resto vem como dependência deles):

| Pacote | Versão | Papel |
| --- | --- | --- |
| `PySide6-Essentials` | `>=6.6,<7` | interface Qt 6; no Windows as DLLs já vêm no wheel |
| `argon2-cffi` | `>=23.1,<26` | hash de senha Argon2id |

Extras: `dev` (`pytest`, `pytest-cov`, `ruff`, `mypy`) e `empacotamento` (`pyinstaller`).
Nenhuma dependência de sistema extra no Windows. Base e cópias ficam em
`%LOCALAPPDATA%\BussolaPDV` (sobreponível com a variável `BUSSOLA_DADOS`), fora da pasta do programa.

### Linux (desenvolvimento)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

O Qt precisa de bibliotecas de sistema
(`libxkbcommon0 libgl1 libegl1 libfontconfig1 libdbus-1-3`); `make test` usa Qt offscreen.

## Uso rápido

```bash
# base fictícia completa + interface
bussola demo --banco dados/demo.db
bussola ui --banco dados/demo.db
# usuários: master / admin / gerente / contabilidade / operador — senha: Bussola#2026

# base vazia com administrador (pergunta a senha ou usa BUSSOLA_SENHA_ADMIN)
bussola init --banco dados/bussola.db

# diagnóstico, relatório e cópia de segurança
bussola info --banco dados/demo.db
bussola relogio                      # fuso, data de negócio e aviso de `tzdata`
bussola relogio --banco dados/demo.db
bussola fechamento --banco dados/demo.db --data 2026-11-11
bussola backup --banco dados/demo.db            # cópia + manifesto, na pasta de dados
bussola backup --listar                         # cópias, tamanho e integridade
bussola backup --verificar copias/pdv-....db    # confere antes de confiar
bussola backup --restaurar copias/pdv-....db    # (feche o programa antes)
```

Sem instalar o pacote: `PYTHONPATH=src python -m bussola_pdv.cli <comando>`.

## Desenvolvimento

```bash
make test        # pytest (Qt em modo offscreen)
make lint        # ruff
make tipos       # mypy
make capturas    # gera docs/capturas/*.png sem servidor gráfico
make responsivo  # mede a interface de 640×440 a 2560×1440 e aponta o que estoura
make limpar      # remove caches
```

Atalhos na tela de PDV: `F2` foca o código, `Enter` adiciona, `Del` remove o item selecionado,
`F4` finaliza, `F6` cancela o cupom, `Esc` limpa a mensagem. `F1` abre a Ajuda em qualquer tela.

## Estrutura

```
src/bussola_pdv/
  dominio/         regras puras (dinheiro, venda, pagamentos, caixa, crediário, estoque, auditoria)
  aplicacao/       casos de uso, transações, autorização, relatórios
  infra/sqlite/    conexão, migrações versionadas, repositórios, massa demo
  ui/              PySide6: casca (sidebar/topbar/cartões), tema, ícones, login, PDV, caixa, consultas,
                   telas de clientes/crediário/estoque, primeiro uso e entrada do app empacotado
  ui/exportacao.py botão Exportar (menu Excel/PDF) usado em todas as telas de relatório
  ui/impressao.py  prévia de impressão e botão Imprimir (bobina 58/80 e A4)
  dominio/impressao.py  documento imprimível (blocos, papéis, CODE 39) — dado, não texto
  aplicacao/impressao.py  monta cupom/turno e despacha pelo motor configurado, com auditoria
  infra/impressao/ desenho em grade no driver/PDF, bytes ESC/POS, envio cru e texto puro
  dominio/relatorio.py  Relatorio/Tabela/Coluna: o documento como dado, sem formato
  dominio/devolucao.py  devolução: tipo, prazo (CDC, garantia do produto) e destino do valor
  dominio/encargos.py   calculadora de multa e juros de mora (base, ainda não cobrada)
  aplicacao/devolucao.py  registra devolução: estoque, caixa, crediário e auditoria
  aplicacao/fiscal.py   contrato do emissor fiscal (desligado) e lista de pendências
  aplicacao/exportacao.py  monta fechamento/vendas/catálogo/auditoria/crediário/clientes/estoque/turno
                   e grava com auditoria
  infra/api/       API HTTP local (127.0.0.1 + token) sobre os mesmos serviços da tela
  infra/nuvem/     contrato de armazenamento (S3/Azure Blob) para backup futuro
  infra/exportacao/ escritores .xlsx (biblioteca padrão) e .pdf (Qt), mais formatação pt-BR
  ui/admin/        área administrativa: diagnóstico, marca, usuários, permissões, parâmetros, manutenção
  recursos/        logos e ícones oficiais multi-resolução (#334476), empacotados no executável
  cli.py           linha de comando (init, demo, info, backup, fechamento, exportar, ui, api)
  caminhos.py      onde ficam os dados: padrão do sistema, pasta escolhida ou BUSSOLA_DADOS
  diagnostico.py   log de erro e caixa de diálogo para exceção não tratada (app sem console)
tests/             980+ testes: unidade, integração com SQLite real, falhas, UI offscreen,
                   exportação, impressão (documento, PDF, ESC/POS, CLI), empacotamento e manual
ferramentas/       capturas das telas, verificação de responsividade, backup externo, QR Pix e o
                   gerador do manual (gerar_manual.py + o texto em manual_conteudo.py)
manual/index.html  manual do usuário em um arquivo só, gerado por `make manual`
empacotamento/     PyInstaller (.spec, ícones, metadados), Inno Setup (.iss), WiX v5 (.wxs),
                   build_windows.ps1, gerar_instalador.bat e gerar_pacote.py
docs/              análise do repositório de origem, decisões (ADRs), interface, exportação,
                   impressão, instalação no Windows, releases, doações (qr-pix.svg), plano e capturas
```

## Limites explícitos

- **Não** é sistema fiscal e não emite NFC-e/SAT — e isso é **escopo fechado**, não pendência
  ([ADR-029](docs/DECISOES.md)): o uso é interno (bazar de ONG, no lugar da caderneta). A marca
  personalizada muda a interface e o rodapé do comprovante interno, nunca um documento fiscal.
- **Não** suporta abrir o mesmo arquivo SQLite em pasta compartilhada de rede; para vários caixas
  vendendo ao mesmo tempo, use o modo cliente-servidor HTTPS embutido ([docs/REDE.md](docs/REDE.md)).
- A trilha de auditoria detecta adulteração, mas **não** impede um administrador do sistema de
  reescrever o banco inteiro.
- Pagamentos eletrônicos são registro manual; nenhuma integração bancária está homologada.
- **O que continua sem botão** (lista completa no manual, seção *o que já tem botão e o que ainda
  não tem*): cancelar/estornar uma **entrada já lançada** (o caminho é um ajuste com motivo),
  **importar planilha** de produtos, **crédito a favor** do cliente e **estorno de PIX/cartão** na
  adquirente.
- **Recursos opcionais desligados de fábrica ou fora de escopo**: homologação fiscal está desligada
  e fora de escopo ([docs/FISCAL.md](docs/FISCAL.md), [ADR-029](docs/DECISOES.md),
  [ADR-032](docs/DECISOES.md)); backup em nuvem AWS S3/Azure Blob ([docs/NUVEM.md](docs/NUVEM.md)) e
  encargos de atraso no crediário ([docs/ENCARGOS.md](docs/ENCARGOS.md)) só passam a atuar quando
  explicitamente configurados.
- **Empacotamento Windows não é compilado cruzadamente no Linux**: os instaladores `.exe` (Inno
  Setup 6), `.msi` (WiX v5) e `.zip` portátil são gerados e validados no Windows — automaticamente
  pelo workflow `.github/workflows/windows.yml` ou localmente via `empacotamento/build_windows.ps1`
  e `empacotamento/gerar_instalador.bat` ([docs/INSTALACAO_WINDOWS.md](docs/INSTALACAO_WINDOWS.md)).
- **Impressão foi validada por teste automatizado e em modo PDF/arquivo, não em hardware**: o CI não
  tem CUPS nem impressora física. O roteiro de conferência em máquina real está em
  [docs/IMPRESSAO.md](docs/IMPRESSAO.md#4-o-que-foi-testado--e-o-que-não-foi).

## O que é (e não é) o diretório `prototipo/`

`prototipo/especificacao/` guarda o material original: 23 documentos, 20 planilhas `.xlsx`, 5 módulos
VBA e 20 scripts que geraram as planilhas. Ele é referência histórica e de regra de negócio; a
aplicação não lê nem executa nada dali. Antes de abrir qualquer planilha como se fosse o sistema,
leia [prototipo/README.md](prototipo/README.md).

## Contribuir e apoiar

Contribuição de código, relato de defeito, testes em máquina real e revisão de texto são muito
bem-vindos — o guia completo está em [CONTRIBUINDO.md](CONTRIBUINDO.md), junto com as regras que o
projeto não abre mão (dinheiro em centavos inteiros, tela não calcula, tudo auditado).

Para apoiar **financeiramente** via **PIX**, use o QR Code e a chave publicados na seção em destaque
**[Apoie o projeto — Doações](#doacoes)** (no topo deste README) ou consulte
[CONTRIBUINDO.md](CONTRIBUINDO.md#parte-2--apoiar-financeiramente). O gerador do QR Code PIX usado
pelo projeto também é versionado aqui (`ferramentas/gerar_qr_pix.py`).

[![Apoie via PIX — Doações](https://img.shields.io/badge/Apoie%20via%20PIX-Doa%C3%A7%C3%B5es-32BCAD?logo=pix&logoColor=white)](#doacoes)
[![Contribuir e apoiar](https://img.shields.io/badge/contribuir-CONTRIBUINDO.md-334476)](CONTRIBUINDO.md)

## Licença

GPL-2.0-or-later — veja [LICENSE](LICENSE) e [NOTICE.md](NOTICE.md). As imagens de referência do
repositório de origem **não** foram incorporadas. Os logotipos e ícones oficiais do projeto vivem em
`src/bussola_pdv/recursos/` ([ADR-028](docs/DECISOES.md),
[docs/IDENTIDADE_PROJETO.md](docs/IDENTIDADE_PROJETO.md)).
