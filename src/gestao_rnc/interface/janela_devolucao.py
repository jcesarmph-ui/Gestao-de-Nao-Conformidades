"""Ficha da devolução (RQ66 rev.01) ligada a uma RNC — fase 0.3.

Seis caixas em três faixas: Recebimento | Notas e pesagem, Análise | Disposição da diretoria,
Faturamento | Comentários do financeiro. Tudo opcional; só número impossível é erro (vermelho) e
a soma do peso líquido diferente da quantidade é aviso amarelo. Só a Qualidade lança.
"""

import datetime
import getpass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface.componentes import BotaoCalendario
from gestao_rnc.interface.estilo import estilo
from gestao_rnc.regras.codigos import defeito_por_extenso
from gestao_rnc.regras.devolucao import (
    FATURAMENTO,
    LINHAS_PESAGEM,
    Devolucao,
    Pesagem,
    avisos,
    conferir,
    numero_por_extenso,
    soma_liquido,
)
from gestao_rnc.regras.rnc import Rnc, kg_do_texto, kg_para_tela

COLUNAS_PESAGEM = ["NF MG", "Vol. / OF", "Bruto (kg)", "Tara (kg)", "Líquido (kg)"]
COLUNA_LIQUIDO = 4


def _data_para_tela(dia: datetime.date | None) -> str:
    return dia.strftime("%d/%m/%Y") if dia else ""


def _data_do_texto(texto: str) -> datetime.date | None:
    """dd/mm/aaaa → data; vazio → None; inválido → ValueError."""
    texto = texto.strip()
    if not texto:
        return None
    return datetime.datetime.strptime(texto, "%d/%m/%Y").date()


class CampoData(QWidget):
    """Campo de data dd/mm/aaaa com o ícone de calendário ao lado (padrão do usuário)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.campo = QLineEdit(placeholderText="dd/mm/aaaa")
        self.botao = BotaoCalendario(self.campo)
        linha = QHBoxLayout(self)
        linha.setContentsMargins(0, 0, 0, 0)
        linha.addWidget(self.campo, 1)
        linha.addWidget(self.botao)

    def text(self) -> str:
        return self.campo.text()

    def setText(self, texto: str) -> None:  # noqa: N802 — mesmo nome do Qt
        self.campo.setText(texto)

    def travar(self, travado: bool) -> None:
        self.campo.setReadOnly(travado)
        self.botao.setVisible(not travado)


class ResponsavelEData(QWidget):
    """"Responsável" e "Data" lado a lado (usado em Análise, Diretoria e Faturamento)."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.responsavel = QLineEdit(placeholderText="Nome")
        self.data = CampoData()
        linha = QHBoxLayout(self)
        linha.setContentsMargins(0, 0, 0, 0)
        linha.addWidget(self.responsavel, 3)
        linha.addWidget(QLabel("Data"))
        linha.addWidget(self.data, 2)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)  # não estica para baixo


