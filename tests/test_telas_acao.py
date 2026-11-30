"""Fase 0.4: ficha da ação corretiva, botão na RNC, lista, Lixeira e painel (modo offscreen)."""

import datetime

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QTableWidgetItem

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.janela import JanelaPrincipal
from gestao_rnc.interface.janela_acao import JanelaAcao
from gestao_rnc.interface.janela_rnc import JanelaRnc
from gestao_rnc.regras.acao_corretiva import AcaoCorretiva, Tarefa
from gestao_rnc.regras.rnc import Rnc

AGORA = datetime.datetime(2026, 11, 25, 9, 30)


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio


def _rnc(repo, dias=0, **mudar):
    dados = dict(numero="", chegada=AGORA - datetime.timedelta(days=dias),
                 cliente="Cliente Alfa", defeito="SUP-01", descricao="Chapa oxidada")
    dados.update(mudar)
    return repo.incluir_rnc(Rnc(**dados))


def test_nova_acao_pela_rnc_vem_preenchida(app, repo):
    rnc = _rnc(repo)
    ficha = JanelaAcao(repo, rnc=rnc, agora=AGORA)
    assert ficha.rotulo_numero.text() == "AC 001/26"
    assert ficha.campo_titulo.text() == "Oxidação — Cliente Alfa"
    assert ficha.campo_problema.toPlainText() == "Chapa oxidada"
    assert ficha.rncs_marcadas() == [rnc.id]
    assert "D3" in ficha.pendentes.text()  # falta = só aviso amarelo
    assert ficha.salvar()
    assert repo.acoes_da_rnc()[rnc.id][0][1] == "001/26"


def test_preenche_tudo_e_le_de_volta(app, repo):
    rnc = _rnc(repo)
    ficha = JanelaAcao(repo, rnc=rnc, agora=AGORA)
    ficha.campo_pessoa.setText("Ana Teste")
    ficha.adicionar_pessoa()
    ficha.campo_pessoa.setText("ana teste")  # repetida não entra
    ficha.adicionar_pessoa()
    ficha.campo_contencao.setPlainText("Separar o estoque")
    ficha.ishikawa.campos["Meio ambiente"].setPlainText("Umidade\n\nGoteira")
    ficha.porques_ocorrencia[0].setText("Oxidou")
    ficha.porques_ocorrencia[2].setText("Plástico rasgado")
    ficha.campo_causa_ocorrencia.setText("Sem troca do plástico")
    ficha.tabela.setItem(0, 0, QTableWidgetItem("Trocar plástico"))
    ficha.tabela.setItem(0, 2, QTableWidgetItem("Ana Teste"))
    ficha.tabela.setItem(0, 3, QTableWidgetItem("15/12/2026"))
    ficha.tabela.setItem(0, 4, QTableWidgetItem("1.350,00"))
    ficha.tipos[0].setCurrentText("Corretiva")
    ficha.caixas_padronizar["instrucao"].setChecked(True)
    assert ficha.rotulo_custo.text() == "Custo total: R$ 1.350,00"
    assert ficha.salvar()
    lida = repo.obter_acao(ficha.acao.id)
    assert lida.equipe == ["Ana Teste"]
    assert lida.ishikawa == {"Meio ambiente": ["Umidade", "Goteira"]}
    assert lida.porques_ocorrencia == ["Oxidou", "", "Plástico rasgado"]
    assert lida.tarefas == [Tarefa("Trocar plástico", "Corretiva", "Ana Teste",
                                   datetime.date(2026, 12, 15), 1350.0)]
    assert lida.padronizar == ["instrucao"]
    # abrir de novo mostra o mesmo
    outra = JanelaAcao(repo, lida)
    assert outra.porques_ocorrencia[2].text() == "Plástico rasgado"
    assert outra.tabela.item(0, 4).text() == "1.350,00"
    assert "Goteira" in outra.ishikawa.campos["Meio ambiente"].toPlainText()


def test_erros_em_vermelho(app, repo):
    rnc = _rnc(repo)
    ficha = JanelaAcao(repo, rnc=rnc, agora=AGORA)
    ficha.tabela.setItem(0, 0, QTableWidgetItem("Algo"))
    ficha.tabela.setItem(0, 4, QTableWidgetItem("muito"))
    assert not ficha.salvar()
    assert "custo só com números" in ficha.erros.text()
    ficha.tabela.setItem(0, 4, QTableWidgetItem(""))
    ficha.lista_rncs.item(0).setCheckState(Qt.Unchecked)
    assert not ficha.salvar()
    assert "pelo menos uma RNC" in ficha.erros.text()


def test_rnc_sugere_abrir_e_botao_mostra_o_numero(app, repo, monkeypatch):
    for dias in (20, 10):
        _rnc(repo, dias=dias)
    terceira = _rnc(repo)
    ficha = JanelaRnc(repo, terceira, agora=AGORA)
    assert "3 vezes" in ficha.aviso_acao.text()
    monkeypatch.setattr(JanelaAcao, "exec", lambda self: self.salvar())
    ficha.abrir_acao()
    assert ficha.botao_acao.text() == "Abrir AC 001/26"
    assert ficha.aviso_acao.isHidden()


def test_lista_painel_e_lixeira(app, repo, tmp_path):
    for dias in (20, 10, 0):
        _rnc(repo, dias=dias)
    janela = JanelaPrincipal(repo, tmp_path)
    assert janela.valores_painel["Reincidência sem ação"].text() == "1"  # 1 problema
    rnc = repo.listar_rncs()[0]
    acao = repo.salvar_acao(AcaoCorretiva(
        rnc_ids=[rnc.id], titulo="Oxidação", contencao="x", causa_ocorrencia="y",
        tarefas=[Tarefa("z", concluida_em=datetime.date(2026, 11, 30))]), agora=AGORA)
    janela.atualizar_dados()
    assert janela.valores_painel["Eficácia a verificar"].text() == "1"
    assert janela.pagina_acoes.tabela.rowCount() == 1
    assert janela.pagina_acoes.tabela.item(0, 0).text() == "AC 001/26"
    assert janela.pagina_rncs.tabela.item(0, 10).text() == "AC 001/26"
    janela.pagina_rncs.pesquisa.setText("ac 001")
    assert janela.pagina_rncs.tabela.rowCount() == 1
    # Lixeira com os dois tipos
    repo.excluir_acao(acao.id, "teste")
    janela.atualizar_dados()
    lixeira = janela.pagina_lixeira
    assert lixeira.tabela.item(0, 0).text() == "Ação corretiva"
    lixeira.tabela.selectRow(0)
    lixeira.restaurar()
    assert len(repo.listar_acoes()) == 1


def test_modo_consulta_trava_a_ficha(app, repo):
    rnc = _rnc(repo)
    acao = repo.salvar_acao(AcaoCorretiva(rnc_ids=[rnc.id]), agora=AGORA)
    repo.modo_consulta = True
    ficha = JanelaAcao(repo, acao)
    assert ficha.botao_salvar.isHidden() and ficha.botao_excluir.isHidden()
    assert ficha.campo_problema.isReadOnly()
    assert ficha.ishikawa.campos["Método"].isReadOnly()
    assert not ficha.salvar()
