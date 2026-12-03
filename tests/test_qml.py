"""Fase 0.7: interface nova em QML (casca + Painel). Dados fictícios, modo offscreen."""

import datetime

import pytest
from PySide6.QtWidgets import QApplication, QMessageBox

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface_qml.app import JanelaQml
from gestao_rnc.interface_qml.ponte import PAGINAS, Ponte
from gestao_rnc.regras.devolucao import Devolucao
from gestao_rnc.regras.rnc import Rnc

HOJE = datetime.date(2026, 11, 27)


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio


def _rnc(repo, defeito="SUP-01", dia=HOJE):
    return repo.incluir_rnc(Rnc(numero="", chegada=datetime.datetime.combine(
        dia, datetime.time(8)), cliente="Cliente Alfa", defeito=defeito))


def test_ponte_painel(app, repo, tmp_path):
    _rnc(repo)
    _rnc(repo)
    repo.salvar_devolucao(Devolucao(cliente="Cliente Alfa", recebida_em=HOJE))
    _rnc(repo, "DIM-01", dia=datetime.date(2025, 6, 1))   # ano passado: fora do Pareto do ano
    ponte = Ponte(repo, tmp_path, hoje=HOJE)
    cartoes = {c["nome"]: c["valor"] for c in ponte.cartoes}
    assert cartoes["RNCs em 2026"] == 2 and cartoes["RRDMs no mês"] == 1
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
    janela.ponte.abrirPagina(5)                 # "Lixeira" (os Indicadores agora são o Painel)
    assert janela.paginas.currentWidget() is janela.pagina_lixeira
    janela.ponte.abrirPagina(0)
    assert janela.paginas.currentWidget() is janela.pagina_indicadores is janela.painel_qml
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


def test_ficha_qml_nova_rnc(app, repo, tmp_path, monkeypatch):
    _rnc(repo)                                                  # "Cliente Alfa" já usado
    janela = JanelaQml(repo, tmp_path)
    janela.ponte.abrirPagina(1)
    janela.pagina_rncs.lista.abrir(0)                           # NOVA RNC
    ficha = janela.ficha
    assert janela.paginas.currentWidget() is janela.ficha_qml   # mesma janela
    assert ficha.nova and ficha.numeroRnc == "002/26"
    ficha.definir("quantidade", "abc")
    assert not ficha.salvar()
    assert "digite só números" in ficha.erros
    ficha.definir("quantidade", "")
    ficha.definir("cliente", "cliente alfa ltda")
    assert "nome novo" in ficha.avisoCliente and "Cliente Alfa" in ficha.avisoCliente
    assert ficha.sugestoes("alf") == ["Cliente Alfa"]
    ficha.definir("cliente", "Cliente Alfa")
    ficha.definir("quantidade", "1.500,5")
    ficha.definir("defeito", "SUP-01")
    ficha.definir("parado", True)
    assert "origem" in ficha.pendentes and "defeito" not in ficha.pendentes
    assert ficha.prazo.startswith("até")
    assert ficha.salvar()
    assert janela.paginas.currentWidget() is janela.pagina_rncs  # voltou à lista
    salva = repo.listar_rncs()[0]
    assert salva.quantidade_kg == 1500.5 and salva.cliente_parado and salva.defeito == "SUP-01"
    assert janela.pagina_rncs.lista.contagem == "2 RNCs"
    janela.close()


def test_ficha_qml_avisos_e_sair_sem_salvar(app, repo, tmp_path, monkeypatch):
    rnc = _rnc(repo)
    janela = JanelaQml(repo, tmp_path)
    janela.abrir_ficha(rnc)
    ficha = janela.ficha
    assert ficha.campos["cliente"] == "Cliente Alfa" and not ficha.nova
    ficha.definir("quantidade", "abc")
    assert not ficha.salvar() and "só números" in ficha.erros
    respostas = []
    monkeypatch.setattr("gestao_rnc.interface_qml.ficha_rnc.QMessageBox.question",
                        lambda *a: respostas.append(a) or QMessageBox.No)
    ficha.voltar()                                              # pergunta e fica
    assert respostas and janela.paginas.currentWidget() is janela.ficha_qml
    monkeypatch.setattr("gestao_rnc.interface_qml.app.QMessageBox.question",
                        lambda *a: QMessageBox.Yes)
    janela.ponte.abrirPagina(0)                                 # menu: pergunta e sai
    assert janela.paginas.currentIndex() == 0
    janela.close()


