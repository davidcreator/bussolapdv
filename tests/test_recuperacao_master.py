"""Testes da recuperação local e auditada de Admin Master (pendência P11)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from bussola_pdv.aplicacao.autenticacao import ServicoAutenticacao
from bussola_pdv.aplicacao.backup import inspecionar
from bussola_pdv.aplicacao.contexto import Contexto
from bussola_pdv.aplicacao.recuperacao import listar_masters, recuperar_admin_master
from bussola_pdv.cli import main as cli_main
from bussola_pdv.dominio.auditoria import AcaoAuditoria
from bussola_pdv.dominio.erros import CredenciaisInvalidas, ErroNaoEncontrado, ErroValidacao
from bussola_pdv.dominio.relogio import RelogioFixo
from bussola_pdv.infra.api import executor as api_executor


class TestRecuperacaoAdminMaster:
    def test_lista_masters_com_estado(self, cenario) -> None:
        masters = listar_masters(cenario.ctx)
        assert len(masters) == 1
        assert masters[0].login == cenario.master.login
        assert masters[0].ativo is True
        assert masters[0].bloqueado is False

    def test_redefine_senha_autentica_e_audita_com_cadeia_integra(self, cenario) -> None:
        resultado = recuperar_admin_master(
            cenario.ctx,
            login=cenario.master.login,
            nova_senha="NovaSenha!Master2026",
            motivo="Esquecimento confirmado presencialmente pela diretoria",
        )
        assert resultado.login == cenario.master.login
        assert resultado.estava_ativo is True
        assert resultado.estava_bloqueado is False
        assert resultado.copia_seguranca is None

        auth = ServicoAutenticacao(cenario.ctx)
        with pytest.raises(CredenciaisInvalidas):
            auth.entrar(cenario.master.login, "senha-de-teste")
        sessao = auth.entrar(cenario.master.login, "NovaSenha!Master2026")
        assert sessao.usuario.id == cenario.master.id

        eventos = cenario.ctx.auditoria.listar(acao=AcaoAuditoria.MASTER_RECUPERADO)
        assert len(eventos) == 1
        ev = eventos[0]
        assert ev.origem == "CLI_LOCAL"
        assert ev.entidade_id == cenario.master.id
        assert "diretoria" in ev.motivo
        assert ev.depois["senha_redefinida"] is True
        assert cenario.ctx.auditoria.verificar().integro is True

    def test_desbloqueia_e_reativa_master_travado(self, cenario) -> None:
        futuro = (cenario.ctx.agora() + timedelta(hours=2)).isoformat()
        with cenario.ctx.em_transacao():
            cenario.ctx.conexao.execute(
                "UPDATE usuarios SET ativo = 0, tentativas_falhas = 7, bloqueado_ate = ? WHERE id = ?",
                (futuro, cenario.master.id),
            )

        antes = listar_masters(cenario.ctx)[0]
        assert antes.ativo is False
        assert antes.bloqueado is True
        assert antes.tentativas_falhas == 7

        resultado = recuperar_admin_master(
            cenario.ctx,
            login=cenario.master.login,
            nova_senha="Desbloqueio!Seguro2026",
            motivo="Conta master bloqueada após troca de equipe",
        )
        assert resultado.estava_ativo is False
        assert resultado.estava_bloqueado is True

        depois = cenario.ctx.usuarios.por_id(cenario.master.id)
        assert depois.ativo is True
        assert depois.tentativas_falhas == 0
        assert depois.bloqueado_ate is None

    def test_cria_backup_preventivo_verificado_quando_informado(self, cenario, tmp_path) -> None:
        pasta = tmp_path / "copias_rec"
        resultado = recuperar_admin_master(
            cenario.ctx,
            login=cenario.master.login,
            nova_senha="Backup!Antes2026",
            motivo="Recuperação com cópia preventiva obrigatória",
            pasta_backup=pasta,
        )
        assert resultado.copia_seguranca is not None
        assert resultado.copia_seguranca.is_file()
        info = inspecionar(resultado.copia_seguranca)
        assert info.integro is True

    def test_recusa_perfil_nao_master(self, cenario) -> None:
        for usuario in (cenario.admin, cenario.gerente, cenario.operador):
            with pytest.raises(ErroValidacao, match="exclusiva para Admin Master"):
                recuperar_admin_master(
                    cenario.ctx,
                    login=usuario.login,
                    nova_senha="Senha!Valida2026",
                    motivo="Tentativa indevida em conta comum",
                )

    def test_exige_motivo_e_politica_de_senha_e_usuario_existente(self, cenario) -> None:
        with pytest.raises(ErroValidacao, match="motivo"):
            recuperar_admin_master(
                cenario.ctx,
                login=cenario.master.login,
                nova_senha="Senha!Valida2026",
                motivo="ok",
            )
        with pytest.raises(ErroValidacao):
            recuperar_admin_master(
                cenario.ctx,
                login=cenario.master.login,
                nova_senha="123",
                motivo="Motivo longo o suficiente",
            )
        with pytest.raises(ErroNaoEncontrado):
            recuperar_admin_master(
                cenario.ctx,
                login="naoexiste",
                nova_senha="Senha!Valida2026",
                motivo="Motivo longo o suficiente",
            )

    def test_nao_fica_exposto_no_executor_remoto_http(self) -> None:
        """Recuperação de master jamais pode ser acessível via API/rede (ADR-036)."""
        from bussola_pdv.aplicacao.usuarios import ServicoUsuarios

        assert not hasattr(ServicoUsuarios, "recuperar_admin_master")
        assert not hasattr(ServicoUsuarios, "recuperar_master")
        from pathlib import Path

        assert api_executor.__file__ is not None
        fonte_executor = Path(api_executor.__file__).read_text(encoding="utf-8")
        assert "recuperar_admin_master" not in fonte_executor
        assert "aplicacao.recuperacao" not in fonte_executor


class TestRecuperacaoCLI:
    def test_cli_listar_e_recuperar_via_env(self, tmp_path, capsys, monkeypatch) -> None:
        banco = tmp_path / "loja.db"
        assert (
            cli_main(
                [
                    "init",
                    "--banco",
                    str(banco),
                    "--admin-login",
                    "dono",
                    "--admin-nome",
                    "Dono da Loja",
                    "--senha",
                    "SenhaInicial#2026",
                ]
            )
            == 0
        )
        capsys.readouterr()

        assert cli_main(["recuperar-master", "--banco", str(banco), "--listar"]) == 0
        saida_lista = capsys.readouterr().out
        assert "dono" in saida_lista
        assert "ativo" in saida_lista

        monkeypatch.setenv("BUSSOLA_NOVA_SENHA_MASTER", "NovaSenhaCli#2026")
        codigo = cli_main(
            [
                "recuperar-master",
                "--banco",
                str(banco),
                "--motivo",
                "Reset local após troca de responsável",
                "--backup-destino",
                str(tmp_path / "copias"),
            ]
        )
        assert codigo == 0
        saida = capsys.readouterr().out
        assert "Admin Master recuperado: dono" in saida
        assert "Cópia preventiva:" in saida

        with Contexto.abrir(
            banco, relogio=RelogioFixo(datetime(2026, 12, 7, 12, 0, tzinfo=UTC))
        ) as ctx:
            auth = ServicoAutenticacao(ctx)
            assert auth.entrar("dono", "NovaSenhaCli#2026").usuario.login == "dono"
            assert ctx.auditoria.verificar().integro is True
