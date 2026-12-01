"""Ficha da ação corretiva (8D, base RQ22) — fase 0.4.

Cabeçalho com o número AC NNN/AA, título e situação; uma aba por disciplina (D1 a D8), cada uma
com um texto de ajuda para quem não é da Qualidade. Tudo opcional (poucas travas): o que falta
aparece em amarelo, sem impedir salvar nem encerrar. Só a ligação com uma RNC é obrigatória.
"""

import datetime
import getpass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface.componentes import CampoComSugestoes
from gestao_rnc.interface.estilo import CORES, estilo
from gestao_rnc.interface.ishikawa import DiagramaIshikawa
from gestao_rnc.interface.janela_devolucao import CampoData, _data_do_texto, _data_para_tela
from gestao_rnc.interface.janela_licao import JanelaLicao
from gestao_rnc.interface.tema_icones import por_icone
from gestao_rnc.regras.acao_corretiva import (
    AJUDA,
    ETAPAS_FALHA,
    PADRONIZAR,
    QUANTOS_PORQUES,
    RESULTADOS_EFICACIA,
    TIPOS_ACAO,
    AcaoCorretiva,
    Tarefa,
    conferir,
    custo_total,
    numero_por_extenso,
    pendencias,
    prazo_contencao,
    reais_do_texto,
    reais_para_tela,
    situacao,
    verificar_eficacia_em,
)
from gestao_rnc.regras.codigos import DEFEITOS, defeito_por_extenso
from gestao_rnc.regras.licao import da_acao
from gestao_rnc.regras.rnc import Rnc

ESCOLHA = "— escolha —"
LINHAS_TAREFAS = 8
COLUNAS_TAREFAS = ["O que fazer", "Tipo", "Responsável", "Prazo", "Custo (R$)", "Concluída em"]
COL_TIPO, COL_PRAZO, COL_CUSTO, COL_CONCLUIDA = 1, 3, 4, 5
ABAS = ["D1 Problema", "D2 Equipe", "D3 Contenção", "D4 Onde falhou", "D5 Causa raiz",
        "D6 Ações", "D7 Padronizar", "D8 Eficácia"]


def _lista(opcoes: list[str]) -> QComboBox:
    caixa = QComboBox()
    caixa.addItem(ESCOLHA, None)
    for opcao in opcoes:
        caixa.addItem(opcao, opcao)
    return caixa


def _escolher(caixa: QComboBox, valor: str | None) -> None:
    indice = caixa.findData(valor) if valor else 0
    caixa.setCurrentIndex(max(indice, 0))


def _texto(dica: str, altura: int = 110) -> QPlainTextEdit:
    campo = QPlainTextEdit()
    campo.setPlaceholderText(dica)
    campo.setMinimumHeight(altura)
    return campo


def _ajuda(chave: str) -> QLabel:
    return QLabel(AJUDA[chave], objectName="dica", wordWrap=True)


def _formulario(linhas: list) -> QFormLayout:
    formulario = QFormLayout()
    formulario.setLabelAlignment(Qt.AlignRight | Qt.AlignTop)
    formulario.setVerticalSpacing(10)
    formulario.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
    for rotulo, campo in linhas:
        formulario.addRow(rotulo, campo)
    return formulario


def descrever_rnc(rnc: Rnc) -> str:
    return (f"RNC {rnc.numero} — {rnc.chegada:%d/%m/%Y} — {rnc.cliente} — "
            f"{defeito_por_extenso(rnc.defeito) or 'sem defeito'}"
            + (f" — lote {rnc.lote}" if rnc.lote else ""))


