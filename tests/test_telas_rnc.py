"""Fase 0.2: ficha da RNC, lista com pesquisa e Lixeira na tela (modo offscreen)."""

import datetime

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.janela import JanelaPrincipal
from gestao_rnc.interface.janela_rnc import JanelaRnc
from gestao_rnc.regras.rnc import Rnc

AGORA = datetime.datetime(2026, 11, 25, 9, 30)


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        repositorio.definir_numero_inicial("128/26")
        yield repositorio


def _gravar(repo, cliente="Cliente Alfa", defeito="SUP-01"):
    return repo.incluir_rnc(Rnc(numero="", chegada=AGORA, cliente=cliente, defeito=defeito))


def test_ficha_nova_ja_vem_com_o_numero_e_a_hora(app, repo):
    ficha = JanelaRnc(repo, agora=AGORA)
    assert ficha.campo_numero.text() == "128/26"
    assert ficha.campo_chegada.text() == "25/11/2026 09:30"
    assert "defeito" in ficha.pendentes.text()  # aviso amarelo, não erro
    assert ficha.rotulo_prazo.text() == "até 25/11 14:30"
    ficha.campo_parado.setChecked(True)
    assert ficha.rotulo_prazo.text() == "até 25/11 11:30"


def test_salvar_so_com_data_e_cliente(app, repo, monkeypatch):
    _gravar(repo)  # "Cliente Alfa" já existe: sem pergunta de nome novo
    ficha = JanelaRnc(repo, agora=AGORA)
    ficha.campo_cliente.setText("cliente alfa")
    ficha.campo_quantidade.setText("1.500")
    ficha.campo_chegada.setText("01/01/2026 08:00")  # prazo já passou: marcar vale igual
    ficha.campo_no_prazo.setChecked(True)
    assert ficha.salvar()
    salva = repo.obter_rnc(ficha.rnc.id)
    assert salva.numero == "129/26" and salva.quantidade_kg == 1500
    assert salva.avaliado_no_prazo


def test_erros_em_vermelho_sem_salvar(app, repo):
    ficha = JanelaRnc(repo, agora=AGORA)
    ficha.campo_chegada.setText("31/02/2026")
    ficha.campo_quantidade.setText("abc")
    assert not ficha.salvar()
    texto = ficha.erros.text()
    assert "Data da chegada inválida" in texto
    assert "Quantidade: digite só números" in texto
    assert "Falta o cliente" in texto
    assert "Falta a data" not in texto
    assert repo.listar_rncs() == []


def test_nome_novo_avisa_e_pergunta(app, repo, monkeypatch):
    _gravar(repo, "Cliente Alfa")
    ficha = JanelaRnc(repo, agora=AGORA)
    ficha.campo_cliente.setText("Cliente Alfa Ltda")
    assert "Parece com: Cliente Alfa" in ficha.aviso_cliente.text()
    monkeypatch.setattr(ficha, "pergunta_nome_novo", lambda _nome: False)
    assert not ficha.salvar()  # voltou para escolher da lista
    monkeypatch.setattr(ficha, "pergunta_nome_novo", lambda _nome: True)
    assert ficha.salvar()
    assert "Cliente Alfa Ltda" in repo.nomes_usados()


def test_sugestoes_sem_acento_nem_maiuscula(app, repo):
    _gravar(repo, "Fornecedor Gama")
    _gravar(repo, "Cliente Ômega")
    ficha = JanelaRnc(repo, agora=AGORA)
    ficha.campo_cliente.setText("omeg")
    assert ficha.campo_cliente.filtradas() == ["Cliente Ômega"]


def test_modo_consulta_trava_a_ficha(app, repo):
    feita = _gravar(repo)
    repo.modo_consulta = True
    ficha = JanelaRnc(repo, repo.obter_rnc(feita.id))
    assert ficha.campo_cliente.isReadOnly()
    assert not ficha.campo_defeito.isEnabled()
    assert ficha.botao_salvar.isHidden() and ficha.botao_excluir.isHidden()
    assert not ficha.salvar()


def test_lista_pesquisa_painel_e_lixeira(app, repo, tmp_path, monkeypatch):
    _gravar(repo, "Cliente Alfa", "SUP-01")
    _gravar(repo, "Fornecedor Gama", "DIM-01")
    janela = JanelaPrincipal(repo, tmp_path)
    lista = janela.pagina_rncs
    assert lista.tabela.rowCount() == 2
    assert janela.valores_painel["RNCs abertas"].text() == "2"
    lista.pesquisa.setText("espessura")
    assert lista.tabela.rowCount() == 1 and lista.contagem.text() == "1 de 2"
    lista.pesquisa.clear()

    # Mandar para a Lixeira pela ficha e restaurar pela página da Lixeira.
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.Yes)
    ficha = JanelaRnc(repo, lista.rncs[0])
    ficha.excluir()
    janela.atualizar_dados()
    assert janela.valores_painel["RNCs abertas"].text() == "1"
    lixeira = janela.pagina_lixeira
    assert lixeira.tabela.rowCount() == 1
    lixeira.tabela.selectRow(0)
    lixeira.restaurar()
    assert janela.valores_painel["RNCs abertas"].text() == "2"


def test_consulta_esconde_nova_rnc(app, tmp_path):
    banco = tmp_path / "gestao_rnc.db"
    with Repositorio.abrir(banco) as a, Repositorio.abrir(banco) as b:
        primeira = JanelaPrincipal(a, tmp_path, identidade=("ana", "PC1"))
        segunda = JanelaPrincipal(b, tmp_path, identidade=("beto", "PC2"))
        assert not primeira.pagina_rncs.botao_nova.isHidden()
        assert segunda.pagina_rncs.botao_nova.isHidden()
        assert segunda.pagina_lixeira.botao_restaurar.isHidden()
        primeira.close()
        segunda.close()
