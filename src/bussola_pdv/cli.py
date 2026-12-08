"""Linha de comando do Bússola PDV (sem dependência externa).

Uso::

    bussola init --banco dados/pdv.db --admin-login admin   # cria base + admin
    bussola demo --banco dados/demo.db                      # massa fictícia
    bussola info --banco dados/demo.db                      # versão/integridade
    bussola backup --banco dados/demo.db --destino copias/
    bussola fechamento --banco dados/demo.db --data 2026-11-11
    bussola exportar --banco dados/demo.db --tipo fechamento --data 2026-11-11 \
        --formato pdf --login master                        # relatório em arquivo
    bussola ui --banco dados/demo.db                        # interface Qt
    bussola dados                                           # onde a instalação guarda dados
    bussola dados --definir "D:\\PDV" --mover               # muda a pasta dos dados
"""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sqlite3
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from . import __app_name__, __version__
from .aplicacao.autenticacao import ServicoAutenticacao
from .aplicacao.backup import ServicoBackup, inspecionar
from .aplicacao.contexto import Contexto
from .aplicacao.exportacao import ServicoExportacao
from .aplicacao.importacao import (
    AcaoLinhaImportacao,
    ServicoImportacaoProdutos,
    escrever_modelo_csv,
)
from .aplicacao.impressao import ServicoImpressao
from .aplicacao.recuperacao import listar_masters, recuperar_admin_master
from .aplicacao.relatorios import ServicoRelatorios
from .caminhos import (
    banco_em,
    definir_diretorio_de_dados,
    diretorio_de_dados,
    diretorio_de_dados_padrao,
    origem_do_diretorio,
    pasta_de_copias,
    pasta_de_logs,
    pasta_de_relatorios,
    voltar_ao_diretorio_padrao,
)
from .dominio.dinheiro import Dinheiro
from .dominio.erros import ErroBussola, ErroValidacao
from .dominio.impressao import PERFIS_PAPEL, Papel
from .dominio.relatorio import Relatorio
from .dominio.relogio import FUSO_PADRAO, RelogioFixo, RelogioSistema, avisos_de_fuso
from .dominio.usuario import Acao, Perfil
from .infra.massa_demo import popular, relogio_demo
from .infra.nuvem import ConfiguracaoNuvem
from .infra.sqlite.conexao import abrir_conexao, fazer_backup


def _contexto(args: argparse.Namespace) -> Contexto:
    caminho = Path(args.banco)
    return Contexto.abrir(caminho)


def _exigir_banco(caminho: str) -> None:
    if not Path(caminho).exists():
        raise ErroValidacao(f"Banco não encontrado: {caminho}. Rode `bussola init` ou `bussola demo`.")


# -- comandos -------------------------------------------------------------------
def cmd_init(args: argparse.Namespace) -> int:
    destino = Path(args.banco)
    if destino.exists() and not args.forcar:
        raise ErroBussola(f"Já existe banco em {destino}. Use --forcar para recriar (perde dados).")
    if destino.exists() and args.forcar:
        destino.unlink()
    ctx = Contexto.abrir(destino)
    servico = ServicoAutenticacao(ctx)
    senha = args.senha or os.environ.get("BUSSOLA_SENHA_ADMIN") or getpass.getpass(
        "Senha do Admin Master (mín. 8 caracteres, com variedade): "
    )
    admin = servico.criar_usuario(
        login=args.admin_login,
        nome=args.admin_nome,
        senha=senha,
        perfil=Perfil.ADMIN_MASTER,
        criar_admin_inicial=True,
    )
    caixa_id = ctx.caixas.garantir_caixa(args.caixa, criado_em=ctx.agora().isoformat())
    print(f"{__app_name__} {__version__}")
    print(f"Banco criado: {destino.resolve()}")
    print(f"Esquema na versão: {ctx.versao_esquema()}")
    print(f"Admin Master: {admin.login} ({admin.perfil.rotulo}) — proprietário da instalação")
    print(f"Caixa cadastrado: {args.caixa} ({caixa_id})")
    ctx.fechar()
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    destino = Path(args.banco)
    if destino.exists() and not args.forcar:
        raise ErroBussola(f"Já existe banco em {destino}. Use --forcar para recriar.")
    if destino.exists():
        destino.unlink()
    ctx = Contexto.abrir(destino, relogio=relogio_demo())
    resumo = popular(ctx)
    print(f"{__app_name__} {__version__} — base de demonstração")
    print(f"Banco: {destino.resolve()}")
    print(json.dumps(resumo, ensure_ascii=False, indent=2, default=str))
    print("\nAtenção: dados fictícios. Não use para operação real.")
    ctx.fechar()
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    _exigir_banco(args.banco)
    ctx = Contexto.abrir(Path(args.banco))
    integro, problemas = ctx.conferir_integridade()
    verificacao = ctx.auditoria.verificar()
    print(f"{__app_name__} {__version__}")
    print(f"Banco: {Path(args.banco).resolve()}")
    print(f"Esquema: v{ctx.versao_esquema()}")
    print(f"Integridade SQLite: {'OK' if integro else 'FALHA'}")
    for problema in problemas:
        print(f"  - {problema}")
    print(f"Trilha de auditoria: {verificacao.mensagem}")
    print(f"Produtos: {len(ctx.produtos.listar(apenas_ativos=False, limite=10000))}")
    print(f"Clientes: {len(ctx.clientes.listar(limite=10000))}")
    turnos = ctx.caixas.turnos_abertos()
    print(f"Turnos abertos: {len(turnos)}")
    for turno in turnos:
        print(f"  - caixa {turno.caixa_id} desde {turno.aberto_em.isoformat()}")
    ctx.fechar()
    return 0


