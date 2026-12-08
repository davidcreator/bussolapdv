"""Recuperação local e auditada de acesso do Admin Master (pendência P11).

Este módulo vive **fora** de ``ServicoUsuarios`` de propósito: o executor remoto
da API HTTP (``infra/api/executor.py``, ADR-036) expõe ``ServicoUsuarios`` para
terminais em rede, mas a recuperação de senha do proprietário da instalação
**nunca** pode ser disparada pela rede — exige acesso físico/local ao arquivo
``pdv.db`` via linha de comando (``bussola recuperar-master``).

Toda recuperação:
1. exige justificativa (``motivo``);
2. valida a nova senha com a mesma política Argon2id do domínio;
3. desbloqueia tentativas falhas e reativa o Admin Master caso esteja inativo;
4. registra evento ``MASTER_RECUPERADO`` na trilha append-only (origem ``CLI_LOCAL``);
5. opcionalmente grava uma cópia de segurança verificada antes da alteração.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ..dominio.auditoria import AcaoAuditoria, EventoAuditoria
from ..dominio.erros import ErroValidacao
from ..dominio.seguranca import gerar_hash, validar_senha
from .backup import ServicoBackup
from .contexto import Contexto

#: Tamanho mínimo de justificativa para evitar registros vazios ("ok", "x").
MIN_CARACTERES_MOTIVO = 5


@dataclass(frozen=True, slots=True)
class MasterInfo:
    id: str
    login: str
    nome: str
    ativo: bool
    bloqueado: bool
    tentativas_falhas: int


@dataclass(frozen=True, slots=True)
class ResultadoRecuperacaoMaster:
    usuario_id: str
    login: str
    nome: str
    estava_ativo: bool
    estava_bloqueado: bool
    motivo: str
    copia_seguranca: Path | None = None


def listar_masters(contexto: Contexto) -> list[MasterInfo]:
    """Lista todas as contas ``ADMIN_MASTER`` presentes na base local."""
    linhas = contexto.conexao.execute(
        """SELECT id, login, nome, ativo, tentativas_falhas, bloqueado_ate
             FROM usuarios
            WHERE perfil = 'ADMIN_MASTER'
         ORDER BY ativo DESC, login"""
    ).fetchall()
    return [
        MasterInfo(
            id=str(linha["id"]),
            login=str(linha["login"]),
            nome=str(linha["nome"]),
            ativo=bool(linha["ativo"]),
            bloqueado=linha["bloqueado_ate"] is not None,
            tentativas_falhas=int(linha["tentativas_falhas"]),
        )
        for linha in linhas
    ]


def recuperar_admin_master(
    contexto: Contexto,
    *,
    login: str,
    nova_senha: str,
    motivo: str,
    pasta_backup: Path | None = None,
) -> ResultadoRecuperacaoMaster:
    """Redefine a senha, desbloqueia e reativa um ``ADMIN_MASTER`` com auditoria."""
    login_limpo = str(login or "").strip()
    if not login_limpo:
        raise ErroValidacao("Informe o login do Admin Master a recuperar.")
    motivo_limpo = " ".join(str(motivo or "").split())
    if len(motivo_limpo) < MIN_CARACTERES_MOTIVO:
        raise ErroValidacao(
            f"Informe um motivo descritivo (mínimo {MIN_CARACTERES_MOTIVO} caracteres) "
            "para registro na trilha de auditoria."
        )
    validar_senha(nova_senha)

    usuario = contexto.usuarios.por_login(login_limpo)
    if not usuario.eh_master:
        raise ErroValidacao(
            f"O usuário {usuario.login!r} tem perfil {usuario.perfil.rotulo}. "
            "A recuperação local é exclusiva para Admin Master; redefina outros perfis "
            "em Administração → Usuários."
        )

    copia: Path | None = None
    if pasta_backup is not None:
        copia_criada = ServicoBackup(contexto).criar(
            rotulo="antes-recuperar-master",
            destino=pasta_backup,
        )
        copia = copia_criada.arquivo

    estava_ativo = usuario.ativo
    estava_bloqueado = usuario.bloqueado_ate is not None
    tentativas_antes = usuario.tentativas_falhas
    agora = contexto.agora()
    novo_hash = gerar_hash(nova_senha)

    with contexto.em_transacao():
        contexto.usuarios.atualizar_hash(usuario.id, novo_hash)
        if not estava_ativo:
            contexto.usuarios.definir_ativo(usuario.id, True)
        contexto.auditoria.registrar(
            EventoAuditoria(
                acao=AcaoAuditoria.MASTER_RECUPERADO,
                criado_em_utc=agora,
                data_negocio=contexto.relogio.data_negocio(),
                ator_id=usuario.id,
                entidade="usuario",
                entidade_id=usuario.id,
                antes={
                    "login": usuario.login,
                    "ativo": estava_ativo,
                    "bloqueado": estava_bloqueado,
                    "tentativas_falhas": tentativas_antes,
                },
                depois={
                    "login": usuario.login,
                    "ativo": True,
                    "bloqueado": False,
                    "tentativas_falhas": 0,
                    "senha_redefinida": True,
                    "copia_preventiva": copia.name if copia else None,
                },
                motivo=motivo_limpo,
                origem="CLI_LOCAL",
            )
        )

    return ResultadoRecuperacaoMaster(
        usuario_id=usuario.id,
        login=usuario.login,
        nome=usuario.nome,
        estava_ativo=estava_ativo,
        estava_bloqueado=estava_bloqueado,
        motivo=motivo_limpo,
        copia_seguranca=copia,
    )


__all__ = [
    "MIN_CARACTERES_MOTIVO",
    "MasterInfo",
    "ResultadoRecuperacaoMaster",
    "listar_masters",
    "recuperar_admin_master",
]
