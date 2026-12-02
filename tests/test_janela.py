"""Janela principal: abre no padrão MG, troca de tema e modo consulta com a trava."""

import datetime

import pytest
from PySide6.QtWidgets import QApplication

from gestao_rnc import __version__
from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.app import PastaNaoEncontrada, abrir_banco
from gestao_rnc.interface.estilo import aplicar_tema, tema_claro
from gestao_rnc.interface.janela import TITULO, JanelaPrincipal


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio


def test_titulo_e_versao(app, repo, tmp_path):
    janela = JanelaPrincipal(repo, tmp_path)
    assert __version__ in janela.windowTitle()
    assert TITULO == "GESTÃO DE NÃO CONFORMIDADES"
    menu = ["Painel", "RNCs", "Devoluções", "Ações corretivas", "Lições aprendidas",
            "Indicadores", "Lixeira"]
    assert [item.text() for item in janela.itens_menu] == menu
    assert janela.itens_menu[0].isChecked()


def test_menu_lateral_troca_de_pagina(app, repo, tmp_path):
    janela = JanelaPrincipal(repo, tmp_path)
    janela.itens_menu[5].click()
    assert janela.paginas.currentIndex() == 5
    assert janela.itens_menu[5].isChecked() and not janela.itens_menu[0].isChecked()


def test_trocar_tema_e_voltar(app, repo, tmp_path, monkeypatch):
    monkeypatch.setattr("gestao_rnc.interface.janela.gravar_tema", lambda _: None)
    aplicar_tema("escuro")
    janela = JanelaPrincipal(repo, tmp_path)
    janela.trocar_tema()
    assert tema_claro()
    janela.trocar_tema()
    assert not tema_claro()


def test_segunda_janela_fica_em_consulta(app, tmp_path):
    banco = tmp_path / "gestao_rnc.db"
    with Repositorio.abrir(banco) as a, Repositorio.abrir(banco) as b:
        primeira = JanelaPrincipal(a, tmp_path, identidade=("ana", "PC1"))
        segunda = JanelaPrincipal(b, tmp_path, identidade=("beto", "PC2"))
        assert primeira.rotulo_modo.text() == "Modo edição"
        assert segunda.rotulo_modo.text() == "Modo consulta - ana - PC1"
        assert "SOMENTE CONSULTA" in segunda.windowTitle()
        primeira.close()
        segunda.a_cada_sinal()  # ana fechou: beto passa a editar sozinho
        assert segunda.rotulo_modo.text() == "Modo edição"
        segunda.close()


def test_abrir_banco_exige_a_pasta_e_marca_o_lugar_oficial(tmp_path):
    with pytest.raises(PastaNaoEncontrada):
        abrir_banco(tmp_path / "nao_existe")
    repositorio, copia_de = abrir_banco(tmp_path)
    assert copia_de is None
    assert repositorio.data_implantacao() == datetime.date.today()
    repositorio.fechar()