def cmd_backup(args: argparse.Namespace) -> int:
    """Cópia de segurança: criar, listar, verificar, restaurar ou recuperar.

    O padrão continua sendo criar uma cópia verificada. `--restaurar` e
    `--recuperar` existem para o dia em que a interface não abre: são a mesma
    operação do `ferramentas/backup_externo.py`, mas com o pacote instalado.
    """
    if args.verificar:
        return _verificar_copia(args)
    if args.listar:
        return _listar_copias(args)
    if args.restaurar:
        return _restaurar_copia(args)
    if args.recuperar:
        return _recuperar_base(args)

    _exigir_banco(args.banco)
    ctx = Contexto.abrir(Path(args.banco))
    try:
        servico = ServicoBackup(ctx)
        copia = (
            servico.automatico(destino=args.destino, manter=args.manter)
            if args.automatico
            else servico.criar(rotulo="manual", destino=args.destino)
        )
    finally:
        ctx.fechar()
    if copia is None:
        print("Já existe cópia automática recente; nada a fazer.")
        return 0
    print(f"Backup gravado: {copia.arquivo.resolve()}")
    print(f"  {copia.resumo()}")
    print(f"  registros: {copia.contagens}")
    print(f"  manifesto: {copia.manifesto.name} (sha256 {copia.sha256[:16]}…)")
    if args.nuvem:
        return _enviar_para_nuvem(args, copia.arquivo, copia.manifesto)
    return 0


def _configuracao_nuvem(args: argparse.Namespace) -> ConfiguracaoNuvem:
    provedor = "S3" if args.nuvem == "aws" else "AZURE_BLOB"
    recipiente = args.nuvem_recipiente or os.environ.get(
        "BUSSOLA_NUVEM_RECIPIENTE", ""
    )
    if not recipiente:
        raise ErroValidacao(
            "Informe --nuvem-recipiente (balde no S3 ou contêiner no Azure) ou defina "
            "BUSSOLA_NUVEM_RECIPIENTE."
        )
    return ConfiguracaoNuvem(
        provedor=provedor,
        recipiente=recipiente,
        regiao=args.nuvem_regiao or os.environ.get("BUSSOLA_AWS_REGIAO", "sa-east-1"),
        conta=os.environ.get("BUSSOLA_AZURE_CONTA", ""),
        prefixo=args.nuvem_prefixo,
    )


def _enviar_para_nuvem(args: argparse.Namespace, arquivo: Path, manifesto: Path) -> int:
    """Sobe a cópia e o manifesto. Falhou a nuvem, a cópia local continua válida."""
    from .infra.nuvem import (
        ArmazenamentoNuvem,
        ErroNuvem,
        NuvemNaoConfigurada,
        criar_armazenamento,
        enviar_backup,
    )

    try:
        armazenamento: ArmazenamentoNuvem = criar_armazenamento(_configuracao_nuvem(args))
    except (NuvemNaoConfigurada, ErroNuvem) as exc:
        print(f"Nuvem não configurada: {exc}")
        print(f"A cópia local continua em {arquivo.parent} — nada foi perdido.")
        return 2
    try:
        chave = enviar_backup(armazenamento, arquivo)
        chave_manifesto = enviar_backup(armazenamento, manifesto)
    except ErroNuvem as exc:
        print(f"Falha ao enviar para a nuvem: {exc}")
        print(f"A cópia local continua em {arquivo.parent} — nada foi perdido.")
        return 2
    print(f"Nuvem: {_configuracao_nuvem(args).rotulo}")
    print(f"  enviado: {chave}")
    print(f"  enviado: {chave_manifesto}")
    return 0


def _verificar_copia(args: argparse.Namespace) -> int:
    info = inspecionar(args.verificar)
    print(f"Arquivo: {info.arquivo}")
    print(f"Integridade: {'OK' if info.integro else 'FALHA'} — {info.detalhe}")
    print(f"  {info.resumo()}")
    print(f"  registros: {info.contagens}")
    return 0 if info.integro else 2


def _listar_copias(args: argparse.Namespace) -> int:
    pasta = Path(args.destino)
    for arquivo in sorted(pasta.glob("*.db")):
        info = inspecionar(arquivo)
        print(f"{info.nome}  {'íntegra' if info.integro else 'COM PROBLEMAS'}")
        print(f"  {info.resumo()}")
    return 0


def _restaurar_copia(args: argparse.Namespace) -> int:
    _exigir_banco(args.banco)
    ctx = Contexto.abrir(Path(args.banco))
    copia = inspecionar(args.restaurar)
    if not copia.integro:
        print(f"Cópia inválida: {copia.detalhe}", file=sys.stderr)
        ctx.fechar()
        return 2
    seguranca = ServicoBackup(ctx).restaurar_arquivo(args.restaurar)
    print(f"Base restaurada a partir de {args.restaurar}")
    print(f"Base anterior guardada em {seguranca}")
    print("Abra o programa e confira o fechamento do dia antes de voltar a vender.")
    return 0


def _recuperar_base(args: argparse.Namespace) -> int:
    origem = Path(args.recuperar)
    destino = origem.with_name(f"{origem.stem}-recuperado.db")
    ctx = Contexto.abrir(Path(args.banco)) if Path(args.banco).exists() else None
    try:
        if ctx is not None:
            copia = ServicoBackup(ctx).recuperar(origem, destino)
        else:  # sem base saudável por perto, cria um contexto temporário para o relógio
            from .aplicacao.contexto import Contexto as _Contexto

            temporario = _Contexto.em_memoria()
            try:
                copia = ServicoBackup(temporario).recuperar(origem, destino)
            finally:
                temporario.fechar()
    finally:
        if ctx is not None:
            ctx.fechar()
    print(f"Base recuperada: {copia.arquivo}")
    print(f"  {copia.detalhe}")
    print(f"  {copia.resumo()}")
    return 0 if copia.integro else 1