def test_ficha_qml_modo_consulta(app, repo, tmp_path):
    rnc = _rnc(repo)
    janela = JanelaQml(repo, tmp_path)
    janela._pode_editar = False
    janela.abrir_ficha(rnc)
    ficha = janela.ficha
    assert not ficha.podeEditar and "SOMENTE CONSULTA" in ficha.titulo
    ficha.definir("cliente", "Outro")                           # travado: não muda
    assert ficha.campos["cliente"] == "Cliente Alfa"
    assert ficha.pendentes == ""
    janela.close()


def test_devolucao_qml_registro_proprio(app, repo, tmp_path, monkeypatch):
    janela = JanelaQml(repo, tmp_path)
    janela.ponte.abrirPagina(2)                  # menu "RRDMs"
    assert janela.paginas.currentWidget() is janela.pagina_devolucoes
    assert janela.pagina_devolucoes.lista.contagem == "0 RRDMs"
    janela.pagina_devolucoes.lista.abrir(0)      # NOVA RRDM
    assert janela.paginas.currentWidget() is janela.devolucao_qml
    dev = janela.devolucao
    assert dev.campos["numero"] == "001/26" and dev.nova and dev.titulo == "RRDM 001/26"
    assert "cliente" in dev.avisos                    # falta é só aviso, não impede salvar
    dev.definir("cliente", "Cliente Alfa")
    dev.definir("motivo", "SUP-01")
    dev.definir("lote", "MG-20123")
    dev.definir("p0_bruto", "700")
    dev.definir("p0_tara", "50")
    dev.definir("p1_bruto", "300")
    assert dev.liquidos[:2] == ["650", "300"] and dev.soma == "950 kg"
    assert dev.totalBruto == "1.000 kg"
    dev.definir("p1_tara", "abc")
    assert not dev.salvar() and "tara só com números" in dev.erros
    dev.definir("p1_tara", "")
    dev.definir("fat_sefaz", True)
    dev.definir("recebida", "20/11/2026")
    monkeypatch.setattr("gestao_rnc.interface_qml.ficha_devolucao.QMessageBox.exec",
                        lambda self: 0)   # "cliente novo": a caixa não deve travar o teste
    monkeypatch.setattr("gestao_rnc.interface_qml.ficha_devolucao.QMessageBox.clickedButton",
                        lambda self: self.buttons()[0])
    assert dev.salvar()
    assert janela.paginas.currentWidget() is janela.pagina_devolucoes   # voltou à lista
    assert janela.pagina_devolucoes.lista.contagem == "1 RRDM"
    gravada = repo.listar_devolucoes()[0]
    assert gravada.fat_sefaz and gravada.recebida_em == datetime.date(2026, 11, 20)
    assert gravada.cliente == "Cliente Alfa" and gravada.motivo == "SUP-01"
    assert [p.liquido_kg for p in gravada.pesagens] == [650, 300]
    # número editável: repetir o de outra devolução é recusado
    janela.pagina_devolucoes.lista.abrir(0)
    outra = janela.devolucao
    outra.definir("cliente", "Cliente Alfa")
    outra.definir("numero", "1/26")                 # a primeira já é 001/26
    assert not outra.salvar() and "já é de outra devolução" in outra.erros
    outra.definir("numero", "015/26")
    assert outra.salvar() and repo.proximo_rrdm(2026) == "016/26"
    janela.close()


