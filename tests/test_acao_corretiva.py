"""Fase 0.4: regras e banco da ação corretiva (8D). Dados fictícios."""

import datetime

import pytest

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.regras.acao_corretiva import (
    AcaoCorretiva,
    Tarefa,
    conferir,
    motivos_para_abrir,
    pendencias,
    prazo_contencao,
    situacao,
    verificar_eficacia_em,
)
from gestao_rnc.regras.rnc import Rnc

AGORA = datetime.datetime(2026, 11, 25, 9, 30)


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio


def _rnc(repo, dias=0, **mudar):
    dados = dict(numero="", chegada=AGORA - datetime.timedelta(days=dias),
                 cliente="Cliente Alfa", defeito="SUP-01")
    dados.update(mudar)
    return repo.incluir_rnc(Rnc(**dados))


# --- regras ---------------------------------------------------------------------------------

def test_sem_rnc_e_erro_e_o_resto_so_aviso():
    acao = AcaoCorretiva()
    assert conferir(acao) == ["A ação corretiva precisa de pelo menos uma RNC."]
    acao.rnc_ids = [1]
    assert conferir(acao) == []
    assert any("D3" in p for p in pendencias(acao))


def test_custo_negativo_e_erro():
    acao = AcaoCorretiva(rnc_ids=[1], tarefas=[Tarefa("Cobrir as sobras", custo=-5)])
    assert "Ação 1 do D6: custo negativo." in conferir(acao)


def test_prazos_contencao_e_eficacia():
    acao = AcaoCorretiva(rnc_ids=[1], aberta_em=AGORA)
    assert prazo_contencao(acao) == AGORA + datetime.timedelta(hours=24)
    assert verificar_eficacia_em(acao) == datetime.date(2027, 2, 23)
    acao.tarefas = [Tarefa("A", concluida_em=datetime.date(2026, 12, 10))]
    assert verificar_eficacia_em(acao) == datetime.date(2027, 3, 10)


def test_situacao_segue_os_passos():
    acao = AcaoCorretiva(rnc_ids=[1])
    assert situacao(acao) == "D3 — contenção"
    acao.contencao = "Separar o estoque"
    assert situacao(acao) == "D5 — causa raiz"
    acao.causa_ocorrencia = "Plástico rasgado"
    acao.tarefas = [Tarefa("Trocar plástico")]
    assert situacao(acao) == "D6 — ações em andamento"
    acao.tarefas[0].concluida_em = datetime.date(2026, 12, 1)
    assert situacao(acao) == "D8 — verificar eficácia"
    acao.encerrada_em = datetime.date(2027, 3, 1)
    assert situacao(acao) == "Encerrada"


def test_sugere_abrir_com_tres_iguais_ou_reclamacao():
    rncs = [Rnc(numero=str(n), chegada=AGORA - datetime.timedelta(days=10 * n),
                cliente="Cliente Alfa", defeito="SUP-01", id=n) for n in range(1, 4)]
    assert "3 vezes" in motivos_para_abrir(rncs[0], rncs, False)[0]
    assert motivos_para_abrir(rncs[0], rncs, True) == []
    assert motivos_para_abrir(rncs[0], rncs[:2], False) == []
    # maiúsculas/acentos no nome do cliente não separam
    outra = Rnc(numero="9", chegada=AGORA, cliente="cliente ALFA", defeito="SUP-01", id=9)
    assert motivos_para_abrir(outra, rncs[:2] + [outra], False)
    # fora dos 90 dias não conta
    velha = Rnc(numero="8", chegada=AGORA - datetime.timedelta(days=200),
                cliente="Cliente Alfa", defeito="SUP-01", id=8)
    assert motivos_para_abrir(velha, rncs + [velha], False) == []
    reclamacao = Rnc(numero="7", chegada=AGORA, cliente="Beta", detectado_por="Cliente", id=7)
    assert "cliente" in motivos_para_abrir(reclamacao, [reclamacao], False)[0]


# --- banco ----------------------------------------------------------------------------------