def cmd_fechamento(args: argparse.Namespace) -> int:
    _exigir_banco(args.banco)
    ctx = Contexto.abrir(Path(args.banco))
    relatorio = ServicoRelatorios(ctx).fechamento_dia(args.data)
    resumo = relatorio["resumo"]
    print(f"Fechamento {args.data}")
    print(f"Cupons: {resumo['cupons']}  Faturamento: {Dinheiro(resumo['faturamento_centavos']).formatado()}")
    print(f"Ticket médio: {Dinheiro(resumo['ticket_medio_centavos']).formatado()}")
    for forma in relatorio["por_forma"]:
        print(
            f"  {forma['rotulo']:<22} aplicado {Dinheiro(forma['aplicado_centavos']).formatado():>12}"
            f"  pendente {Dinheiro(forma['pendente_centavos']).formatado():>12}"
        )
    conciliacao = relatorio["conciliacao"]
    print(f"Conciliação: {'OK' if conciliacao['conciliado'] else 'DIVERGENTE'} "
          f"(diferença {Dinheiro(conciliacao['diferenca_centavos']).formatado()})")
    print(f"Aviso: {conciliacao['aviso']}")
    ctx.fechar()
    return 0


def cmd_exportar(args: argparse.Namespace) -> int:
    """Exporta um relatório em Excel ou PDF, autenticando quem pede.

    A autenticação não é burocracia: exportar tira dado da loja, então o CLI
    exige um usuário com `EXPORTAR_DADOS` e registra o evento na auditoria —
    exatamente como a interface. A senha vem de `BUSSOLA_SENHA` (útil em script)
    ou é perguntada no terminal.
    """
    _exigir_banco(args.banco)
    formato = args.formato.lower().lstrip(".")
    if formato not in ("xlsx", "pdf"):
        raise ErroValidacao("Formato inválido: use xlsx ou pdf.")

    ctx = Contexto.abrir(Path(args.banco))
    try:
        senha = os.environ.get("BUSSOLA_SENHA") or getpass.getpass(f"Senha de {args.login}: ")
        usuario = ServicoAutenticacao(ctx).entrar(args.login, senha).usuario
        servico = ServicoExportacao(ctx)
        relatorio = _montar_relatorio(servico, args)
        destino = Path(args.destino) if args.destino else None
        if destino is None:
            from .caminhos import pasta_de_relatorios

            destino = pasta_de_relatorios() / relatorio.nome_de_arquivo(formato)
        elif destino.is_dir():
            destino = destino / relatorio.nome_de_arquivo(formato)
        elif destino.suffix.lower() != f".{formato}":
            destino = destino.with_suffix(f".{formato}")
        caminho = servico.exportar(usuario, relatorio, destino)
    finally:
        ctx.fechar()

    print(f"{__app_name__} {__version__}")
    print(f"Relatório: {relatorio.titulo}")
    print(f"Formato: {formato} · linhas: {relatorio.linhas}")
    print(f"Arquivo: {caminho.resolve()}")
    print("Documento interno de conferência: não é documento fiscal.")
    return 0


def _montar_relatorio(servico: ServicoExportacao, args: argparse.Namespace) -> Relatorio:
    tipo = args.tipo
    if tipo == "fechamento":
        if not args.data:
            raise ErroValidacao("Informe --data AAAA-MM-DD para o fechamento.")
        return servico.relatorio_fechamento(args.data)
    if tipo == "vendas":
        if not (args.de and args.ate):
            raise ErroValidacao("Informe --de e --ate (AAAA-MM-DD) para vendas.")
        return servico.relatorio_vendas(args.de, args.ate)
    if tipo == "catalogo":
        return servico.relatorio_catalogo(args.busca or "")
    if tipo == "auditoria":
        return servico.relatorio_auditoria(args.limite)
    if tipo == "crediario":
        return servico.relatorio_crediario(incluir_pagos=args.incluir_pagos)
    if tipo == "clientes":
        return servico.relatorio_clientes(args.busca or "")
    if tipo == "estoque":
        return servico.relatorio_estoque(args.busca or "")
    if tipo == "turno":
        return servico.relatorio_turno(args.turno or None)
    raise ErroValidacao(f"Tipo de relatório desconhecido: {tipo}.")


def cmd_imprimir(args: argparse.Namespace) -> int:
    """Manda um cupom ou relatório para o papel — ou para um arquivo.

    Serve ao caso real de suporte e de retaguarda: "o cupom 1-000012 saiu errado",
    "imprime a conferência do turno para o contador", "salva o fechamento em PDF
    nesse pendrive". Faz o mesmo que a interface, com a mesma permissão e a mesma
    auditoria — a impressão sempre passa por `ServicoImpressao`.

    Sem `--saida`, imprime na impressora configurada. Com `--saida`, grava PDF ou
    TXT (a extensão decide) e **não** gasta papel.
    """
    _exigir_banco(args.banco)
    ctx = Contexto.abrir(Path(args.banco))
    try:
        senha = os.environ.get("BUSSOLA_SENHA") or getpass.getpass(f"Senha de {args.login}: ")
        usuario = ServicoAutenticacao(ctx).entrar(args.login, senha).usuario
        impressao = ServicoImpressao(ctx)
        papel = Papel(args.papel) if args.papel else None

        if args.tipo == "cupom":
            if not args.venda:
                raise ErroValidacao("Informe --venda (id ou rótulo do cupom, ex.: 1-000012).")
            venda = impressao.venda_por_referencia(args.venda)
            documento = impressao.comprovante_da_venda(venda, papel=papel, copia=True)
        else:
            relatorio = _montar_relatorio(ServicoExportacao(ctx), args)
            documento = impressao.documento_de_relatorio(relatorio, papel=papel, rotulo=args.tipo)

        if args.saida:
            destino = Path(args.saida)
            formato = destino.suffix.lstrip(".").lower() or "pdf"
            if formato not in ("pdf", "txt"):
                raise ErroValidacao("A saída aceita .pdf ou .txt.")
            gravado = impressao.salvar(documento, destino.parent, formato=formato)
            if gravado != destino:
                gravado.replace(destino)
            print(f"{__app_name__} {__version__}")
            print(f"Documento: {documento.titulo}")
            print(f"Papel: {PERFIS_PAPEL[documento.papel].rotulo} · linhas: {len(documento.layout())}")
            print(f"Arquivo: {destino.resolve()} (nada foi impresso)")
        else:
            resultado = impressao.despachar(
                documento, ator=usuario, permissao=Acao.CUPOM_REIMPRIMIR
                if args.tipo == "cupom"
                else Acao.EXPORTAR_DADOS
            )
            print(f"{__app_name__} {__version__}")
            print(f"Documento: {documento.titulo}")
            print(f"Enviado para: {resultado.destino}")
            print(f"Papel: {resultado.papel.value} · linhas: {resultado.linhas}")
        print("Documento interno: não é documento fiscal.")
    finally:
        ctx.fechar()
    return 0


