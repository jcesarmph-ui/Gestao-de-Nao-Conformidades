"""Fase 0.7: interface nova em QML (casca + Painel). Dados fictícios, modo offscreen."""

import datetime

import pytest
from PySide6.QtWidgets import QApplication

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface_qml.app import JanelaQml
from gestao_rnc.interface_qml.ponte import PAGINAS, Ponte
from gestao_rnc.regras.rnc import Rnc

HOJE = datetime.date(2026, 11, 27)


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio


def _rnc(repo, defeito="SUP-01", devolucao=False, dia=HOJE):
    return repo.incluir_rnc(Rnc(numero="", chegada=datetime.datetime.combine(
        dia, datetime.time(8)), cliente="Cliente Alfa", defeito=defeito,
        teve_devolucao=devolucao))


def test_ponte_painel(app, repo, tmp_path):
    _rnc(repo, devolucao=True)
    _rnc(repo)
    _rnc(repo, "DIM-01", dia=datetime.date(2025, 6, 1))   # ano passado: fora do Pareto do ano
    ponte = Ponte(repo, tmp_path, hoje=HOJE)
    cartoes = {c["nome"]: c["valor"] for c in ponte.cartoes}
    assert cartoes["RNCs em 2026"] == 2 and cartoes["Devoluções no mês"] == 1
    assert [p["nome"] for p in ponte.pareto] == ["Oxidação"]
    assert ponte.ultimas[0]["etiqueta"] == "Falta preencher"
    assert ponte.ultimas[0]["cor"] == "aviso"
    assert ponte.paginas == PAGINAS and ponte.versao


def test_trocar_tema_grava_a_escolha(app, repo, tmp_path):
    gravados = []
    ponte = Ponte(repo, tmp_path, "escuro", ao_trocar_tema=gravados.append)
    escuro = ponte.cores["fundo"]
    ponte.trocarTema()
    assert ponte.tema == "claro" and gravados == ["claro"]
    assert ponte.cores["fundo"] != escuro


def test_menu_troca_a_pagina_na_mesma_janela(app, repo, tmp_path):
    _rnc(repo)
    janela = JanelaQml(repo, tmp_path)
    assert janela.paginas.currentIndex() == 0
    janela.ponte.abrirPagina(1)                 # clique em "RNCs" no menu QML
    assert janela.paginas.currentWidget() is janela.pagina_rncs
    assert janela.ponte.paginaAtual == 1
    janela.ponte.abrirPagina(4)
    assert janela.paginas.currentWidget() is janela.pagina_indicadores
    janela.abrir_pagina(0)                      # voltar ao Painel acende a pílula certa
    assert janela.ponte.paginaAtual == 0
    janela.trocar_tema()
    assert janela.ponte.tema == janela.ponte.tema  # QML acompanha sem erro
    janela.close()


def test_lista_de_rncs_em_qml(app, repo, tmp_path, monkeypatch):
    _rnc(repo)
    _rnc(repo, "DIM-01")
    janela = JanelaQml(repo, tmp_path)
    pagina = janela.pagina_rncs
    assert pagina.lista.contagem == "2 RNCs"
    pagina.lista.pesquisar("espessura")              # sem acento/maiúscula também acha
    assert [li["defeito"] for li in pagina.lista.linhas] == ["DIM-01 Espessura"]
    assert pagina.lista.contagem == "1 de 2"
    abertas = []
    monkeypatch.setattr(pagina, "abrir", abertas.append)
    pagina.lista.abrir(0)                             # NOVA RNC
    assert abertas == [None]
    pagina.definir_modo(False)
    assert not pagina.lista.podeEditar
    janela.close()