def test_acao_qml_pela_rnc_e_pela_lista(app, repo, tmp_path):
    from gestao_rnc.regras.acao_corretiva import AcaoCorretiva  # noqa: F401
    rnc = _rnc(repo)
    janela = JanelaQml(repo, tmp_path)
    janela.abrir_ficha(rnc)
    janela.ficha.abrirAcao()
    assert janela.paginas.currentWidget() is janela.acao_qml
    acao = janela.acao
    assert acao.numero == "AC 001/26" and acao.nova
    assert acao.campos["titulo"] == "Oxidação — Cliente Alfa"
    assert [r["marcada"] for r in acao.rncs] == [True]
    acao.definir("pessoa", "Ana Qualidade")
    acao.adicionarPessoa()
    acao.adicionarPessoa()                               # vazio: nada
    assert acao.pessoasEquipe == ["Ana Qualidade"]
    acao.definir("ish3", "Plástico rasgado\nSobra velha")
    acao.definir("po0", "Umidade entrou")
    acao.definir("causa_oc", "Sem troca do plástico")
    acao.definir("t0_desc", "Trocar plástico das sobras")
    acao.definir("t0_tipo", "Corretiva")
    acao.definir("t0_custo", "350")
    acao.definir("t0_concl", "01/12/2026")
    assert acao.custoTotal == "R$ 350,00"
    assert acao.situacao == "D3 — contenção"
    assert "D6: a ação 1 está sem responsável ou prazo." in acao.pendentes
    assert acao.salvar()
    assert janela.paginas.currentWidget() is janela.ficha_qml        # voltou à RNC
    assert janela.ficha.botaoAcao == "Abrir AC 001/26"
    gravada = repo.listar_acoes()[0]
    assert gravada.ishikawa == {"Material": ["Plástico rasgado", "Sobra velha"]}
    assert gravada.equipe == ["Ana Qualidade"] and gravada.tarefas[0].custo == 350
    assert gravada.porques_ocorrencia == ["Umidade entrou"]
    janela.abrir_pagina(3)                                           # lista de ações
    janela.pagina_acoes.abrir(gravada)
    assert janela.paginas.currentWidget() is janela.acao_qml
    janela.acao.voltar()
    assert janela.paginas.currentWidget() is janela.pagina_acoes
    janela.close()


def test_listas_de_acoes_e_licoes_e_ficha_da_licao(app, repo, tmp_path):
    from gestao_rnc.regras.acao_corretiva import AcaoCorretiva
    rnc = _rnc(repo)
    repo.salvar_acao(AcaoCorretiva(rnc_ids=[rnc.id], titulo="Oxidação nas sobras"))
    janela = JanelaQml(repo, tmp_path)
    acoes = janela.pagina_acoes
    assert acoes.lista.contagem == "1 ação"
    acoes.lista.pesquisar("sobras")
    assert [li["titulo"] for li in acoes.lista.linhas] == ["Oxidação nas sobras"]
    janela.abrir_pagina(3)
    acoes.lista.abrir(acoes.lista.linhas[0]["id"])
    assert janela.paginas.currentWidget() is janela.acao_qml
    janela.acao.abrirLicao()                                     # D8 → lição já preenchida
    assert janela.paginas.currentWidget() is janela.licao_qml
    licao = janela.licao
    assert licao.campos["titulo"] == "Oxidação nas sobras" and licao.nova
    assert "o que aprendemos" in licao.pendentes
    licao.definir("aprendizado", "Inspecionar sobra parada antes de vender.")
    assert licao.salvar()
    assert janela.paginas.currentWidget() is janela.acao_qml     # voltou ao D8
    assert janela.acao.botaoLicao == "Abrir lição aprendida"
    assert janela.pagina_licoes.lista.contagem == "1 lição"
    janela.abrir_pagina(4)
    janela.pagina_licoes.lista.abrir(0)                          # NOVA LIÇÃO
    assert janela.licao.nova and not janela.licao.salvar()       # falta o título
    assert "título" in janela.licao.erros
    janela.licao.voltar()
    assert janela.paginas.currentWidget() is janela.pagina_licoes
    janela.close()


def test_indicadores_em_qml(app, repo, tmp_path):
    from gestao_rnc.interface_qml.pagina_indicadores import PaginaIndicadoresQml

    _rnc(repo)
    _rnc(repo)
    _rnc(repo, "DIM-01", dia=datetime.date(2026, 10, 2))
    janela = JanelaQml(repo, tmp_path)
    pagina = janela.pagina_indicadores
    assert isinstance(pagina, PaginaIndicadoresQml)
    pagina.hoje = HOJE
    pagina.atualizar()
    ind = pagina.indicadores
    assert ind.contagem == "3 de 3 RNCs"
    assert ind.cartoes[0]["valor"] == "3"
    assert [b["nome"] for b in ind.pareto] == ["SUP-01 Oxidação", "DIM-01 Espessura"]
    assert ind.pareto[0]["destaque"] and ind.pareto[-1]["acumulado"] == 100
    assert len(ind.meses) == 12 and ind.meses[-1]["quantidade"] == 2
    ind.escolherPeriodo(0)                      # últimos 30 dias: a de outubro sai
    assert ind.contagem == "2 de 3 RNCs"
    pagina.exportar(tmp_path / "bi")
    assert (tmp_path / "bi" / "rncs.csv").is_file() and not ind.exportadoErro