def cmd_dados(args: argparse.Namespace) -> int:
    """Mostra — e opcionalmente muda — a pasta onde a instalação guarda dados.

    Existe porque a escolha feita no primeiro uso é invisível depois: quem liga o
    suporte precisa de um comando que diga **onde** está a base e **por que** está
    ali (ambiente, escolha da instalação ou padrão do sistema).
    """
    if getattr(args, "padrao", False):
        voltar_ao_diretorio_padrao()
        print(f"Pasta de dados voltou ao padrão: {diretorio_de_dados_padrao()}")
    if args.definir:
        pasta = definir_diretorio_de_dados(args.definir)
        print(f"Pasta de dados definida: {pasta}")
        if args.mover:
            _mover_dados(args.origem or None, pasta)

    pasta = diretorio_de_dados()
    print(f"{__app_name__} {__version__}")
    print(f"Pasta de dados: {pasta}")
    print(f"Origem da escolha: {origem_do_diretorio()}")
    print(f"Banco: {banco_em(pasta)}")
    print(f"Cópias: {pasta_de_copias()}")
    print(f"Relatórios: {pasta_de_relatorios()}")
    print(f"Logs: {pasta_de_logs()}")
    return 0


def _mover_dados(origem: str | None, destino: Path) -> None:
    """Copia a base e as subpastas para a pasta nova, conferindo a integridade.

    A base é copiada pela **API de backup do SQLite** (segura com WAL ativo), e não
    com `copy2`: copiar o `.db` com o programa aberto pode deixar de fora o que
    está no `-wal`. Cópias e relatórios vão por `shutil`. Nada é apagado da origem:
    quem chama decide isso depois de conferir.
    """
    import shutil

    from_ = Path(origem).expanduser() if origem else diretorio_de_dados_padrao()
    if not from_.exists():
        raise ErroValidacao(f"Pasta de origem não existe: {from_}")
    if from_.resolve() == destino.resolve():
        raise ErroValidacao("Origem e destino são a mesma pasta.")
    origem_db = banco_em(from_)
    if origem_db.exists():
        conexao = abrir_conexao(origem_db, somente_leitura=True)
        try:
            linha = conexao.execute("PRAGMA integrity_check").fetchone()
            integro = bool(linha) and str(linha[0]).lower() == "ok"
            if not integro:
                raise ErroValidacao(
                    "A base de origem não passou na checagem de integridade: "
                    + (str(linha[0]) if linha else "sem resposta")
                )
            fazer_backup(conexao, banco_em(destino))
        finally:
            conexao.close()
    for item in from_.iterdir():
        if item.name == "logs" or item.name.startswith("pdv.db"):
            continue  # log é da máquina; a base já foi copiada pela API de backup
        alvo = destino / item.name
        if item.is_dir():
            shutil.copytree(item, alvo, dirs_exist_ok=True)
        elif item.is_file():
            shutil.copy2(item, alvo)
    print(f"Dados copiados de {from_} para {destino} (o original não foi apagado).")


def cmd_api(args: argparse.Namespace) -> int:
    """Sobe a API (127.0.0.1 por padrão, TLS na rede) e serve até Ctrl+C."""
    from .infra.api import ConfiguracaoAPI, ServidorAPI
    from .infra.rede.certificado import obter_ou_criar

    _exigir_banco(args.banco)
    token = args.token or os.environ.get("BUSSOLA_API_TOKEN", "")
    if len(token) < 16:
        raise ErroValidacao(
            "Informe --token (ou a variável BUSSOLA_API_TOKEN) com pelo menos 16 caracteres. "
            "Exemplo: python -m bussola_pdv.cli api --token \"$(python -c "
            "'import secrets;print(secrets.token_urlsafe(24))')\""
        )
    certificado = None
    if args.tls:
        if args.host in {"127.0.0.1", "localhost"}:
            print("Aviso: --tls com host local não protege nada além do loopback.")
        # Gerado uma vez e reaproveitado; a chave fica em <dados>/tls.
        pasta_tls = Path(args.tls_pasta) if args.tls_pasta else diretorio_de_dados() / "tls"
        certificado = obter_ou_criar(pasta_tls)
    elif args.host not in {"127.0.0.1", "localhost", "::1"}:
        raise ErroValidacao(
            f"Escutar em {args.host} sem TLS enviaria token e senha em claro na rede. "
            "Use --tls (o programa gera o certificado) ou mantenha 127.0.0.1 com proxy."
        )
    contexto = _contexto(args)
    servidor = ServidorAPI(
        contexto,
        ConfiguracaoAPI(
            token=token,
            host=args.host,
            porta=args.porta,
            tls=certificado,
            terminal=args.terminal,
            log_acesso=args.log_acesso
            or str(pasta_de_logs() / f"api-{datetime.now().strftime('%Y-%m-%d')}.jsonl"),
        ),
    ).iniciar()
    print(f"API no ar em {servidor.endereco} (host {args.host}, porta {servidor.porta})")
    print(f"Terminal: {args.terminal} (o cabeçalho X-Bussola-Terminal troca por requisição)")
    if certificado is not None:
        print(f"TLS: certificado autoassinado em {certificado.certificado}")
        print(f"     impressão digital SHA-256: {certificado.digital}")
        print("     confira essa impressão no terminal antes de confiar no certificado")
    print("Rotas: /v1/saude, /v1/produtos, /v1/estoque, /v1/vendas, /v1/crediario, /v1/turnos,")
    print("       /v1/devolucoes, /v1/relatorios/...; escrita: POST /v1/vendas,")
    print("       POST /v1/turnos, /v1/turnos/{id}/fechar, /v1/crediario/{id}/receber,")
    print("       POST /v1/entradas, POST /v1/devolucoes, /v1/vendas/{id}/cancelar")
    print("Documentação: docs/API.md. Encerre com Ctrl+C.")
    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nEncerrando a API.")
    finally:
        servidor.parar()
        contexto.fechar()
    return 0


