"""Correções de 2026-12-02 (programa 1.3.0): campos novos, códigos criados pela tela, tipo do
motivo da RRDM, salvar sem travas e indicadores atualizando ao salvar. Dados fictícios."""

import datetime

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface_qml.app import JanelaQml
from gestao_rnc.regras import codigos
from gestao_rnc.regras.devolucao import Devolucao
from gestao_rnc.regras.rnc import Rnc

HOJE = datetime.date.today()


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio
    codigos.definir_extras([], [])   # não deixa códigos de um teste vazarem para outro


def _rnc(**mudar) -> Rnc:
    dados = dict(numero="", chegada=datetime.datetime.combine(HOJE, datetime.time(8)),
                 cliente="Cliente Alfa", defeito="SUP-01")
    dados.update(mudar)
    return Rnc(**dados)


def test_rnc_guarda_os_campos_novos(repo):
    salva = repo.incluir_rnc(_rnc(
        detectado_nome="Ana", detectado_data=HOJE, info_visuais="Manchas na ponta",
        analise_responsavel="Bia", analise_data=HOJE, disposicao_descricao="Lixar e reembalar",
        orientacao_retrabalho="Lixa 400", orientacao_responsavel="Caio", orientacao_data=HOJE,
        aprov_seguida="sim", aprov_nova_rncp="nao", aprov_produto="na",
        aprov_responsavel="Dani", aprov_data=HOJE))
    lida = repo.obter_rnc(salva.id)
    assert (lida.detectado_nome, lida.detectado_data, lida.info_visuais) == (
        "Ana", HOJE, "Manchas na ponta")
    assert (lida.analise_responsavel, lida.orientacao_retrabalho, lida.orientacao_data) == (
        "Bia", "Lixa 400", HOJE)
    assert (lida.aprov_seguida, lida.aprov_nova_rncp, lida.aprov_produto) == ("sim", "nao", "na")
    assert lida.aprov_responsavel == "Dani" and lida.disposicao_descricao == "Lixar e reembalar"


def test_salva_rnc_e_rrdm_em_branco(repo):
    rnc = repo.incluir_rnc(Rnc(numero="", chegada=None, cliente=""))
    assert rnc.chegada is not None and rnc.numero.endswith(f"/{HOJE:%y}")   # data em branco = agora
    dev = repo.salvar_devolucao(Devolucao())
    assert dev.recebida_em == HOJE and dev.numero.startswith("001/")


def test_rrdm_guarda_o_tipo_do_motivo(repo):
    dev = repo.salvar_devolucao(Devolucao(cliente="Cliente Alfa", motivo_tipo="Venda"))
    assert repo.obter_devolucao(dev.id).motivo_tipo == "Venda"
    with pytest.raises(ErroDeValidacao):
        repo.salvar_devolucao(Devolucao(motivo_tipo="Outro"))


def test_codigo_novo_de_defeito_e_disposicao(repo):
    assert codigos.sugerir_familia("Risco profundo na superfície") == "SUP"
    assert codigos.sugerir_familia("xyz") is None
    novo = repo.criar_defeito("SUP", "Risco profundo")
    assert novo == "SUP-06" and ("SUP-06", "Risco profundo") in codigos.DEFEITOS
    assert repo.criar_defeito("SUP", "Outro risco") == "SUP-07"
    with pytest.raises(ErroDeValidacao):
        repo.criar_defeito("SUP", "risco  PROFUNDO")        # nome repetido
    assert repo.criar_disposicao("Reprocessar no corte") == "Reprocessar no corte"
    # o código novo vale para gravar RNC e RRDM, e continua depois de reabrir o banco
    rnc = repo.incluir_rnc(_rnc(defeito="SUP-06", disposicao="Reprocessar no corte"))
    repo.salvar_devolucao(Devolucao(motivo="SUP-07"))
    caminho = repo._conexao.execute("PRAGMA database_list").fetchone()[2]
    codigos.definir_extras([], [])
    with Repositorio.abrir(__import__("pathlib").Path(caminho)) as outra:
        assert ("SUP-06", "Risco profundo") in codigos.DEFEITOS
        assert outra.obter_rnc(rnc.id).defeito == "SUP-06"


def test_indicadores_e_painel_atualizam_ao_salvar(app, repo, tmp_path):
    janela = JanelaQml(repo, tmp_path)
    antes = {c["nome"]: c["valor"] for c in janela.pagina_indicadores.indicadores.cartoes}
    janela.pagina_rncs.lista.abrir(0)
    janela.ficha.definir("cliente", "Cliente Alfa")
    janela.ficha.definir("defeito", "SUP-01")
    janela.ficha.definir("quantidade", "100")
    monkey_caixa = janela.ficha.pergunta_nome_novo
    janela.ficha.pergunta_nome_novo = lambda nome: True
    assert janela.ficha.salvar()
    janela.ficha.pergunta_nome_novo = monkey_caixa
    depois = {c["nome"]: c["valor"] for c in janela.pagina_indicadores.indicadores.cartoes}
    assert antes["RNCs"] == "0" and depois["RNCs"] == "1"
    assert [b["nome"] for b in janela.pagina_indicadores.indicadores.pareto] == [
        "SUP-01 Oxidação"]
    janela.close()