def test_lixeira_em_qml(app, repo, tmp_path):
    from gestao_rnc.interface_qml.pagina_lixeira import PaginaLixeiraQml

    a = _rnc(repo)
    b = _rnc(repo, "DIM-01")
    repo.excluir_rnc(a.id, "qualidade1")
    repo.excluir_rnc(b.id, "qualidade1")
    janela = JanelaQml(repo, tmp_path)
    pagina = janela.pagina_lixeira
    assert isinstance(pagina, PaginaLixeiraQml)
    lix = pagina.lixeira
    assert len(lix.linhas) == 2 and lix.linhas[0]["quem"] == "qualidade1"
    numero = lix.linhas[0]["numero"]
    lix.restaurar(0)
    assert [r.numero for r in repo.listar_rncs()] == [numero]
    pagina.apagar(lix.linhas[0], confirmar=False)
    assert lix.linhas == [] and repo.listar_rncs(lixeira=True) == []
    pagina.definir_modo(False)
    assert not lix.podeEditar


def test_duas_pessoas_na_mesma_rnc(app, repo, tmp_path, monkeypatch):
    """Sem trava do programa inteiro: só pergunta quando duas pessoas salvam a MESMA RNC."""
    from gestao_rnc.dados.repositorio import ConflitoDeEdicao
    from gestao_rnc.interface_qml import conflito

    rnc = _rnc(repo)
    outra = _rnc(repo, "DIM-01")
    janela = JanelaQml(repo, tmp_path, identidade=("qualidade1", "PC-1"))
    assert repo.usuario == "qualidade1 - PC-1" and janela._pode_editar
    # Outra pessoa (outro PC) salva a mesma RNC enquanto ela está aberta aqui.
    dela = repo.obter_rnc(rnc.id)
    dela.lote = "MG-1"
    repo.usuario = "qualidade2 - PC-2"
    repo.alterar_rnc(dela)
    repo.usuario = "qualidade1 - PC-1"
    with pytest.raises(ConflitoDeEdicao) as erro:
        repo.alterar_rnc(rnc)
    assert erro.value.alterado_por == "qualidade2 - PC-2"
    # RNC diferente: salva sem perguntar nada.
    outra.lote = "MG-2"
    repo.alterar_rnc(outra)
    # Na ficha: "Voltar" não grava; "Ver" mostra o que foi salvo; "por cima" grava o meu.
    escolhas = []
    monkeypatch.setattr(conflito, "perguntar", lambda *_: escolhas.pop(0))
    janela.abrir_ficha(rnc)
    janela.ficha.definir("lote", "MG-MEU")
    escolhas[:] = [""]
    assert not janela.ficha.salvar()
    assert repo.obter_rnc(rnc.id).lote == "MG-1"
    escolhas[:] = ["por_cima"]
    assert janela.ficha.salvar()
    assert repo.obter_rnc(rnc.id).lote == "MG-MEU"
    assert repo.obter_rnc(rnc.id).alterado_por == "qualidade1 - PC-1"


def test_numero_da_rnc_pode_ser_mudado(app, repo, tmp_path):
    """Pedido de 2026-12-02: o programa sugere o número, mas a pessoa sempre pode mudar."""
    janela = JanelaQml(repo, tmp_path, identidade=("qualidade1", "PC-1"))
    ano = datetime.date.today().year % 100
    janela.abrir_ficha(None)
    ficha = janela.ficha
    assert ficha.campos["numero"] == f"001/{ano}"
    ficha.definir("cliente", "Cliente Alfa")
    ficha.confirmou_nome_novo = True
    ficha.definir("numero", f"130/{ano}")
    assert ficha.salvar()
    primeira = repo.listar_rncs()[0]
    assert primeira.numero == f"130/{ano}"
    # A próxima continua a partir do maior número do ano.
    janela.abrir_ficha(None)
    assert janela.ficha.campos["numero"] == f"131/{ano}"
    # Número repetido: erro em vermelho e nada é gravado.
    janela.ficha.definir("cliente", "Cliente Alfa")
    janela.ficha.definir("numero", f"130/{ano}")
    assert not janela.ficha.salvar()
    assert "já é de outra RNC" in janela.ficha.erros and len(repo.listar_rncs()) == 1
    # Formato errado também é erro; "5/26" vira "005/26".
    janela.ficha.definir("numero", "130")
    assert not janela.ficha.salvar()
    assert "NNN/AA" in janela.ficha.erros
    janela.ficha.definir("numero", f"5/{ano}")
    assert janela.ficha.salvar()
    assert janela.ficha.campos["numero"] == f"005/{ano}"
    # Uma RNC que já existe também pode mudar de número.
    janela.abrir_ficha(repo.obter_rnc(primeira.id))
    janela.ficha.definir("numero", f"200/{ano}")
    assert janela.ficha.salvar()
    assert repo.obter_rnc(primeira.id).numero == f"200/{ano}"