def cmd_terminal(args: argparse.Namespace) -> int:
    """Configuração do caixa remoto (ADR-036) por linha de comando.

    A tela é o caminho normal do operador; este comando existe para quem instala
    cinco caixas iguais num sábado e para o suporte conferir, da estação, qual
    servidor ela usa e qual certificado está fixado.
    """
    from .aplicacao.fila_offline import NOME_DO_ARQUIVO, FilaDeVendas
    from .caminhos import diretorio_de_dados
    from .infra.api.cliente import ErroDeComunicacao, inspecionar_certificado
    from .infra.rede.configuracao_terminal import carregar, remover

    pasta = diretorio_de_dados()
    configuracao = carregar(pasta)

    if args.acao == "local":
        if configuracao is None:
            print("Este computador já está em modo local.")
            return 0
        remover(pasta)
        print("Configuração de rede removida: este computador volta a usar a base própria.")
        return 0

    if args.acao == "configurar":
        from .ui.app import criar_aplicacao
        from .ui.remoto import DialogoConfiguracaoDoCaixa

        criar_aplicacao()
        dialogo = DialogoConfiguracaoDoCaixa(pasta)
        if dialogo.exec() != dialogo.DialogCode.Accepted:
            print("Configuração cancelada.")
            return 1
        assert dialogo.configuracao is not None
        print(f"Caixa configurado: {dialogo.configuracao.terminal} → {dialogo.configuracao.endereco}")
        print(f"Digital fixada: {dialogo.configuracao.digital}")
        return 0

    if configuracao is None:
        print("Este computador está em modo local (sem servidor configurado).")
        print("Para ligar a um servidor: bussola terminal configurar")
        return 0

    print(f"{__app_name__} {__version__}")
    print(f"Modo: terminal de {configuracao.endereco}")
    print(f"Caixa: {configuracao.terminal}")
    print(f"Pasta de dados: {pasta}")
    print(f"Digital fixada: {configuracao.digital or '(não fixada — inseguro)'}")

    caminho_da_fila = pasta / NOME_DO_ARQUIVO
    if caminho_da_fila.is_file():
        fila = FilaDeVendas(caminho_da_fila)
        try:
            pendentes = fila.pendentes()
        finally:
            fila.fechar()
        print(f"Vendas pendentes: {len(pendentes)}")
        for registro in pendentes[:10]:
            situacao = "recusada" if registro.precisa_de_atencao else "aguardando"
            print(
                f"  {registro.criada_em[:16]} {registro.operador_login} "
                f"{situacao} {registro.chave[:8]} {registro.motivo}".rstrip()
            )
    else:
        print("Vendas pendentes: nenhuma")

    if args.acao == "testar":
        try:
            inspecao = inspecionar_certificado(configuracao.endereco)
        except ErroDeComunicacao as exc:
            print(f"Servidor não respondeu: {exc}")
            return 2
        if inspecao.digital != configuracao.digital:
            print(f"ATENÇÃO: a digital do servidor é {inspecao.digital},")
            print("diferente da fixada neste caixa. O programa vai recusar esta conexão.")
            return 3
        print("Servidor respondeu e a digital confere com a fixada.")
    return 0


def cmd_ui(args: argparse.Namespace) -> int:
    from .caminhos import diretorio_de_dados
    from .infra.rede.configuracao_terminal import carregar
    from .ui.app import executar

    pasta = diretorio_de_dados()
    # Em modo terminal não existe base nesta máquina: exigir o arquivo aqui
    # impediria o caixa de abrir justamente onde ele deve abrir sem base.
    if not getattr(args, "local", False) and carregar(pasta) is not None:
        return executar(Path(args.banco), pasta_do_caixa=pasta)
    _exigir_banco(args.banco)
    return executar(Path(args.banco), pasta_do_caixa=pasta, forcar_local=bool(args.local))


def cmd_simular_dia(args: argparse.Namespace) -> int:
    """Mostra a data de negócio (fuso da loja) usada nas transações."""
    if not args.banco:
        return cmd_relogio(args)
    _exigir_banco(args.banco)
    ctx = Contexto.abrir(Path(args.banco), relogio=RelogioFixo(datetime.now(tz=UTC)))
    print(f"Data de negócio atual: {ctx.relogio.data_negocio()}")
    print(f"Fuso: {ctx.relogio.fuso()}")
    for aviso in avisos_de_fuso():
        print(f"Aviso: {aviso}")
    ctx.fechar()
    return 0


