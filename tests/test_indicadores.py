"""Fase 0.6: indicadores (Pareto, escape, origem, mês), exportação e página. Dados fictícios."""

import csv
import datetime

import pytest
from PySide6.QtWidgets import QApplication

from gestao_rnc.dados.exportar import exportar_power_bi
from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.janela import JanelaPrincipal
from gestao_rnc.interface.pagina_indicadores import PaginaIndicadores, juntar_demais
from gestao_rnc.regras import indicadores as ind
from gestao_rnc.regras.acao_corretiva import AcaoCorretiva
from gestao_rnc.regras.devolucao import Devolucao
from gestao_rnc.regras.rnc import Rnc

HOJE = datetime.date(2026, 11, 27)


def _r(dia, defeito="SUP-01", cliente="Cliente Alfa", detectado="Cliente", kg=100.0,
       origem="Processo MG"):
    return Rnc(numero="", chegada=datetime.datetime.combine(dia, datetime.time(9)),
               cliente=cliente, defeito=defeito, detectado_por=detectado, quantidade_kg=kg,
               origem=origem)


def _amostra():
    d = HOJE
    return ([_r(d, "SUP-01")] * 5 + [_r(d, "SUP-02", detectado="Inspeção interna")] * 3
            + [_r(d, "DIM-01", cliente="cliente álfa")] * 2
            + [_r(d - datetime.timedelta(days=400), "MEC-01", detectado=None)])


def test_pareto_em_ordem_com_acumulado():
    barras = ind.pareto_defeitos(_amostra())
    assert [b.nome for b in barras] == ["SUP-01 Oxidação", "SUP-02 Risco", "DIM-01 Espessura",
                                        "MEC-01 Dureza"]
    assert [b.quantidade for b in barras] == [5, 3, 2, 1]
    assert barras[0].porcento == pytest.approx(100 * 5 / 11)
    assert barras[-1].acumulado == pytest.approx(100)
    assert [b.nome for b in ind.poucos_que_mais_pesam(barras)] == [
        "SUP-01 Oxidação", "SUP-02 Risco", "DIM-01 Espessura"]


def test_cliente_com_grafia_diferente_conta_como_um():
    barras = ind.por_cliente(_amostra())
    assert len(barras) == 1 and barras[0].nome == "Cliente Alfa" and barras[0].quantidade == 11
    assert barras[0].kg == pytest.approx(1100)


def test_escape_ignora_quem_nao_informou():
    resumo = ind.resumo(_amostra())
    assert resumo.total == 11 and resumo.escape == 7
    assert resumo.escape_porcento == pytest.approx(70)   # 7 de 10 informadas
    assert ind.resumo([]).escape_porcento is None
    assert ind.porcento_para_tela(None) == "—"


def test_periodo_e_meses():
    amostra = _amostra()
    assert len(ind.do_periodo(amostra, 90, HOJE)) == 10
    assert len(ind.do_periodo(amostra, None, HOJE)) == 11
    meses = ind.por_mes(amostra, HOJE)
    assert len(meses) == 12 and meses[-1] == ("11/26", 10)
    assert sum(n for _m, n in meses) == 10   # a de 400 dias fica fora


def test_campo_vazio_vira_nao_preenchido():
    barras = ind.por_origem([_r(HOJE, origem=None)])
    assert barras[0].nome == ind.SEM_INFORMACAO


def test_juntar_demais_no_fim():
    barras = [ind.Barra(f"D{i}", 10 - i, 0, 10, 10 * (i + 1)) for i in range(10)]
    juntas = juntar_demais(barras, 4)
    assert len(juntas) == 4 and juntas[-1].nome == "Demais (7 tipos)"
    assert juntas[-1].quantidade == sum(10 - i for i in range(3, 10))
    assert juntas[-1].acumulado == 100


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio


def test_exportar_power_bi(repo, tmp_path):
    rnc = repo.incluir_rnc(_r(HOJE, kg=1792.5))
    repo.incluir_rnc(_r(HOJE, "DIM-01", detectado="Inspeção interna"))
    repo.salvar_acao(AcaoCorretiva(rnc_ids=[rnc.id], titulo="Oxidação"),
                     agora=datetime.datetime(2026, 11, 27, 10))
    repo.salvar_devolucao(Devolucao(cliente="Cliente Alfa", lote="MG-20123", motivo="SUP-01",
                                    recebida_em=HOJE, quantidade_kg=500))
    pasta = tmp_path / "powerbi"
    caminhos = exportar_power_bi(repo, pasta)
    assert [c.name for c in caminhos] == ["rncs.csv", "devolucoes.csv", "acoes_corretivas.csv",
                                          "acao_rnc.csv"]
    with caminhos[1].open(encoding="utf-8-sig") as arquivo:
        devolucao = list(csv.DictReader(arquivo, delimiter=";"))[0]
    assert devolucao["RRDM"] == "001/26" and devolucao["Motivo"] == "Oxidação"
    assert devolucao["Família"] == "Superfície" and devolucao["Mês"] == "2026-11"
    with caminhos[0].open(encoding="utf-8-sig") as arquivo:
        linhas = list(csv.DictReader(arquivo, delimiter=";"))
    oxidacao = next(li for li in linhas if li["Código do defeito"] == "SUP-01")
    assert oxidacao["Quantidade (kg)"] == "1792,5"
    assert oxidacao["Família"] == "Superfície" and oxidacao["Escape (cliente achou)"] == "Sim"
    assert oxidacao["Chegada"] == "2026-11-27 09:00" and oxidacao["Mês"] == "2026-11"
    assert oxidacao["Ação corretiva"] == "001/26"
    with caminhos[3].open(encoding="utf-8-sig") as arquivo:
        assert list(csv.reader(arquivo, delimiter=";"))[1] == ["001/26", rnc.numero]


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_pagina_indicadores(app, repo, tmp_path):
    for rnc in _amostra():
        repo.incluir_rnc(rnc)
    pagina = PaginaIndicadores(repo, hoje=HOJE)
    assert pagina.cartoes["RNCs"][0].text() == "10"            # últimos 12 meses
    assert pagina.cartoes["Escape"][0].text() == "70%"
    assert "SUP-01 Oxidação" in pagina.cartoes["Defeito que mais aparece"][1].text()
    assert pagina.grafico_pareto.valores == [5, 3, 2]
    assert pagina.grafico_pareto.destacar == 2       # 5+3 = 80%
    pagina.campo_periodo.setCurrentIndex(3)                      # Tudo
    assert pagina.cartoes["RNCs"][0].text() == "11"
    assert pagina.tabelas["Por cliente / fornecedor"].item(0, 0).text() == "Cliente Alfa"
    pagina.grab()                                                 # desenha sem erro
    pagina.exportar(tmp_path / "pbi")
    assert (tmp_path / "pbi" / "rncs.csv").is_file()
    assert "Exportado" in pagina.aviso_exportado.text()


def test_menu_abre_indicadores(app, repo, tmp_path):
    janela = JanelaPrincipal(repo, tmp_path)
    janela.itens_menu[5].click()
    assert janela.paginas.currentWidget() is janela.pagina_indicadores