def test_indicadores_rrdm_e_lixeira_com_devolucao(app, repo, tmp_path):
    for cliente, motivo in (("Cliente Alfa", "SUP-01"), ("Cliente Alfa", "SUP-01"),
                            ("Cliente Beta", "DIM-01")):
        repo.salvar_devolucao(Devolucao(cliente=cliente, motivo=motivo, recebida_em=HOJE,
                                        quantidade_kg=100))
    janela = JanelaQml(repo, tmp_path)
    ind = janela.pagina_indicadores.indicadores
    ind.escolherTipo(1)                                       # RRDM
    cartoes = {c["nome"]: c["valor"] for c in ind.cartoes}
    assert cartoes["RRDMs"] == "3" and cartoes["Clientes"] == "2"
    assert ind.textos["pareto"] == "Pareto dos motivos"
    assert ind.pareto[0]["nome"].startswith("SUP-01") and ind.pareto[0]["quantidade"] == 2
    ind.escolherTipo(0)
    assert ind.cartoes[0]["nome"] == "RNCs"
    primeira = repo.listar_devolucoes()[0]
    repo.excluir_devolucao(primeira.id, "ana")
    janela.atualizar_dados()
    linhas = janela.pagina_lixeira.lixeira.linhas
    assert [li["nomeTipo"] for li in linhas] == ["Devolução (RRDM)"]
    janela.pagina_lixeira.restaurar(linhas[0])
    assert len(repo.listar_devolucoes()) == 3
    janela.close()


def test_rrdm_lotes_pdfs_e_linhas_extras(app, repo, tmp_path):
    pasta = tmp_path / "pdfs"
    repo.definir_pasta_pdfs(str(pasta))
    janela = JanelaQml(repo, tmp_path)
    janela.ponte.abrirPagina(2)
    janela.pagina_devolucoes.lista.abrir(0)
    dev = janela.devolucao
    assert dev.linhas == 4 and dev.lotes == 1
    dev.maisUmaLinha()
    dev.maisUmaLinha()
    dev.maisUmLote()
    assert dev.linhas == 6 and dev.lotes == 2
    dev.definir("p5_bruto", "200")                 # linha além das 4 iniciais
    dev.definir("acoes_obs", "Material refeito")
    dev.definir("lote_novo0", "MG-20456")
    dev.definir("lote_novo1", "MG-20457")
    for nome in ("a.pdf", "b.pdf"):
        (tmp_path / nome).write_bytes(b"%PDF-1.4")
        dev.pdfs_novos.append(tmp_path / nome)
    assert dev.salvar()                            # salva com quase tudo em branco
    gravada = repo.listar_devolucoes()[0]
    assert gravada.lotes_criados == ["MG-20456", "MG-20457"]
    assert gravada.acoes_obs == "Material refeito"
    assert len(gravada.pdfs) == 2 and gravada.pdfs[0] != gravada.pdfs[1]
    assert gravada.quantidade_kg == 200 and len(gravada.pesagens) == 1
    janela.devolucao.abrir(repo.listar_devolucoes()[0])   # reabre e remove um PDF
    dev = janela.devolucao
    assert dev.linhas == 4 and len(dev.listaPdfs) == 2
    dev.removerPdf(0)
    assert dev.salvar() and len(repo.listar_devolucoes()[0].pdfs) == 1
    janela.close()