class JanelaDevolucao(QDialog):
    def __init__(self, repo: Repositorio, rnc: Rnc, pode_editar: bool = True,
                 parent: QWidget | None = None,
                 agora: datetime.datetime | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.rnc = rnc
        self.pode_editar = pode_editar and not repo.modo_consulta
        agora = agora or datetime.datetime.now()
        self.devolucao = repo.obter_devolucao(rnc.id) or Devolucao(
            rnc_id=rnc.id, numero=repo.proximo_rrdm(agora.year), lancado_por=getpass.getuser(),
            quantidade_kg=rnc.quantidade_kg, nf_cliente=rnc.nf)
        nova = self.devolucao.id is None
        self.setWindowTitle(f"Devolução {numero_por_extenso(self.devolucao.numero)} — "
                            f"RNC {rnc.numero}" + (" — nova" if nova else ""))
        self.setStyleSheet(estilo())
        self.setMinimumWidth(1250)

        # --- Recebimento
        self.rotulo_numero = QLabel(numero_por_extenso(self.devolucao.numero),
                                    objectName="numero_rnc")
        self.rotulo_numero.setToolTip("Número dado pelo programa (Registro de Recebimento de "
                                      "Devolução de Materiais).")
        self.campo_nf = QLineEdit(placeholderText="NF de devolução do cliente")
        self.campo_quantidade = QLineEdit(placeholderText="Ex.: 1.500")
        self.campo_recebida = CampoData()
        self.campo_autorizado = QLineEdit()
        self.campo_motorista = QLineEdit()
        recebimento = self._caixa("Recebimento", [
            ("Nº", self.rotulo_numero),
            ("RNC", QLabel(f"{rnc.numero}", objectName="nome_cartao")),
            ("Cliente", QLabel(rnc.cliente or "—")),
            ("Motivo (defeito da RNC)", QLabel(defeito_por_extenso(rnc.defeito) or "—")),
            ("Nº da NF do cliente", self.campo_nf),
            ("Quantidade (kg)", self.campo_quantidade),
            ("Recebida em", self.campo_recebida),
            ("Autorizado por", self.campo_autorizado),
            ("Motorista", self.campo_motorista),
        ])

        # --- Notas e pesagem
        self.tabela = QTableWidget(LINHAS_PESAGEM, len(COLUNAS_PESAGEM))
        self.tabela.setHorizontalHeaderLabels(COLUNAS_PESAGEM)
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for linha in range(LINHAS_PESAGEM):
            liquido = QTableWidgetItem("")
            liquido.setFlags(Qt.ItemIsEnabled)  # calculado: bruto − tara
            liquido.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.tabela.setItem(linha, COLUNA_LIQUIDO, liquido)
        self.tabela.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tabela.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tabela.setToolTip("Peso bruto e tara em kg; o líquido o programa calcula.")
        self.rotulo_soma = QLabel(objectName="nome_cartao", alignment=Qt.AlignRight)
        caixa_pesagem = QGroupBox("Notas e pesagem")
        coluna_pesagem = QVBoxLayout(caixa_pesagem)
        coluna_pesagem.addWidget(self.tabela)
        coluna_pesagem.addWidget(self.rotulo_soma)
        coluna_pesagem.addWidget(QLabel("Líquido = peso bruto − tara (o programa calcula).",
                                        objectName="dica"))
        coluna_pesagem.addStretch(1)

        # --- Análise e disposição da diretoria
        self.campo_analise = self._texto("O que foi visto ao analisar o material devolvido")
        self.analise = ResponsavelEData()
        analise = self._caixa("Análise", [("Análise", self.campo_analise),
                                          ("Responsável", self.analise)])
        self.campo_diretoria = self._texto("O que a diretoria decidiu fazer com o material")
        self.diretoria = ResponsavelEData()
        diretoria = self._caixa("Disposição da diretoria", [
            ("Disposição", self.campo_diretoria), ("Responsável", self.diretoria)])

        # --- Faturamento e financeiro
        self.caixas_faturamento: dict[str, QCheckBox] = {}
        linhas_fat = []
        for chave, texto in FATURAMENTO:
            self.caixas_faturamento[chave] = QCheckBox(texto)
            linhas_fat.append(("", self.caixas_faturamento[chave]))
        self.faturamento = ResponsavelEData()
        faturamento = self._caixa("Faturamento", linhas_fat + [("Responsável", self.faturamento)])
        self.campo_financeiro = self._texto("Comentários do financeiro")
        financeiro = self._caixa("Comentários do financeiro", [("", self.campo_financeiro)])

        conteudo = QWidget(objectName="central")  # mesmo fundo da tela (tema)
        tela = QVBoxLayout(conteudo)
        for esquerda, direita in ((recebimento, caixa_pesagem), (analise, diretoria),
                                  (faturamento, financeiro)):
            faixa = QHBoxLayout()
            faixa.addWidget(esquerda, 1)
            faixa.addWidget(direita, 1)
            tela.addLayout(faixa)
        rolagem = QScrollArea(objectName="rolagem_central", widgetResizable=True)
        rolagem.setFrameShape(QScrollArea.NoFrame)
        rolagem.setWidget(conteudo)
        principal = QVBoxLayout(self)
        principal.addWidget(rolagem, 1)
        self.erros = QLabel(objectName="erro", wordWrap=True)
        self.aviso = QLabel(objectName="avisos", wordWrap=True)
        for rotulo in (self.erros, self.aviso):
            rotulo.hide()
            principal.addWidget(rotulo)
        botoes = QHBoxLayout()
        botoes.addWidget(QLabel(f"Lançado por {self.devolucao.lancado_por}", objectName="dica"))
        botoes.addStretch(1)
        self.botao_cancelar = QPushButton("Cancelar" if self.pode_editar else "Fechar")
        self.botao_cancelar.clicked.connect(self.reject)
        botoes.addWidget(self.botao_cancelar)
        self.botao_salvar = QPushButton("SALVAR", objectName="principal")
        self.botao_salvar.setMinimumWidth(240)
        self.botao_salvar.clicked.connect(self.salvar)
        botoes.addWidget(self.botao_salvar)
        principal.addLayout(botoes)

        self._preencher(self.devolucao)
        self.tabela.itemChanged.connect(self._recalcular)
        self.campo_quantidade.textChanged.connect(self._recalcular)
        self._recalcular()
        self._aplicar_modo()

    def showEvent(self, evento) -> None:  # noqa: N802 — nome do Qt
        """A tabela fica da altura exata das 4 linhas (sem barra de rolagem)."""
        super().showEvent(evento)
        self.tabela.resizeRowsToContents()
        altura = self.tabela.horizontalHeader().height() + 4 + sum(
            self.tabela.rowHeight(n) for n in range(LINHAS_PESAGEM))
        self.tabela.setFixedHeight(altura)

    @staticmethod
    def _texto(dica: str) -> QPlainTextEdit:
        campo = QPlainTextEdit()
        campo.setPlaceholderText(dica)
        campo.setFixedHeight(90)
        return campo

    @staticmethod
    def _caixa(titulo: str, linhas: list) -> QGroupBox:
        caixa = QGroupBox(titulo)
        formulario = QFormLayout(caixa)
        formulario.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        formulario.setVerticalSpacing(8)
        formulario.setRowWrapPolicy(QFormLayout.DontWrapRows)
        formulario.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        for rotulo, campo in linhas:
            if rotulo:
                formulario.addRow(rotulo, campo)
            else:
                formulario.addRow(campo)
        return caixa

    # --- Preencher e ler -------------------------------------------------------------------

    def _preencher(self, d: Devolucao) -> None:
        self.campo_nf.setText(d.nf_cliente)
        self.campo_quantidade.setText(kg_para_tela(d.quantidade_kg))
        self.campo_recebida.setText(_data_para_tela(d.recebida_em))
        self.campo_autorizado.setText(d.autorizado_por)
        self.campo_motorista.setText(d.motorista)
        for linha, pesagem in enumerate(d.pesagens[:LINHAS_PESAGEM]):
            textos = [pesagem.nf_mg, pesagem.vol_of, kg_para_tela(pesagem.bruto_kg),
                      kg_para_tela(pesagem.tara_kg)]
            for coluna, texto in enumerate(textos):
                item = QTableWidgetItem(texto)
                if coluna >= 2:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tabela.setItem(linha, coluna, item)
        self.campo_analise.setPlainText(d.analise)
        self.analise.responsavel.setText(d.analise_responsavel)
        self.analise.data.setText(_data_para_tela(d.analise_data))
        self.campo_diretoria.setPlainText(d.disposicao_diretoria)
        self.diretoria.responsavel.setText(d.disposicao_responsavel)
        self.diretoria.data.setText(_data_para_tela(d.disposicao_data))
        for chave, caixa in self.caixas_faturamento.items():
            caixa.setChecked(getattr(d, chave))
        self.faturamento.responsavel.setText(d.faturamento_responsavel)
        self.faturamento.data.setText(_data_para_tela(d.faturamento_data))
        self.campo_financeiro.setPlainText(d.comentarios_financeiro)

    def _celula(self, linha: int, coluna: int) -> str:
        item = self.tabela.item(linha, coluna)
        return item.text() if item else ""

    def pesagens(self) -> tuple[list[Pesagem], list[str]]:
        linhas, erros = [], []
        for linha in range(LINHAS_PESAGEM):
            pesos = []
            for coluna, nome in ((2, "peso bruto"), (3, "tara")):
                try:
                    pesos.append(kg_do_texto(self._celula(linha, coluna)))
                except ValueError:
                    pesos.append(None)
                    erros.append(f"Linha {linha + 1} da pesagem: {nome} só com números.")
            linhas.append(Pesagem(self._celula(linha, 0), self._celula(linha, 1), *pesos))
        return linhas, erros

    def ler(self) -> tuple[Devolucao, list[str]]:
        erros = []

        def kg(campo, nome):
            try:
                return kg_do_texto(campo.text())
            except ValueError:
                erros.append(f"{nome}: digite só números (ex.: 1.500 ou 1.500,5).")
                return None

        def dia(campo, nome):
            try:
                return _data_do_texto(campo.text())
            except ValueError:
                erros.append(f"{nome}: data inválida, use dd/mm/aaaa.")
                return None

        pesagens, erros_pesagem = self.pesagens()
        erros += erros_pesagem
        base = self.devolucao
        devolucao = Devolucao(
            rnc_id=self.rnc.id, numero=base.numero, nf_cliente=self.campo_nf.text(),
            quantidade_kg=kg(self.campo_quantidade, "Quantidade"),
            recebida_em=dia(self.campo_recebida, "Recebida em"),
            autorizado_por=self.campo_autorizado.text(), motorista=self.campo_motorista.text(),
            pesagens=[p for p in pesagens if not p.vazia()],
            analise=self.campo_analise.toPlainText(),
            analise_responsavel=self.analise.responsavel.text(),
            analise_data=dia(self.analise.data, "Data da análise"),
            disposicao_diretoria=self.campo_diretoria.toPlainText(),
            disposicao_responsavel=self.diretoria.responsavel.text(),
            disposicao_data=dia(self.diretoria.data, "Data da disposição"),
            faturamento_responsavel=self.faturamento.responsavel.text(),
            faturamento_data=dia(self.faturamento.data, "Data do faturamento"),
            comentarios_financeiro=self.campo_financeiro.toPlainText(),
            lancado_por=base.lancado_por, criado_em=base.criado_em, id=base.id, versao=base.versao,
            **{chave: caixa.isChecked() for chave, caixa in self.caixas_faturamento.items()})
        return devolucao, erros

    # --- Contas e avisos -------------------------------------------------------------------

    def _recalcular(self, *_args) -> None:
        """Líquido de cada linha, soma e o aviso amarelo de soma diferente."""
        pesagens, _ = self.pesagens()
        self.tabela.blockSignals(True)
        for linha, pesagem in enumerate(pesagens):
            self.tabela.item(linha, COLUNA_LIQUIDO).setText(kg_para_tela(pesagem.liquido_kg))
        self.tabela.blockSignals(False)
        soma = soma_liquido(pesagens)
        self.rotulo_soma.setText(f"Soma do líquido: {kg_para_tela(soma)} kg" if soma is not None
                                 else "Soma do líquido: —")
        devolucao, _ = self.ler()
        texto = "\n".join(f"⚠ {aviso}" for aviso in avisos(devolucao))
        self.aviso.setText(texto)
        self.aviso.setVisible(bool(texto))

    def mostrar_erros(self, erros: list[str]) -> None:
        self.erros.setText("\n".join(f"✖ {erro}" for erro in erros))
        self.erros.setVisible(bool(erros))

    # --- Modo e gravação -------------------------------------------------------------------

    def _aplicar_modo(self) -> None:
        travado = not self.pode_editar
        for campo in (self.campo_nf, self.campo_quantidade, self.campo_autorizado,
                      self.campo_motorista, self.analise.responsavel,
                      self.diretoria.responsavel, self.faturamento.responsavel):
            campo.setReadOnly(travado)
        for campo in (self.campo_analise, self.campo_diretoria, self.campo_financeiro):
            campo.setReadOnly(travado)
        for campo in (self.campo_recebida, self.analise.data, self.diretoria.data,
                      self.faturamento.data):
            campo.travar(travado)
        for caixa in self.caixas_faturamento.values():
            caixa.setEnabled(not travado)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers if travado
                                    else QAbstractItemView.AllEditTriggers)
        self.botao_salvar.setVisible(not travado)
        if travado:
            self.setWindowTitle(f"{self.windowTitle()} — SOMENTE CONSULTA")

    def salvar(self) -> bool:
        if not self.pode_editar:
            return False
        devolucao, erros = self.ler()
        erros += [e for e in conferir(devolucao) if e not in erros]
        if erros:
            self.mostrar_erros(erros)
            return False
        try:
            self.devolucao = self.repo.salvar_devolucao(devolucao)
        except ErroDeValidacao as erro:
            self.mostrar_erros(erro.mensagens)
            return False
        self.accept()
        return True
