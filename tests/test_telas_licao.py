"""Fase 0.5: lições aprendidas na tela (modo offscreen). Dados fictícios."""

import datetime

import pytest
from PySide6.QtWidgets import QApplication

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.janela import JanelaPrincipal
from gestao_rnc.interface.janela_acao import JanelaAcao
from gestao_rnc.interface.janela_licao import JanelaLicao, JanelaLicoesDoDefeito
from gestao_rnc.interface.janela_rnc import JanelaRnc
from gestao_rnc.regras.acao_corretiva import AcaoCorretiva, Tarefa
from gestao_rnc.regras.licao import Licao
from gestao_rnc.regras.rnc import Rnc

AGORA = datetime.datetime(2026, 11, 25, 9, 30)


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio


def _rnc(repo, **mudar):
    dados = dict(numero="", chegada=AGORA, cliente="Cliente Alfa", defeito="SUP-01")
    dados.update(mudar)
    return repo.incluir_rnc(Rnc(**dados))


def test_nova_licao_pela_tela(app, repo):
    ficha = JanelaLicao(repo)
    assert not ficha.salvar()
    assert "título" in ficha.erros.text()
    ficha.campo_titulo.setText("Sobras oxidam sem FIFO")
    assert "o que aprendemos" in ficha.pendentes.text()
    ficha.campo_defeito.setCurrentIndex(ficha.campo_defeito.findData("SUP-01"))
    ficha.campo_aprendizado.setPlainText("Inspecionar sobra parada antes de vender.")
    assert ficha.pendentes.isHidden()
    assert ficha.salvar()
    assert repo.listar_licoes(defeito="SUP-01")[0].titulo == "Sobras oxidam sem FIFO"


def test_licao_pela_acao_vem_preenchida(app, repo, monkeypatch):
    rnc = _rnc(repo)
    acao = repo.salvar_acao(AcaoCorretiva(
        rnc_ids=[rnc.id], titulo="Oxidação nas sobras", problema="Voltou oxidada",
        causa_ocorrencia="Sem FIFO", tarefas=[Tarefa("Implantar FIFO")]), agora=AGORA)
    ficha = JanelaAcao(repo, acao)
    assert ficha.botao_licao.text() == "Registrar lição aprendida"
    monkeypatch.setattr(JanelaLicao, "exec", lambda self: self.salvar())
    ficha.abrir_licao()
    licao = ficha.ultima_licao.licao
    assert licao.titulo == "Oxidação nas sobras" and licao.defeito == "SUP-01"
    assert licao.causa == "Sem FIFO" and "Implantar FIFO" in licao.o_que_mudou
    assert ficha.botao_licao.text() == "Abrir lição aprendida"


def test_rnc_mostra_licoes_do_defeito(app, repo, monkeypatch):
    repo.salvar_licao(Licao(titulo="Sobras oxidam", defeito="SUP-01",
                            aprendizado="Inspecionar antes"), agora=AGORA)
    ficha = JanelaRnc(repo, agora=AGORA)
    assert ficha.botao_licoes.isHidden()
    ficha.campo_defeito.setCurrentIndex(ficha.campo_defeito.findData("SUP-01"))
    assert not ficha.botao_licoes.isHidden()
    assert "1 lição aprendida" in ficha.botao_licoes.text()
    monkeypatch.setattr(JanelaLicoesDoDefeito, "exec", lambda self: 0)
    ficha.ver_licoes()
    assert "Inspecionar antes" in ficha.ultimas_licoes.texto.toPlainText()


def test_pagina_e_lixeira(app, repo, tmp_path):
    licao = repo.salvar_licao(Licao(titulo="Espessura fora", defeito="DIM-01",
                                    aprendizado="Medir 3 pontos"), agora=AGORA)
    janela = JanelaPrincipal(repo, tmp_path)
    pagina = janela.pagina_licoes
    assert pagina.tabela.rowCount() == 1
    pagina.pesquisa.setText("3 pontos")
    assert pagina.tabela.rowCount() == 1
    pagina.pesquisa.setText("nada disso")
    assert pagina.tabela.rowCount() == 0
    repo.excluir_licao(licao.id, "teste")
    janela.atualizar_dados()
    lixeira = janela.pagina_lixeira
    assert lixeira.tabela.item(0, 0).text() == "Lição aprendida"
    lixeira.tabela.selectRow(0)
    lixeira.restaurar()
    assert len(repo.listar_licoes()) == 1