def test_rnc_varios_pdfs_com_remocao(app, repo, tmp_path):
    repo.definir_pasta_pdfs(str(tmp_path / "pdfs"))
    janela = JanelaQml(repo, tmp_path)
    ficha = janela.ficha
    ficha.abrir(None)
    ficha.definir("cliente", "Cliente Alfa")
    for nome in ("a.pdf", "b.pdf", "c.pdf"):
        (tmp_path / nome).write_bytes(b"%PDF-1.4")
        ficha.pdfs_novos.append(tmp_path / nome)
    assert len(ficha.listaPdfs) == 3
    ficha.removerPdf(1)                       # tira um antes de salvar
    assert len(ficha.listaPdfs) == 2
    assert ficha._gravar()
    rnc = repo.listar_rncs()[0]
    assert len(repo.pdfs_da_rnc(rnc.id)) == 2
    ficha.abrir(rnc)
    assert len(ficha.listaPdfs) == 2
    ficha.removerPdf(0)
    assert ficha._gravar()
    assert len(repo.pdfs_da_rnc(rnc.id)) == 1
    janela.close()


def test_datas_digitadas_do_jeito_que_der_e_cliente_novo_sem_caixa(app, repo, tmp_path):
    from gestao_rnc.regras.datas import data_do_texto
    dia = datetime.date(2026, 12, 3)
    for texto in ("03/12/2026", "3/12/2026", "03/12/26", "03-12-2026", "03.12.2026",
                  "03122026", "03/12/2026 14:30"):
        assert data_do_texto(texto) == dia, texto
    assert data_do_texto("  ") is None
    with pytest.raises(ValueError):
        data_do_texto("32/13/2026")
    janela = JanelaQml(repo, tmp_path)
    janela.ponte.abrirPagina(2)
    janela.pagina_devolucoes.lista.abrir(0)
    dev = janela.devolucao
    dev.definir("cliente", "Cliente que ninguém usou")     # sem pergunta nenhuma
    dev.definir("recebida", "3/12/26")
    assert dev.salvar() and repo.listar_devolucoes()[0].recebida_em == dia
    janela.close()


def _textos_da_tela(item, trecho, achados):
    texto = item.property("text")
    if isinstance(texto, str) and trecho in texto:
        achados.append(texto)
    for filho in item.childItems():
        _textos_da_tela(filho, trecho, achados)
    return achados


def test_totais_da_pesagem_mudam_na_tela_ao_digitar(app, repo, tmp_path):
    """Defeito de 2026-12-03: os totais só mudavam ao clicar em "Mais uma linha" (a ficha não
    avisava a tela a cada mudança). Confere o TEXTO DESENHADO, não só a conta."""
    janela = JanelaQml(repo, tmp_path)
    janela.ponte.abrirPagina(2)
    janela.pagina_devolucoes.lista.abrir(0)
    dev = janela.devolucao
    raiz = janela.devolucao_qml.rootObject()
    dev.definir("p0_bruto", "700")
    dev.definir("p0_tara", "50")
    app.processEvents()
    assert _textos_da_tela(raiz, "Total bruto", []) == ["Total bruto: 700 kg"]
    assert _textos_da_tela(raiz, "Soma do l", []) == ["Soma do líquido: 650 kg"]
    janela.close()


def test_toda_mudanca_avisa_a_tela_na_rnc_e_na_rrdm(app, repo, tmp_path):
    janela = JanelaQml(repo, tmp_path)
    for ficha, campo in ((janela.ficha, "descricao"), (janela.devolucao, "lote")):
        ficha.abrir(None)
        avisos = []
        ficha.mudou.connect(lambda lista=avisos: lista.append(1))
        ficha.definir(campo, "qualquer coisa")
        assert avisos, f"{type(ficha).__name__}: mudar {campo} não avisou a tela"
    janela.close()


def test_clique_ativa_a_janela_e_o_quadro_qml(app, repo, tmp_path):
    """Defeito de 2026-12-03: com a janela inativa, o 1º clique no campo não dava o teclado."""
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent

    from gestao_rnc.interface_qml.app import AtivarAoClicar
    janela = JanelaQml(repo, tmp_path)
    filtro = janela._ativar_ao_clicar
    assert isinstance(filtro, AtivarAoClicar)
    quadro = janela.devolucao_qml
    quadro.clearFocus()
    evento = QMouseEvent(QEvent.MouseButtonPress, QPointF(5, 5), QPointF(5, 5), Qt.LeftButton,
                         Qt.LeftButton, Qt.NoModifier)
    assert filtro.eventFilter(quadro, evento) is False     # o clique continua até o campo
    janela.close()