def cmd_relogio(args: argparse.Namespace) -> int:
    """Diagnóstico do fuso: diz se a base IANA do Windows está disponível."""
    relogio = RelogioSistema()
    print(f"Fuso configurado: {FUSO_PADRAO}")
    print(f"Fuso em uso: {relogio.fuso()}")
    print(f"Data de negócio: {relogio.data_negocio()}")
    avisos = avisos_de_fuso()
    if avisos:
        for aviso in avisos:
            print(f"Aviso: {aviso}")
        print("Correção: pip install tzdata (ou reinstale o programa).")
    else:
        print("Base IANA de fusos: OK")
    return 0


def cmd_recuperar_master(args: argparse.Namespace) -> int:
    """Recupera localmente a senha de uma conta Admin Master com auditoria (P11)."""
    _exigir_banco(args.banco)
    with _contexto(args) as ctx:
        if args.listar:
            masters = listar_masters(ctx)
            if not masters:
                print("Nenhuma conta Admin Master encontrada nesta base.")
                return 0
            for item in masters:
                estado = "ativo" if item.ativo else "INATIVO"
                bloq = f", bloqueado ({item.tentativas_falhas} falhas)" if item.bloqueado else ""
                print(f"- {item.login} ({item.nome}) · {estado}{bloq}")
            return 0

        login = (args.login or "").strip()
        if not login:
            masters = listar_masters(ctx)
            if len(masters) == 1:
                login = masters[0].login
            else:
                raise ErroValidacao(
                    "Informe --login <usuario> (use --listar para ver os Admin Masters da base)."
                )

        motivo = (args.motivo or "").strip()
        if not motivo:
            raise ErroValidacao(
                "Informe --motivo \"...\" explicando a recuperação (fica registrado na auditoria)."
            )

        nova_senha = args.senha or os.environ.get("BUSSOLA_NOVA_SENHA_MASTER")
        if not nova_senha:
            if not sys.stdin.isatty():
                raise ErroValidacao(
                    "Informe a nova senha via BUSSOLA_NOVA_SENHA_MASTER ou --senha."
                )
            primeira = getpass.getpass(f"Nova senha para {login}: ")
            segunda = getpass.getpass("Repita a nova senha: ")
            if primeira != segunda:
                raise ErroValidacao("As senhas digitadas não conferem.")
            nova_senha = primeira

        pasta_backup = (
            None
            if args.sem_backup
            else (Path(args.backup_destino) if args.backup_destino else Path(args.banco).parent / "copias")
        )
        resultado = recuperar_admin_master(
            ctx,
            login=login,
            nova_senha=nova_senha,
            motivo=motivo,
            pasta_backup=pasta_backup,
        )
        print(f"Admin Master recuperado: {resultado.login} ({resultado.nome})")
        if not resultado.estava_ativo:
            print("  Conta reativada (estava inativa).")
        if resultado.estava_bloqueado:
            print("  Bloqueio temporário e contador de falhas limpos.")
        if resultado.copia_seguranca is not None:
            print(f"  Cópia preventiva: {resultado.copia_seguranca}")
        print(f"  Motivo auditado: {resultado.motivo}")
        return 0


def cmd_importar_produtos(args: argparse.Namespace) -> int:
    """Pré-visualiza ou importa catálogo de produtos `.csv`/`.xlsx` (P10)."""
    if args.modelo:
        salvo = escrever_modelo_csv(Path(args.modelo))
        print(f"Planilha modelo gerada: {salvo}")
        return 0

    if not args.arquivo:
        raise ErroValidacao("Informe --arquivo <planilha.csv|xlsx> ou --modelo <destino.csv>.")
    if not args.login:
        raise ErroValidacao("Informe --login <usuario> para assinar a operação na auditoria.")
    _exigir_banco(args.banco)

    caminho = Path(args.arquivo)
    with _contexto(args) as ctx:
        operador = ctx.usuarios.por_login(args.login)
        servico = ServicoImportacaoProdutos(ctx)
        previa = servico.simular(
            operador=operador,
            caminho=caminho,
            atualizar_existentes=bool(args.atualizar),
        )
        print(f"Arquivo: {previa.arquivo}")
        print(f"Resumo: {previa.formatar_resumo()}")
        if previa.colunas_ignoradas:
            print(f"Colunas ignoradas: {', '.join(previa.colunas_ignoradas)}")
        for item in previa.linhas:
            if item.acao is AcaoLinhaImportacao.ERRO:
                print(
                    f"  [ERRO] linha {item.numero_linha} ({item.codigo or 'sem código'}): "
                    f"{item.mensagem}"
                )
        if not args.aplicar:
            print("Prévia concluída (nada foi gravado). Use --aplicar para importar.")
            return 1 if previa.tem_erros else 0

        res = servico.aplicar(
            operador=operador,
            caminho=caminho,
            atualizar_existentes=bool(args.atualizar),
            ignorar_erros=bool(args.ignorar_erros),
        )
        print(
            f"Importação aplicada: {res.criados} novo(s), {res.atualizados} atualizado(s), "
            f"{res.ignorados} ignorado(s), {res.erros_pulados} erro(s) pulado(s), "
            f"{res.movimentos_estoque} saldo(s) inicial(is)."
        )
        return 0


def ctx_stamp() -> str:
    return datetime.now(tz=UTC).astimezone().strftime("%Y%m%d-%H%M%S")