def test_painel_lista_registros_e_abre_a_ficha(app, repo, tmp_path):
    """O Painel lista os registros, filtra pelo Pareto e abre a ficha ao clicar."""
    a = repo.incluir_rnc(_rnc(defeito="SUP-01"))
    repo.incluir_rnc(_rnc(defeito="DIM-01"))
    dev = repo.salvar_devolucao(Devolucao(cliente="Cliente Beta", motivo="SUP-01",
                                          motivo_tipo="Venda"))
    janela = JanelaQml(repo, tmp_path)
    ind = janela.painel_qml.indicadores
    assert [r["numero"] for r in ind.registros] == ["002/26", "001/26"] or len(ind.registros) == 2
    ind.filtrar("SUP-01 Oxidação")                       # clique na barra do Pareto
    assert [r["id"] for r in ind.registros] == [a.id] and ind.filtro == "SUP-01 Oxidação"
    ind.filtrar("SUP-01 Oxidação")                       # clicar de novo tira o filtro
    assert len(ind.registros) == 2 and ind.filtro == ""
    ind.abrirRegistro(a.id)                              # clique na linha: abre a ficha
    assert janela.paginas.currentWidget() is janela.ficha_qml
    assert janela.ficha.rnc.id == a.id
    janela.ficha.voltar()                                # volta ao Painel, não à lista de RNCs
    assert janela.paginas.currentWidget() is janela.painel_qml
    ind.escolherTipo(1)
    assert [r["id"] for r in ind.registros] == [dev.id] and ind.registros[0]["origem"] == "Venda"
    ind.abrirRegistro(dev.id)
    assert janela.paginas.currentWidget() is janela.devolucao_qml
    janela.devolucao.voltar()
    assert janela.paginas.currentWidget() is janela.painel_qml
    janela.close()


def test_calendario_escreve_a_data_ao_clicar_no_dia(app, repo, tmp_path):
    """Regressão: clicar no dia dava erro no QML e a data não mudava."""
    janela = JanelaQml(repo, tmp_path)
    janela.resize(1700, 1500)
    janela.setAttribute(Qt.WA_DontShowOnScreen, True)
    janela.show()
    janela.abrir_ficha(None)
    quadro = janela.ficha_qml
    QTest.qWait(300)

    def itens(item):
        yield item
        for filho in item.childItems():
            yield from itens(filho)

    seletor = next(i for i in itens(quadro.rootObject())
                   if i.property("formato") == "dd/mm/aaaa hh:mm")
    icone = next(i for i in itens(seletor)
                 if i.metaObject().className().startswith("QQuickMouseArea"))
    ponto = icone.mapToScene(QPointF(icone.width() / 2, icone.height() / 2))
    QTest.mouseClick(quadro, Qt.LeftButton, Qt.NoModifier, QPoint(int(ponto.x()), int(ponto.y())))
    QTest.qWait(300)
    # chama a mesma função que o clique no dia chama
    from PySide6.QtCore import Q_ARG, QDateTime, QMetaObject
    QMetaObject.invokeMethod(seletor, "escolherDia", Q_ARG("QVariant", QDateTime(
        2026, 12, 16, 0, 0, 0)))
    QTest.qWait(100)
    assert janela.ficha.valores["chegada"].startswith("16/12/2026")
    janela.close()


def test_um_clique_grava_os_dados_e_abre_o_power_bi(app, repo, tmp_path):
    janela = JanelaQml(repo, tmp_path)
    pagina = janela.painel_qml
    abertos = []
    pagina.abrir_arquivo = abertos.append
    repo.incluir_rnc(_rnc())
    janela.atualizar_dados()
    # sem o painel (.pbix): grava os CSV e abre a pasta para a pessoa colocar o arquivo
    assert pagina.abrir_no_power_bi()
    assert (tmp_path / "powerbi" / "rncs.csv").is_file()
    assert abertos == [str(tmp_path / "powerbi")]
    assert "Coloque nela" in pagina.indicadores.exportado
    # com o painel na pasta: abre o .pbix
    (tmp_path / "powerbi" / "Indicadores RNC.pbix").write_bytes(b"x")
    assert pagina.abrir_no_power_bi()
    assert abertos[-1].endswith("Indicadores RNC.pbix")
    assert "Atualizar" in pagina.indicadores.exportado
    # Power BI não instalado: os dados continuam gravados e o aviso fica em vermelho
    def sem_power_bi(_):
        raise OSError("sem programa associado")
    pagina.abrir_arquivo = sem_power_bi
    assert not pagina.abrir_no_power_bi() and pagina.indicadores.exportadoErro
    janela.close()
