"""Banco: criação, backup diário, lugar oficial e trava de edição (uso em rede)."""

import datetime
import sqlite3

import pytest

from gestao_rnc.dados.backup import fazer_backup_diario
from gestao_rnc.dados.esquema import VERSAO_ESQUEMA, versao
from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio

AGORA = datetime.datetime(2026, 11, 24, 10, 0)


@pytest.fixture
def banco(tmp_path):
    return tmp_path / "gestao_rnc.db"


def test_cria_banco_no_modo_de_rede(banco):
    with Repositorio.abrir(banco) as repo:
        assert versao(repo._conexao) == VERSAO_ESQUEMA
        assert repo._conexao.execute("PRAGMA journal_mode").fetchone()[0] == "delete"


def test_backup_uma_vez_por_dia_e_guarda_as_ultimas(banco):
    Repositorio.abrir(banco).fechar()
    for dia in range(1, 6):
        fazer_backup_diario(banco, datetime.date(2026, 11, dia), manter=3)
    assert fazer_backup_diario(banco, datetime.date(2026, 11, 5), manter=3) is None
    copias = sorted(p.name for p in (banco.parent / "backup").iterdir())
    assert copias == [f"gestao_rnc_2026-11-0{d}.db" for d in (3, 4, 5)]
    conexao = sqlite3.connect(banco.parent / "backup" / copias[-1])
    assert conexao.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    conexao.close()


def test_implantacao_gravada_so_da_primeira_vez(banco):
    with Repositorio.abrir(banco) as repo:
        repo.marcar_implantacao(datetime.date(2026, 11, 24))
        repo.marcar_implantacao(datetime.date(2027, 1, 1))
        assert repo.data_implantacao() == datetime.date(2026, 11, 24)


def test_primeiro_edita_segundo_consulta(banco):
    with Repositorio.abrir(banco) as a, Repositorio.abrir(banco) as b:
        assert a.tentar_editar("ana", "PC1", AGORA) is None
        dono = b.tentar_editar("beto", "PC2", AGORA)
        assert (dono.usuario, dono.computador) == ("ana", "PC1")
        assert b.modo_consulta and not a.modo_consulta


def test_gravacao_recusada_no_modo_consulta(banco):
    with Repositorio.abrir(banco) as a, Repositorio.abrir(banco) as b:
        a.tentar_editar("ana", "PC1", AGORA)
        b.tentar_editar("beto", "PC2", AGORA)
        with pytest.raises(ErroDeValidacao):
            b.marcar_banco_de_teste()
        assert not b.banco_de_teste()


def test_trava_esquecida_vence_e_ao_fechar_libera(banco):
    with Repositorio.abrir(banco) as a, Repositorio.abrir(banco) as b:
        a.tentar_editar("ana", "PC1", AGORA)
        assert b.tentar_editar("beto", "PC2", AGORA + datetime.timedelta(minutes=11)) is None
        assert not a.dar_sinal(AGORA)  # ana perdeu: vira consulta
        assert a.modo_consulta
        b.liberar_trava()
        assert b.obter_trava() is None


def test_pedido_de_edicao(banco):
    with Repositorio.abrir(banco) as a, Repositorio.abrir(banco) as b:
        a.tentar_editar("ana", "PC1", AGORA)
        b.tentar_editar("beto", "PC2", AGORA)
        assert b.pedir_edicao("beto", "PC2", AGORA)
        assert a.obter_trava().pedido_usuario == "beto"
        a.recusar_pedido()
        assert a.obter_trava().pedido_usuario is None