# -- parser ---------------------------------------------------------------------
def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bussola",
        description=f"{__app_name__} — PDV desktop offline (beta, controle interno sem emissão fiscal).",
    )
    parser.add_argument("--version", action="version", version=f"{__app_name__} {__version__}")
    sub = parser.add_subparsers(dest="comando", required=True)

    p_init = sub.add_parser("init", help="cria a base e o administrador inicial")
    p_init.add_argument("--banco", default="dados/bussola.db")
    p_init.add_argument("--admin-login", default="admin")
    p_init.add_argument("--admin-nome", default="Administrador")
    p_init.add_argument("--senha", default=None, help="prefira a variável BUSSOLA_SENHA_ADMIN")
    p_init.add_argument("--caixa", default="Caixa 1")
    p_init.add_argument("--forcar", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_demo = sub.add_parser("demo", help="cria base com massa fictícia de demonstração")
    p_demo.add_argument("--banco", default="dados/demo.db")
    p_demo.add_argument("--forcar", action="store_true")
    p_demo.set_defaults(func=cmd_demo)

    p_info = sub.add_parser("info", help="mostra versão, integridade e auditoria")
    p_info.add_argument("--banco", default="dados/bussola.db")
    p_info.set_defaults(func=cmd_info)

    p_backup = sub.add_parser(
        "backup",
        help="cópia de segurança verificada (criar, listar, verificar, restaurar, recuperar)",
    )
    p_backup.add_argument("--banco", default="dados/bussola.db")
    p_backup.add_argument(
        "--destino", default=None, help="pasta das cópias (padrão: <dados>/copias)"
    )
    p_backup.add_argument("--listar", action="store_true", help="lista as cópias da pasta")
    p_backup.add_argument("--automatico", action="store_true", help="só cria se a última tiver 24 h")
    p_backup.add_argument("--manter", type=int, default=14, help="quantas automáticas guardar")
    p_backup.add_argument("--restaurar", default=None, metavar="ARQUIVO")
    p_backup.add_argument("--verificar", default=None, metavar="ARQUIVO")
    p_backup.add_argument("--recuperar", default=None, metavar="ARQUIVO")
    p_backup.add_argument(
        "--nuvem",
        choices=("aws", "azure"),
        default=None,
        help="depois de criar, envia a cópia para S3 (aws) ou Azure Blob (azure)",
    )
    p_backup.add_argument(
        "--nuvem-recipiente", default=None, help="balde (S3) ou contêiner (Azure)"
    )
    p_backup.add_argument("--nuvem-regiao", default=None, help="região AWS (padrão sa-east-1)")
    p_backup.add_argument(
        "--nuvem-prefixo", default="bussolapdv/", help="pasta lógica dentro do recipiente"
    )
    p_backup.set_defaults(func=cmd_backup)

    p_fech = sub.add_parser("fechamento", help="relatório de fechamento do dia")
    p_fech.add_argument("--banco", default="dados/bussola.db")
    p_fech.add_argument("--data", required=True)
    p_fech.set_defaults(func=cmd_fechamento)

    p_export = sub.add_parser("exportar", help="exporta relatório em Excel (.xlsx) ou PDF")
    p_export.add_argument("--banco", default="dados/bussola.db")
    p_export.add_argument(
        "--tipo",
        default="fechamento",
        choices=[
            "fechamento",
            "vendas",
            "catalogo",
            "auditoria",
            "crediario",
            "clientes",
            "estoque",
            "turno",
        ],
    )
    p_export.add_argument("--formato", default="xlsx", choices=["xlsx", "pdf"])
    p_export.add_argument("--destino", default=None, help="arquivo ou pasta de saída")
    p_export.add_argument("--data", default=None, help="data de negócio (fechamento)")
    p_export.add_argument("--de", default=None, help="início do período (vendas)")
    p_export.add_argument("--ate", default=None, help="fim do período (vendas)")
    p_export.add_argument(
        "--busca", default="", help="filtro de descrição (catálogo, estoque, clientes)"
    )
    p_export.add_argument(
        "--turno", default=None, help="id do turno (padrão: turnos abertos)"
    )
    p_export.add_argument(
        "--incluir-pagos",
        action="store_true",
        dest="incluir_pagos",
        help="inclui títulos já recebidos no crediário",
    )
    p_export.add_argument("--limite", type=int, default=500, help="eventos (auditoria)")
    p_export.add_argument("--login", required=True, help="usuário que assina a exportação")
    p_export.set_defaults(func=cmd_exportar)

    p_imprimir = sub.add_parser(
        "imprimir", help="imprime cupom ou relatório (bobina 58/80 mm ou folha A4)"
    )
    p_imprimir.add_argument("--banco", default="dados/bussola.db")
    p_imprimir.add_argument(
        "--tipo",
        default="cupom",
        choices=[
            "cupom",
            "fechamento",
            "vendas",
            "catalogo",
            "auditoria",
            "crediario",
            "clientes",
            "estoque",
            "turno",
        ],
    )
    p_imprimir.add_argument("--venda", default=None, help="id ou rótulo do cupom (ex.: 1-000012)")
    p_imprimir.add_argument(
        "--papel", default=None, choices=["BOBINA_58", "BOBINA_80", "A4"],
        help="padrão: o papel configurado nos parâmetros",
    )
    p_imprimir.add_argument(
        "--saida", default=None, help="grava .pdf ou .txt em vez de imprimir"
    )
    p_imprimir.add_argument("--data", default=None, help="data de negócio (fechamento)")
    p_imprimir.add_argument("--de", default=None, help="início do período (vendas)")
    p_imprimir.add_argument("--ate", default=None, help="fim do período (vendas)")
    p_imprimir.add_argument("--busca", default="", help="filtro (catálogo, estoque, clientes)")
    p_imprimir.add_argument("--turno", default=None, help="id do turno (padrão: abertos)")
    p_imprimir.add_argument(
        "--incluir-pagos", action="store_true", dest="incluir_pagos",
        help="inclui títulos já recebidos no crediário",
    )
    p_imprimir.add_argument("--limite", type=int, default=500, help="eventos (auditoria)")
    p_imprimir.add_argument("--login", required=True, help="usuário que assina a impressão")
    p_imprimir.set_defaults(func=cmd_imprimir)

    p_ui = sub.add_parser("ui", help="abre a interface desktop")
    p_ui.add_argument("--banco", default="dados/bussola.db")
    p_ui.add_argument(
        "--local",
        action="store_true",
        help="ignora a configuração de caixa remoto desta máquina e abre a base local",
    )
    p_ui.set_defaults(func=cmd_ui)

    p_terminal = sub.add_parser(
        "terminal",
        help="este computador é caixa de um servidor? configura, testa e mostra a fila",
    )
    p_terminal.add_argument(
        "acao",
        nargs="?",
        default="status",
        choices=("status", "configurar", "testar", "local", "pendencias"),
        help="status (padrão), configurar (tela), testar (digital do servidor), "
        "local (volta a usar base própria) ou pendencias (quantas vendas esperam)",
    )
    p_terminal.set_defaults(func=cmd_terminal, banco=None)

    p_api = sub.add_parser(
        "api",
        help="sobe a API HTTP local (127.0.0.1 + token) para integrações e o servidor do multi-caixa",
    )
    p_api.add_argument("--banco", default="dados/bussola.db")
    p_api.add_argument("--token", default="", help="token da API (ou BUSSOLA_API_TOKEN)")
    p_api.add_argument(
        "--host",
        default="127.0.0.1",
        help="endereço de escuta; 127.0.0.1 é o padrão e 0.0.0.0 exige --tls",
    )
    p_api.add_argument("--porta", type=int, default=8765)
    p_api.add_argument(
        "--tls",
        action="store_true",
        help="servir em HTTPS com certificado autoassinado (obrigatório para host de rede)",
    )
    p_api.add_argument(
        "--tls-pasta", default=None, help="pasta do certificado (padrão: <dados>/tls)"
    )
    p_api.add_argument(
        "--terminal", default="CAIXA-01", help="identificador deste terminal (ex.: CAIXA-01)"
    )
    p_api.add_argument(
        "--log-acesso", default=None, help="arquivo JSONL de acessos (padrão: <dados>/logs)"
    )
    p_api.set_defaults(func=cmd_api)

    p_dados = sub.add_parser("dados", help="mostra ou muda a pasta de dados da instalação")
    p_dados.add_argument("--definir", default=None, help="nova pasta de dados (ex.: D:\\PDV)")
    p_dados.add_argument(
        "--mover",
        action="store_true",
        help="copia a base e as subpastas da pasta antiga para a nova (não apaga a antiga)",
    )
    p_dados.add_argument(
        "--origem", default=None, help="pasta antiga a copiar (padrão: pasta padrão do sistema)"
    )
    p_dados.add_argument(
        "--padrao", action="store_true", help="descarta a pasta escolhida e volta ao padrão"
    )
    p_dados.set_defaults(func=cmd_dados)

    p_sim = sub.add_parser(
        "relogio",
        help="mostra fuso e data de negócio (e avisa se falta o pacote tzdata)",
    )
    p_sim.add_argument(
        "--banco",
        default=None,
        help="base a consultar; sem ele só testa o fuso da máquina",
    )
    p_sim.set_defaults(func=lambda args: cmd_simular_dia(args) if args.banco else cmd_relogio(args))

    p_rec = sub.add_parser(
        "recuperar-master",
        help="redefine localmente a senha do Admin Master com auditoria (nunca via rede)",
    )
    p_rec.add_argument("--banco", default="dados/bussola.db")
    p_rec.add_argument("--listar", action="store_true", help="lista os Admin Masters da base")
    p_rec.add_argument(
        "--login", default=None, help="login do Admin Master (opcional se houver apenas um)"
    )
    p_rec.add_argument(
        "--senha",
        default=None,
        help="nova senha (prefira digitar interativamente ou usar BUSSOLA_NOVA_SENHA_MASTER)",
    )
    p_rec.add_argument(
        "--motivo", default=None, help="justificativa gravada na trilha de auditoria"
    )
    p_rec.add_argument(
        "--sem-backup", action="store_true", help="não cria cópia preventiva antes de alterar"
    )
    p_rec.add_argument(
        "--backup-destino", default=None, help="pasta da cópia preventiva (padrão: <dados>/copias)"
    )
    p_rec.set_defaults(func=cmd_recuperar_master)

    p_imp = sub.add_parser(
        "importar-produtos",
        help="pré-visualiza ou importa catálogo de produtos (.csv ou .xlsx)",
    )
    p_imp.add_argument("--banco", default="dados/bussola.db")
    p_imp.add_argument("--arquivo", default=None, help="planilha .csv ou .xlsx a importar")
    p_imp.add_argument(
        "--modelo", default=None, metavar="SAIDA.CSV", help="gera uma planilha modelo CSV e sai"
    )
    p_imp.add_argument("--login", default=None, help="usuário com permissão CADASTRO_PRODUTO")
    p_imp.add_argument(
        "--aplicar",
        action="store_true",
        help="grava as alterações no banco (sem esta flag faz apenas prévia/simulação)",
    )
    p_imp.add_argument(
        "--atualizar",
        action="store_true",
        help="atualiza produtos já cadastrados com o mesmo código",
    )
    p_imp.add_argument(
        "--ignorar-erros",
        action="store_true",
        dest="ignorar_erros",
        help="importa as linhas válidas pulando as linhas com erro",
    )
    p_imp.set_defaults(func=cmd_importar_produtos)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ErroBussola as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        if getattr(exc, "detalhe", None):
            print(f"Detalhe: {exc.detalhe}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\nInterrompido.", file=sys.stderr)
        return 130
    except sqlite3.Error as exc:
        print(f"Erro de banco de dados: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
