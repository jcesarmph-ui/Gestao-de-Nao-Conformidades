"""Fase 0.5: regras e banco das lições aprendidas. Dados fictícios."""

import datetime

import pytest

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.regras.acao_corretiva import AcaoCorretiva, Tarefa
from gestao_rnc.regras.licao import Licao, conferir, da_acao, pendencias
from gestao_rnc.regras.rnc import Rnc

AGORA = datetime.datetime(2026, 11, 25, 9, 30)


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio


def test_so_o_titulo_e_obrigatorio():
    assert conferir(Licao()) == ["Falta o título da lição."]
    assert conferir(Licao(titulo="X")) == []
    assert len(pendencias(Licao(titulo="X"))) == 2


def test_licao_vem_preenchida_da_acao():
    acao = AcaoCorretiva(rnc_ids=[1], titulo="Oxidação nas sobras", problema="Voltou oxidada",
                         causa_ocorrencia="Sem FIFO", causa_deteccao="Sem inspeção",
                         tarefas=[Tarefa("Implantar FIFO")], padronizar_texto="Nova IT", id=7)
    licao = da_acao(acao, "SUP-01", "ana", datetime.date(2026, 12, 1))
    assert licao.titulo == "Oxidação nas sobras" and licao.acao_id == 7
    assert licao.causa == "Sem FIFO\nSem inspeção"
    assert licao.o_que_mudou == "• Implantar FIFO\n• Nova IT"
    assert licao.defeito == "SUP-01"


def test_grava_filtra_por_defeito_e_lixeira(repo):
    repo.salvar_licao(Licao(titulo="Oxidação", defeito="SUP-01", aprendizado="FIFO"),
                      agora=AGORA)
    outra = repo.salvar_licao(Licao(titulo="Espessura", defeito="DIM-01"), agora=AGORA)
    assert [li.titulo for li in repo.listar_licoes(defeito="SUP-01")] == ["Oxidação"]
    assert len(repo.listar_licoes()) == 2
    repo.excluir_licao(outra.id, "teste")
    assert len(repo.listar_licoes()) == 1
    assert repo.listar_licoes(lixeira=True)[0].excluida_por == "teste"
    repo.restaurar_licao(outra.id)
    assert len(repo.listar_licoes()) == 2
    repo.excluir_licao(outra.id, "teste")
    repo.excluir_licao_permanente(outra.id)
    assert repo.obter_licao(outra.id) is None


def test_ligada_a_acao(repo):
    rnc = repo.incluir_rnc(Rnc(numero="", chegada=AGORA, cliente="Cliente Alfa"))
    acao = repo.salvar_acao(AcaoCorretiva(rnc_ids=[rnc.id]), agora=AGORA)
    licao = repo.salvar_licao(Licao(titulo="A", acao_id=acao.id), agora=AGORA)
    assert [li.id for li in repo.licoes_da_acao(acao.id)] == [licao.id]
    licao.titulo = "B"
    repo.salvar_licao(licao)
    assert repo.obter_licao(licao.id).titulo == "B"


def test_sem_titulo_nao_grava(repo):
    with pytest.raises(ErroDeValidacao):
        repo.salvar_licao(Licao())