class JanelaAcao(QDialog):
    def __init__(self, repo: Repositorio, acao: AcaoCorretiva | None = None,
                 rnc: Rnc | None = None, pode_editar: bool = True,
                 parent: QWidget | None = None,
                 agora: datetime.datetime | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.pode_editar = pode_editar and not repo.modo_consulta
        agora = agora or datetime.datetime.now()
        if acao is None:
            acao = AcaoCorretiva(
                rnc_ids=[rnc.id] if rnc and rnc.id else [], numero=repo.proximo_ac(agora.year),
                aberta_em=agora.replace(second=0, microsecond=0),
                lancado_por=getpass.getuser(),
                titulo=(f"{dict(DEFEITOS).get(rnc.defeito, rnc.defeito)} — {rnc.cliente}"
                        if rnc and rnc.defeito else ""),
                problema=rnc.descricao if rnc else "")
        self.acao = acao
        nova = acao.id is None
        self.setWindowTitle(f"Ação corretiva {numero_por_extenso(acao.numero)}"
                            + (" — nova" if nova else ""))
        self.setStyleSheet(estilo())
        self.setMinimumSize(1300, 860)

        # --- Cabeçalho
        self.rotulo_numero = QLabel(numero_por_extenso(acao.numero), objectName="numero_rnc")
        self.rotulo_numero.setToolTip("Número dado pelo programa.")
        self.campo_titulo = QLineEdit(placeholderText="Resumo em poucas palavras "
                                                      "(ex.: Oxidação nas sobras)")
        self.campo_aberta = QLineEdit(placeholderText="dd/mm/aaaa hh:mm")
        self.campo_aberta.setMaximumWidth(180)
        self.rotulo_situacao = QLabel(objectName="nome_cartao")
        topo = QHBoxLayout()
        topo.addWidget(self.rotulo_numero)
        topo.addSpacing(16)
        topo.addWidget(QLabel("Título"))
        topo.addWidget(self.campo_titulo, 1)
        topo.addWidget(QLabel("Aberta em"))
        topo.addWidget(self.campo_aberta)
        topo.addSpacing(16)
        topo.addWidget(self.rotulo_situacao)

        self.abas = QTabWidget()
        for nome, montar in zip(ABAS, (self._aba_d1, self._aba_d2, self._aba_d3, self._aba_d4,
                                       self._aba_d5, self._aba_d6, self._aba_d7, self._aba_d8),
                                strict=True):
            self.abas.addTab(montar(), nome)

        principal = QVBoxLayout(self)
        principal.addLayout(topo)
        principal.addWidget(self.abas, 1)
        self.erros = QLabel(objectName="erro", wordWrap=True)
        self.pendentes = QLabel(objectName="avisos", wordWrap=True)
        for rotulo in (self.erros, self.pendentes):
            rotulo.hide()
            principal.addWidget(rotulo)
        botoes = QHBoxLayout()
        self.botao_excluir = QPushButton("Mandar para a Lixeira")
        por_icone(self.botao_excluir, "delete", CORES["titulo"])
        self.botao_excluir.clicked.connect(self.excluir)
        botoes.addWidget(self.botao_excluir)
        botoes.addWidget(QLabel(f"Lançado por {acao.lancado_por}", objectName="dica"))
        botoes.addStretch(1)
        self.botao_cancelar = QPushButton("Cancelar" if self.pode_editar else "Fechar")
        self.botao_cancelar.clicked.connect(self.reject)
        botoes.addWidget(self.botao_cancelar)
        self.botao_salvar = QPushButton("SALVAR", objectName="principal")
        self.botao_salvar.setMinimumWidth(240)
        self.botao_salvar.clicked.connect(self.salvar)
        botoes.addWidget(self.botao_salvar)
        principal.addLayout(botoes)

        self._preencher(acao)
        self.ultima_licao = None
        self._aplicar_modo()
        self._mostrar_licao()
        self._ligar_atualizacoes()
        self._atualizar()

    # --- Abas --------------------------------------------------------------------------------

    def _aba(self, chave: str) -> tuple[QWidget, QVBoxLayout]:
        aba = QWidget()
        coluna = QVBoxLayout(aba)
        coluna.setContentsMargins(16, 14, 16, 14)
        coluna.addWidget(_ajuda(chave))
        return aba, coluna

    def _aba_d1(self) -> QWidget:
        aba, coluna = self._aba("D1")
        self.campo_problema = _texto("O quê, onde, quando, quanto (fatos, sem culpar ninguém)")
        self.campo_abrangencia = _texto("Pode estar acontecendo em outro produto, lote, "
                                        "cliente ou processo parecido?", 80)
        coluna.addLayout(_formulario([("Problema", self.campo_problema),
                                      ("Abrangência", self.campo_abrangencia)]))
        caixa = QGroupBox("RNCs desta ação (marque as que têm o mesmo problema)")
        dentro = QVBoxLayout(caixa)
        self.lista_rncs = QListWidget()
        self.lista_rncs.setMinimumHeight(170)
        dentro.addWidget(self.lista_rncs)
        coluna.addWidget(caixa, 1)
        return aba

    def _aba_d2(self) -> QWidget:
        aba, coluna = self._aba("D2")
        self.campo_pessoa = CampoComSugestoes()
        self.campo_pessoa.setPlaceholderText("Nome da pessoa (aparecem os nomes já usados)")
        self.campo_pessoa.definir_opcoes(self.repo.nomes_pessoas())
        self.campo_pessoa.returnPressed.connect(self.adicionar_pessoa)
        self.botao_pessoa = QPushButton("Adicionar à equipe")
        por_icone(self.botao_pessoa, "add", CORES["titulo"])
        self.botao_pessoa.clicked.connect(self.adicionar_pessoa)
        linha = QHBoxLayout()
        linha.addWidget(self.campo_pessoa, 1)
        linha.addWidget(self.botao_pessoa)
        coluna.addLayout(linha)
        self.lista_equipe = QListWidget()
        coluna.addWidget(self.lista_equipe, 1)
        self.botao_tirar = QPushButton("Tirar da equipe")
        por_icone(self.botao_tirar, "delete", CORES["titulo"])
        self.botao_tirar.clicked.connect(self.tirar_pessoa)
        linha_tirar = QHBoxLayout()
        linha_tirar.addWidget(self.botao_tirar)
        linha_tirar.addStretch(1)
        coluna.addLayout(linha_tirar)
        return aba

    def _aba_d3(self) -> QWidget:
        aba, coluna = self._aba("D3")
        self.campo_contencao = _texto("Ex.: separar e inspecionar todo o estoque do mesmo lote; "
                                      "avisar o cliente; trocar o material")
        self.campo_contencao_feita = CampoData()
        self.rotulo_prazo_contencao = QLabel(objectName="dica")
        coluna.addLayout(_formulario([("Contenção", self.campo_contencao),
                                      ("Feita em", self.campo_contencao_feita),
                                      ("Prazo", self.rotulo_prazo_contencao)]))
        coluna.addStretch(1)
        return aba

    def _aba_d4(self) -> QWidget:
        aba, coluna = self._aba("D4")
        self.campo_etapa_ocorrencia = _lista(ETAPAS_FALHA)
        self.campo_etapa_ocorrencia.setToolTip("Onde o problema foi criado.")
        self.campo_etapa_deteccao = _lista(ETAPAS_FALHA)
        self.campo_etapa_deteccao.setToolTip("Onde o problema foi percebido.")
        self.campo_modo_falha = _texto("Como a falha aconteceu nessa etapa (ex.: plástico "
                                       "rasgado deixou entrar umidade)")
        coluna.addLayout(_formulario([
            ("Onde nasceu", self.campo_etapa_ocorrencia),
            ("Onde foi percebido", self.campo_etapa_deteccao),
            ("Modo de falha", self.campo_modo_falha)]))
        coluna.addStretch(1)
        return aba

    def _aba_d5(self) -> QWidget:
        aba, coluna = self._aba("D5")
        caixa_ishikawa = QGroupBox("Ishikawa — espinha de peixe (6M)")
        dentro = QVBoxLayout(caixa_ishikawa)
        dentro.addWidget(_ajuda("ishikawa"))
        self.ishikawa = DiagramaIshikawa()
        dentro.addWidget(self.ishikawa, 1)
        coluna.addWidget(caixa_ishikawa, 3)
        coluna.addWidget(_ajuda("porques"))
        faixa = QHBoxLayout()
        self.porques_ocorrencia, caixa_oc, self.campo_causa_ocorrencia = self._porques(
            "Ocorrência — por que aconteceu?")
        self.porques_deteccao, caixa_de, self.campo_causa_deteccao = self._porques(
            "Detecção — por que ninguém percebeu antes?")
        faixa.addWidget(caixa_oc, 1)
        faixa.addWidget(caixa_de, 1)
        coluna.addLayout(faixa, 2)
        return aba

    @staticmethod
    def _porques(titulo: str) -> tuple[list[QLineEdit], QGroupBox, QLineEdit]:
        caixa = QGroupBox(titulo)
        grade = QGridLayout(caixa)
        campos = []
        for numero in range(QUANTOS_PORQUES):
            grade.addWidget(QLabel(f"{numero + 1}º Por quê?"), numero, 0, Qt.AlignRight)
            campo = QLineEdit()
            campos.append(campo)
            grade.addWidget(campo, numero, 1)
        causa = QLineEdit(placeholderText="A causa raiz a que se chegou")
        rotulo = QLabel("Causa raiz", objectName="nome_cartao")
        grade.addWidget(rotulo, QUANTOS_PORQUES, 0, Qt.AlignRight)
        grade.addWidget(causa, QUANTOS_PORQUES, 1)
        return campos, caixa, causa

    def _aba_d6(self) -> QWidget:
        aba, coluna = self._aba("D6")
        self.tabela = QTableWidget(LINHAS_TAREFAS, len(COLUNAS_TAREFAS))
        self.tabela.setHorizontalHeaderLabels(COLUNAS_TAREFAS)
        self.tabela.verticalHeader().setVisible(False)
        cabecalho = self.tabela.horizontalHeader()
        # "O que fazer" estica; as outras têm largura fixa (primeiro o modo, depois a largura)
        cabecalho.setSectionResizeMode(QHeaderView.Fixed)
        cabecalho.setSectionResizeMode(0, QHeaderView.Stretch)
        for coluna_fixa, largura in ((COL_TIPO, 170), (2, 230), (COL_PRAZO, 140),
                                     (COL_CUSTO, 140), (COL_CONCLUIDA, 150)):
            self.tabela.setColumnWidth(coluna_fixa, largura)
        self.tipos: list[QComboBox] = []
        for linha in range(LINHAS_TAREFAS):
            tipo = _lista(TIPOS_ACAO)
            self.tipos.append(tipo)
            self.tabela.setCellWidget(linha, COL_TIPO, tipo)
        self.tabela.setToolTip("Datas em dd/mm/aaaa; custo em reais (ex.: 350,00).")
        coluna.addWidget(self.tabela, 1)
        self.rotulo_custo = QLabel(objectName="nome_cartao", alignment=Qt.AlignRight)
        coluna.addWidget(self.rotulo_custo)
        return aba

    def _aba_d7(self) -> QWidget:
        aba, coluna = self._aba("D7")
        caixa = QGroupBox("O que foi atualizado")
        grade = QGridLayout(caixa)
        self.caixas_padronizar: dict[str, QCheckBox] = {}
        for indice, (chave, texto) in enumerate(PADRONIZAR):
            marcar = QCheckBox(texto)
            self.caixas_padronizar[chave] = marcar
            grade.addWidget(marcar, indice // 2, indice % 2)
        coluna.addWidget(caixa)
        self.campo_padronizar = _texto("Quais documentos mudaram (código e revisão) e onde a "
                                       "solução também vale")
        coluna.addLayout(_formulario([("Detalhes", self.campo_padronizar)]))
        coluna.addStretch(1)
        return aba

    def _aba_d8(self) -> QWidget:
        aba, coluna = self._aba("D8")
        self.rotulo_verificar = QLabel(objectName="nome_cartao")
        self.campo_eficacia = _texto("O que foi conferido (lotes, datas, se o problema voltou)")
        self.campo_resultado = _lista(RESULTADOS_EFICACIA)
        self.campo_encerrada = CampoData()
        self.campo_encerrada.setToolTip("Preencha quando a ação for encerrada.")
        coluna.addLayout(_formulario([
            ("Verificar a partir de", self.rotulo_verificar),
            ("Verificação", self.campo_eficacia),
            ("Resultado", self.campo_resultado),
            ("Encerrada em", self.campo_encerrada)]))
        # Fase 0.5: o que se aprendeu vira lição aprendida (aparece nas RNCs do mesmo defeito)
        self.botao_licao = QPushButton("Registrar lição aprendida")
        self.botao_licao.setToolTip("Guarda o que se aprendeu com esta ação; ela aparece para "
                                    "quem lançar uma RNC com o mesmo defeito.")
        self.botao_licao.clicked.connect(self.abrir_licao)
        linha_licao = QHBoxLayout()
        linha_licao.addWidget(self.botao_licao)
        linha_licao.addStretch(1)
        coluna.addLayout(linha_licao)
        coluna.addStretch(1)
        return aba

    def _licoes(self) -> list:
        return self.repo.licoes_da_acao(self.acao.id) if self.acao.id else []

    def _mostrar_licao(self) -> None:
        licoes = self._licoes()
        self.botao_licao.setText("Abrir lição aprendida" if licoes
                                 else "Registrar lição aprendida")
        self.botao_licao.setVisible(self.pode_editar or bool(licoes))

    def abrir_licao(self) -> None:
        """Abre a lição desta ação ou cria uma já preenchida (a ação é gravada antes)."""
        if self.pode_editar:
            acao, erros = self.ler()
            erros += [e for e in conferir(acao) if e not in erros]
            if erros:
                self.mostrar_erros(erros)
                return
            try:
                self.acao = self.repo.salvar_acao(acao)
            except ErroDeValidacao as erro:
                self.mostrar_erros(erro.mensagens)
                return
            self.rotulo_numero.setText(numero_por_extenso(self.acao.numero))
            self.botao_excluir.setVisible(True)
        licoes = self._licoes()
        if licoes:
            licao = licoes[0]
        else:
            rncs = [self.repo.obter_rnc(i) for i in self.acao.rnc_ids]
            defeitos = [r.defeito for r in rncs if r and r.defeito]
            licao = da_acao(self.acao, max(set(defeitos), key=defeitos.count) if defeitos
                            else None, getpass.getuser(), datetime.date.today())
        ficha = JanelaLicao(self.repo, licao, self.pode_editar, parent=self)
        self.ultima_licao = ficha
        ficha.exec()
        self._mostrar_licao()

    # --- Preencher e ler ---------------------------------------------------------------------

    def _preencher(self, a: AcaoCorretiva) -> None:
        self.campo_titulo.setText(a.titulo)
        self.campo_aberta.setText(f"{a.aberta_em:%d/%m/%Y %H:%M}" if a.aberta_em else "")
        self.campo_problema.setPlainText(a.problema)
        self.campo_abrangencia.setPlainText(a.abrangencia)
        self._listar_rncs(a.rnc_ids)
        self.lista_equipe.clear()
        self.lista_equipe.addItems(a.equipe)
        self.campo_contencao.setPlainText(a.contencao)
        self.campo_contencao_feita.setText(_data_para_tela(
            a.contencao_feita_em.date() if a.contencao_feita_em else None))
        _escolher(self.campo_etapa_ocorrencia, a.etapa_ocorrencia)
        _escolher(self.campo_etapa_deteccao, a.etapa_deteccao)
        self.campo_modo_falha.setPlainText(a.modo_falha)
        self.ishikawa.preencher(a.ishikawa)
        for campos, textos in ((self.porques_ocorrencia, a.porques_ocorrencia),
                               (self.porques_deteccao, a.porques_deteccao)):
            for campo, texto in zip(campos, textos + [""] * QUANTOS_PORQUES, strict=False):
                campo.setText(texto)
        self.campo_causa_ocorrencia.setText(a.causa_ocorrencia)
        self.campo_causa_deteccao.setText(a.causa_deteccao)
        for linha, tarefa in enumerate(a.tarefas[:LINHAS_TAREFAS]):
            textos = {0: tarefa.descricao, 2: tarefa.responsavel,
                      COL_PRAZO: _data_para_tela(tarefa.prazo),
                      COL_CUSTO: reais_para_tela(tarefa.custo),
                      COL_CONCLUIDA: _data_para_tela(tarefa.concluida_em)}
            for coluna, texto in textos.items():
                item = QTableWidgetItem(texto)
                if coluna == COL_CUSTO:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tabela.setItem(linha, coluna, item)
            _escolher(self.tipos[linha], tarefa.tipo)
        for chave, caixa in self.caixas_padronizar.items():
            caixa.setChecked(chave in a.padronizar)
        self.campo_padronizar.setPlainText(a.padronizar_texto)
        self.campo_eficacia.setPlainText(a.eficacia_texto)
        _escolher(self.campo_resultado, a.eficacia_resultado)
        self.campo_encerrada.setText(_data_para_tela(a.encerrada_em))

    def _listar_rncs(self, marcadas: list[int]) -> None:
        """Todas as RNCs fora da Lixeira; as desta ação marcadas e no topo."""
        self.lista_rncs.clear()
        rncs = self.repo.listar_rncs()
        rncs.sort(key=lambda r: r.id not in marcadas)
        for rnc in rncs:
            item = QListWidgetItem(descrever_rnc(rnc))
            item.setData(Qt.UserRole, rnc.id)
            item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if rnc.id in marcadas else Qt.Unchecked)
            self.lista_rncs.addItem(item)

    def rncs_marcadas(self) -> list[int]:
        return [self.lista_rncs.item(n).data(Qt.UserRole) for n in range(self.lista_rncs.count())
                if self.lista_rncs.item(n).checkState() == Qt.Checked]

    def _celula(self, linha: int, coluna: int) -> str:
        item = self.tabela.item(linha, coluna)
        return item.text() if item else ""

    def ler(self) -> tuple[AcaoCorretiva, list[str]]:
        erros: list[str] = []

        def dia(texto: str, nome: str):
            try:
                return _data_do_texto(texto)
            except ValueError:
                erros.append(f"{nome}: data inválida, use dd/mm/aaaa.")
                return None

        aberta = self.acao.aberta_em
        texto_aberta = self.campo_aberta.text().strip()
        if texto_aberta:
            try:
                aberta = datetime.datetime.strptime(texto_aberta, "%d/%m/%Y %H:%M")
            except ValueError:
                erros.append("Aberta em: use dd/mm/aaaa hh:mm.")
        tarefas = []
        for linha in range(LINHAS_TAREFAS):
            try:
                custo = reais_do_texto(self._celula(linha, COL_CUSTO))
            except ValueError:
                custo = None
                erros.append(f"Ação {linha + 1} do D6: custo só com números (ex.: 350,00).")
            tarefa = Tarefa(
                descricao=self._celula(linha, 0), tipo=self.tipos[linha].currentData(),
                responsavel=self._celula(linha, 2),
                prazo=dia(self._celula(linha, COL_PRAZO), f"Prazo da ação {linha + 1}"),
                custo=custo,
                concluida_em=dia(self._celula(linha, COL_CONCLUIDA),
                                 f"Conclusão da ação {linha + 1}"))
            if not tarefa.vazia():
                tarefas.append(tarefa)
        feita = dia(self.campo_contencao_feita.text(), "Contenção feita em")
        acao = AcaoCorretiva(
            rnc_ids=self.rncs_marcadas(), numero=self.acao.numero, aberta_em=aberta,
            titulo=self.campo_titulo.text(), problema=self.campo_problema.toPlainText(),
            abrangencia=self.campo_abrangencia.toPlainText(),
            equipe=[self.lista_equipe.item(n).text() for n in range(self.lista_equipe.count())],
            contencao=self.campo_contencao.toPlainText(),
            contencao_feita_em=(datetime.datetime.combine(feita, datetime.time())
                                if feita else None),
            etapa_ocorrencia=self.campo_etapa_ocorrencia.currentData(),
            etapa_deteccao=self.campo_etapa_deteccao.currentData(),
            modo_falha=self.campo_modo_falha.toPlainText(), ishikawa=self.ishikawa.valores(),
            porques_ocorrencia=[c.text() for c in self.porques_ocorrencia],
            porques_deteccao=[c.text() for c in self.porques_deteccao],
            causa_ocorrencia=self.campo_causa_ocorrencia.text(),
            causa_deteccao=self.campo_causa_deteccao.text(), tarefas=tarefas,
            padronizar=[c for c, caixa in self.caixas_padronizar.items() if caixa.isChecked()],
            padronizar_texto=self.campo_padronizar.toPlainText(),
            eficacia_texto=self.campo_eficacia.toPlainText(),
            eficacia_resultado=self.campo_resultado.currentData(),
            encerrada_em=dia(self.campo_encerrada.text(), "Encerrada em"),
            lancado_por=self.acao.lancado_por, criado_em=self.acao.criado_em, id=self.acao.id,
            versao=self.acao.versao)
        # porquês vazios no fim não contam
        for lista in (acao.porques_ocorrencia, acao.porques_deteccao):
            while lista and not lista[-1].strip():
                lista.pop()
        return acao, erros

    # --- Equipe ------------------------------------------------------------------------------

    def adicionar_pessoa(self) -> None:
        nome = " ".join(self.campo_pessoa.text().split())
        if not nome or not self.pode_editar:
            return
        atuais = [self.lista_equipe.item(n).text().casefold()
                  for n in range(self.lista_equipe.count())]
        if nome.casefold() not in atuais:
            self.lista_equipe.addItem(nome)
        self.campo_pessoa.clear()
        self._atualizar()

    def tirar_pessoa(self) -> None:
        linha = self.lista_equipe.currentRow()
        if linha >= 0 and self.pode_editar:
            self.lista_equipe.takeItem(linha)
            self._atualizar()

    # --- Avisos ------------------------------------------------------------------------------

    def _ligar_atualizacoes(self) -> None:
        for campo in (self.campo_problema, self.campo_contencao):
            campo.textChanged.connect(self._atualizar)
        for campo in (self.campo_causa_ocorrencia, self.campo_causa_deteccao, self.campo_aberta,
                      self.campo_encerrada.campo):
            campo.textChanged.connect(self._atualizar)
        self.campo_resultado.currentIndexChanged.connect(self._atualizar)
        self.tabela.itemChanged.connect(self._atualizar)
        self.lista_rncs.itemChanged.connect(self._atualizar)

    def _atualizar(self, *_args) -> None:
        """Situação, prazos, custo total, cabeça do Ishikawa e os avisos amarelos."""
        acao, _ = self.ler()
        self.ishikawa.definir_problema(acao.titulo or acao.problema)
        self.rotulo_situacao.setText(f"Situação: {situacao(acao)}")
        prazo = prazo_contencao(acao)
        self.rotulo_prazo_contencao.setText(
            f"até {prazo:%d/%m/%Y %H:%M} (24 h depois da abertura)" if prazo else "")
        verificar = verificar_eficacia_em(acao)
        self.rotulo_verificar.setText(
            f"{verificar:%d/%m/%Y} (90 dias depois da última ação concluída)" if verificar
            else "—")
        total = custo_total(acao)
        self.rotulo_custo.setText(f"Custo total: {reais_para_tela(total, com_rs=True)}"
                                  if total is not None else "Custo total: —")
        faltas = pendencias(acao) if self.pode_editar else []
        self.pendentes.setText("⚠ Falta (não impede salvar): " + "  ·  ".join(faltas)
                               if faltas else "")
        self.pendentes.setVisible(bool(faltas))

    def mostrar_erros(self, erros: list[str]) -> None:
        self.erros.setText("\n".join(f"✖ {erro}" for erro in erros))
        self.erros.setVisible(bool(erros))

    # --- Modo e gravação ---------------------------------------------------------------------

    def _aplicar_modo(self) -> None:
        travado = not self.pode_editar
        for campo in (self.campo_titulo, self.campo_aberta, self.campo_pessoa,
                      self.campo_causa_ocorrencia, self.campo_causa_deteccao,
                      *self.porques_ocorrencia, *self.porques_deteccao):
            campo.setReadOnly(travado)
        for campo in (self.campo_problema, self.campo_abrangencia, self.campo_contencao,
                      self.campo_modo_falha, self.campo_padronizar, self.campo_eficacia):
            campo.setReadOnly(travado)
        for campo in (self.campo_contencao_feita, self.campo_encerrada):
            campo.travar(travado)
        self.ishikawa.travar(travado)
        for caixa in (self.campo_etapa_ocorrencia, self.campo_etapa_deteccao,
                      self.campo_resultado, *self.tipos, *self.caixas_padronizar.values()):
            caixa.setEnabled(not travado)
        self.lista_rncs.setEnabled(not travado)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers if travado
                                    else QAbstractItemView.AllEditTriggers)
        for botao in (self.botao_salvar, self.botao_pessoa, self.botao_tirar):
            botao.setVisible(not travado)
        self.botao_excluir.setVisible(not travado and self.acao.id is not None)
        if travado:
            self.setWindowTitle(f"{self.windowTitle()} — SOMENTE CONSULTA")

    def salvar(self) -> bool:
        if not self.pode_editar:
            return False
        acao, erros = self.ler()
        erros += [e for e in conferir(acao) if e not in erros]
        if erros:
            self.mostrar_erros(erros)
            return False
        try:
            self.acao = self.repo.salvar_acao(acao)
        except ErroDeValidacao as erro:
            self.mostrar_erros(erro.mensagens)
            return False
        self.accept()
        return True

    def excluir(self) -> None:
        if self.acao.id is None or not self.pode_editar:
            return
        resposta = QMessageBox.question(
            self, "Mandar para a Lixeira",
            f"Mandar a ação {numero_por_extenso(self.acao.numero)} para a Lixeira?\n\n"
            "Dá para restaurar depois.")
        if resposta != QMessageBox.Yes:
            return
        try:
            self.repo.excluir_acao(self.acao.id, getpass.getuser())
        except ErroDeValidacao as erro:
            self.mostrar_erros(erro.mensagens)
            return
        self.accept()