def test_grava_e_le_tudo(repo):
    r1, r2 = _rnc(repo), _rnc(repo, dias=5)
    acao = AcaoCorretiva(
        rnc_ids=[r1.id, r2.id], titulo="Oxidação nas sobras", problema="Sobra oxidada",
        equipe=["Ana Teste", "Bruno Teste"], contencao="Inspecionar estoque",
        etapa_ocorrencia="Estoque", etapa_deteccao="Cliente",
        ishikawa={"Meio ambiente": ["Umidade no galpão"], "Material": ["Plástico rasgado"]},
        porques_ocorrencia=["Oxidou", "", "Ficou muito tempo"],
        causa_ocorrencia="Sem FIFO",
        tarefas=[Tarefa("Implantar FIFO", "Corretiva", "Ana Teste",
                        datetime.date(2026, 12, 15), 350.0)],
        padronizar=["procedimento"], lancado_por="teste")
    repo.salvar_acao(acao, agora=AGORA)
    assert acao.numero == "001/26"
    lida = repo.obter_acao(acao.id)
    assert lida.rnc_ids == [r1.id, r2.id]
    assert lida.equipe == ["Ana Teste", "Bruno Teste"]
    assert lida.ishikawa == {"Material": ["Plástico rasgado"],
                             "Meio ambiente": ["Umidade no galpão"]}
    assert lida.porques_ocorrencia == ["Oxidou", "", "Ficou muito tempo"]
    assert lida.tarefas[0].custo == 350.0 and lida.tarefas[0].prazo == datetime.date(2026, 12, 15)
    assert lida.padronizar == ["procedimento"]
    assert repo.acoes_da_rnc() == {r1.id: [(acao.id, "001/26")], r2.id: [(acao.id, "001/26")]}
    assert repo.nomes_pessoas() == ["Ana Teste", "Bruno Teste"]
    assert repo.proximo_ac(2026) == "002/26"


def test_alterar_regrava_listas(repo):
    r1 = _rnc(repo)
    acao = repo.salvar_acao(AcaoCorretiva(rnc_ids=[r1.id], equipe=["A", "B"]), agora=AGORA)
    acao.equipe = ["C"]
    repo.salvar_acao(acao)
    assert repo.obter_acao(acao.id).equipe == ["C"]


def test_lixeira_da_acao(repo):
    r1 = _rnc(repo)
    acao = repo.salvar_acao(AcaoCorretiva(rnc_ids=[r1.id]), agora=AGORA)
    repo.excluir_acao(acao.id, "teste")
    assert repo.listar_acoes() == [] and repo.acoes_da_rnc() == {}
    assert len(repo.listar_acoes(lixeira=True)) == 1
    repo.restaurar_acao(acao.id)
    assert len(repo.listar_acoes()) == 1
    repo.excluir_acao(acao.id, "teste")
    repo.excluir_acao_permanente(acao.id)
    assert repo.obter_acao(acao.id) is None


def test_sem_rnc_nao_grava(repo):
    with pytest.raises(ErroDeValidacao):
        repo.salvar_acao(AcaoCorretiva())


def test_modo_consulta_recusa(repo):
    r1 = _rnc(repo)
    repo.modo_consulta = True
    with pytest.raises(ErroDeValidacao):
        repo.salvar_acao(AcaoCorretiva(rnc_ids=[r1.id]))


def test_dinheiro_com_centavos():
    from gestao_rnc.regras.acao_corretiva import custo_total, reais_do_texto, reais_para_tela
    assert reais_para_tela(1350) == "1.350,00"
    assert reais_para_tela(350.5, com_rs=True) == "R$ 350,50"
    assert reais_do_texto("R$ 1.350,00") == 1350.0
    assert reais_do_texto("") is None
    with pytest.raises(ValueError):
        reais_do_texto("abc")
    acao = AcaoCorretiva(tarefas=[Tarefa("a", custo=100), Tarefa("b"), Tarefa("c", custo=250.5)])
    assert custo_total(acao) == 350.5


def test_reincidencia_conta_o_problema_e_nao_cada_rnc():
    """5 oxidações da mesma cliente em 90 dias = 1 problema repetido; com ação, 0."""
    import datetime as dt

    from gestao_rnc.regras.acao_corretiva import reincidencias_sem_acao
    from gestao_rnc.regras.rnc import Rnc

    rncs = [Rnc(id=i, numero=f"{i:03d}/26", cliente="Metalúrgica Vale Azul",
                defeito="SUP-01", chegada=dt.date(2026, 11, i))
            for i in range(1, 6)]
    assert reincidencias_sem_acao(rncs, set()) == 1
    assert reincidencias_sem_acao(rncs, {1, 2, 3, 4, 5}) == 0
