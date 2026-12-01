"""Fase 0.3: NF/OF na ficha da RNC e ficha da devolução na tela (modo offscreen)."""

import datetime

import pytest
from PySide6.QtWidgets import QApplication, QTableWidgetItem

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.janela import JanelaPrincipal
from gestao_rnc.interface.janela_devolucao import JanelaDevolucao
from gestao_rnc.interface.janela_rnc import JanelaRnc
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
    dados = dict(numero="", chegada=AGORA, cliente="Cliente Alfa", defeito="SUP-01",
                 quantidade_kg=1460, teve_devolucao=True)
    dados.update(mudar)
    return repo.incluir_rnc(Rnc(**dados))


def _celula(ficha, linha, coluna, texto):
    ficha.tabela.setItem(linha, coluna, QTableWidgetItem(texto))


def test_nf_e_of_gravam_e_aparecem_na_pesquisa(app, repo, tmp_path):
    _rnc(repo)
    ficha = JanelaRnc(repo, agora=AGORA)
    ficha.campo_cliente.setText("Cliente Alfa")
    ficha.campo_nf.setText("NF-778")
    ficha.campo_of.setText("OF-34001")
    assert ficha.salvar()
    assert repo.obter_rnc(ficha.rnc.id).of == "OF-34001"
    janela = JanelaPrincipal(repo, tmp_path)
    janela.pagina_rncs.pesquisa.setText("of-34001")
    assert janela.pagina_rncs.tabela.rowCount() == 1


def test_botao_so_com_devolucao_marcada(app, repo):
    ficha = JanelaRnc(repo, agora=AGORA)
    assert ficha.botao_devolucao.isHidden()
    ficha.campo_devolucao.setChecked(True)
    assert not ficha.botao_devolucao.isHidden()


def test_abrir_devolucao_grava_a_rnc_nova_antes(app, repo, monkeypatch):
    monkeypatch.setattr(JanelaDevolucao, "exec", lambda self: 0)
    ficha = JanelaRnc(repo, agora=AGORA)
    ficha.campo_cliente.setText("Cliente Alfa")
    monkeypatch.setattr(ficha, "pergunta_nome_novo", lambda _nome: True)
    ficha.campo_devolucao.setChecked(True)
    ficha.abrir_devolucao()
    assert ficha.rnc.id is not None  # a RNC foi gravada para ter o vínculo
    assert ficha.ultima_devolucao.rotulo_numero.text() == "RRDM 003/26"


def test_ficha_da_devolucao_calcula_avisa_e_grava(app, repo, tmp_path):
    rnc = _rnc(repo)
    ficha = JanelaDevolucao(repo, rnc)
    assert ficha.campo_quantidade.text() == "1.460"  # vem da RNC
    _celula(ficha, 0, 0, "NF 5001")
    _celula(ficha, 0, 2, "1.000")
    _celula(ficha, 0, 3, "40")
    assert ficha.tabela.item(0, 4).text() == "960"
    assert "Soma do líquido: 960 kg" == ficha.rotulo_soma.text()
    assert "diferente da quantidade" in ficha.aviso.text()  # amarelo, não impede salvar
    _celula(ficha, 1, 2, "500")
    assert ficha.aviso.isHidden()
    ficha.caixas_faturamento["fat_sefaz"].setChecked(True)
    ficha.analise.data.setText("26/11/2026")
    assert ficha.salvar()
    gravada = repo.obter_devolucao(rnc.id)
    assert gravada.numero == "003/26" and gravada.fat_sefaz
    assert gravada.analise_data == datetime.date(2026, 11, 26)
    assert [p.liquido_kg for p in gravada.pesagens] == [960, 500]
    janela = JanelaPrincipal(repo, tmp_path)
    assert janela.pagina_rncs.tabela.item(0, 9).text() == "RRDM 003/26"


def test_erros_de_digitacao_na_devolucao(app, repo):
    ficha = JanelaDevolucao(repo, _rnc(repo))
    _celula(ficha, 0, 2, "10")
    _celula(ficha, 0, 3, "20")
    ficha.campo_recebida.setText("32/13/2026")
    assert not ficha.salvar()
    assert "a tara passa do peso bruto" in ficha.erros.text()
    assert "Recebida em: data inválida" in ficha.erros.text()
    assert repo.obter_devolucao(ficha.rnc.id) is None


def test_desmarcar_com_ficha_gravada_so_avisa(app, repo):
    rnc = _rnc(repo)
    JanelaDevolucao(repo, rnc).salvar()
    ficha = JanelaRnc(repo, repo.obter_rnc(rnc.id))
    assert "RRDM 003/26" in ficha.botao_devolucao.text()
    ficha.campo_devolucao.setChecked(False)
    assert "não é apagada" in ficha.aviso_devolucao.text()
    assert ficha.salvar()
    assert repo.obter_devolucao(rnc.id) is not None


def test_devolucao_no_modo_consulta(app, repo):
    rnc = _rnc(repo)
    JanelaDevolucao(repo, rnc).salvar()
    repo.modo_consulta = True
    ficha = JanelaDevolucao(repo, rnc)
    assert ficha.campo_nf.isReadOnly() and ficha.botao_salvar.isHidden()
    assert not ficha.caixas_faturamento["fat_estorno"].isEnabled()
    assert not ficha.salvar()
