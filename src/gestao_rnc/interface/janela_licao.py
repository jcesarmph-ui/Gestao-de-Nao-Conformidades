"""Ficha da lição aprendida e a leitura das lições de um defeito — fase 0.5."""

import datetime
import getpass
import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface.estilo import CORES, estilo
from gestao_rnc.interface.janela_devolucao import CampoData, _data_do_texto, _data_para_tela
from gestao_rnc.interface.tema_icones import por_icone
from gestao_rnc.regras.acao_corretiva import numero_por_extenso as numero_ac
from gestao_rnc.regras.codigos import DEFEITOS, defeito_por_extenso
from gestao_rnc.regras.licao import AJUDA, Licao, conferir, pendencias


def _texto(dica: str) -> QPlainTextEdit:
    campo = QPlainTextEdit()
    campo.setPlaceholderText(dica)
    campo.setMinimumHeight(100)
    return campo


class JanelaLicao(QDialog):
    def __init__(self, repo: Repositorio, licao: Licao | None = None,
                 pode_editar: bool = True, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.pode_editar = pode_editar and not repo.modo_consulta
        self.licao = licao or Licao(autor=getpass.getuser(), data=datetime.date.today())
        nova = self.licao.id is None
        self.setWindowTitle("Lição aprendida" + (" — nova" if nova else ""))
        self.setStyleSheet(estilo())
        self.setMinimumSize(1100, 820)

        self.campo_titulo = QLineEdit(placeholderText="Em poucas palavras "
                                                      "(ex.: Sobras oxidam sem FIFO)")
        self.campo_defeito = QComboBox()
        self.campo_defeito.addItem("— escolha —", None)
        for codigo, _nome in DEFEITOS:
            self.campo_defeito.addItem(defeito_por_extenso(codigo), codigo)
        self.campo_data = CampoData()
        acao = repo.obter_acao(self.licao.acao_id) if self.licao.acao_id else None
        origem = QLabel(numero_ac(acao.numero) + f" — {acao.titulo}" if acao
                        else "— (lançada sem ação corretiva)", objectName="dica")
        self.campo_aconteceu = _texto("O que aconteceu (o problema, com fatos)")
        self.campo_causa = _texto("Por que aconteceu (a causa raiz)")
        self.campo_aprendizado = _texto("O que aprendemos — a regra que todos devem saber "
                                        "(ex.: sobra parada mais de 60 dias precisa ser "
                                        "inspecionada antes de vender)")
        self.campo_mudou = _texto("O que mudou no jeito de trabalhar (documentos, "
                                  "treinamento, dispositivos)")
        caixa = QGroupBox("Lição aprendida")
        formulario = QFormLayout(caixa)
        formulario.setLabelAlignment(Qt.AlignRight | Qt.AlignTop)
        formulario.setVerticalSpacing(10)
        for rotulo, campo in (("Título", self.campo_titulo), ("Defeito", self.campo_defeito),
                              ("Data", self.campo_data), ("Ação corretiva", origem),
                              ("O que aconteceu", self.campo_aconteceu),
                              ("Causa", self.campo_causa),
                              ("O que aprendemos", self.campo_aprendizado),
                              ("O que mudou", self.campo_mudou)):
            formulario.addRow(rotulo, campo)

        tela = QVBoxLayout(self)
        tela.addWidget(QLabel(AJUDA, objectName="dica", wordWrap=True))
        tela.addWidget(caixa, 1)
        self.erros = QLabel(objectName="erro", wordWrap=True)
        self.pendentes = QLabel(objectName="avisos", wordWrap=True)
        for rotulo in (self.erros, self.pendentes):
            rotulo.hide()
            tela.addWidget(rotulo)
        botoes = QHBoxLayout()
        self.botao_excluir = QPushButton("Mandar para a Lixeira")
        por_icone(self.botao_excluir, "delete", CORES["titulo"])
        self.botao_excluir.clicked.connect(self.excluir)
        botoes.addWidget(self.botao_excluir)
        botoes.addWidget(QLabel(f"Lançado por {self.licao.autor}", objectName="dica"))
        botoes.addStretch(1)
        self.botao_cancelar = QPushButton("Cancelar" if self.pode_editar else "Fechar")
        self.botao_cancelar.clicked.connect(self.reject)
        botoes.addWidget(self.botao_cancelar)
        self.botao_salvar = QPushButton("SALVAR", objectName="principal")
        self.botao_salvar.setMinimumWidth(240)
        self.botao_salvar.clicked.connect(self.salvar)
        botoes.addWidget(self.botao_salvar)
        tela.addLayout(botoes)

        self._preencher(self.licao)
        self._aplicar_modo()
        self.campo_aprendizado.textChanged.connect(self._mostrar_pendencias)
        self.campo_defeito.currentIndexChanged.connect(self._mostrar_pendencias)
        self._mostrar_pendencias()

    def _preencher(self, li: Licao) -> None:
        self.campo_titulo.setText(li.titulo)
        indice = self.campo_defeito.findData(li.defeito) if li.defeito else 0
        self.campo_defeito.setCurrentIndex(max(indice, 0))
        self.campo_data.setText(_data_para_tela(li.data))
        self.campo_aconteceu.setPlainText(li.o_que_aconteceu)
        self.campo_causa.setPlainText(li.causa)
        self.campo_aprendizado.setPlainText(li.aprendizado)
        self.campo_mudou.setPlainText(li.o_que_mudou)

    def ler(self) -> tuple[Licao, list[str]]:
        erros = []
        try:
            data = _data_do_texto(self.campo_data.text())
        except ValueError:
            data = None
            erros.append("Data inválida, use dd/mm/aaaa.")
        base = self.licao
        licao = Licao(
            titulo=self.campo_titulo.text(), defeito=self.campo_defeito.currentData(),
            acao_id=base.acao_id, data=data,
            o_que_aconteceu=self.campo_aconteceu.toPlainText(),
            causa=self.campo_causa.toPlainText(),
            aprendizado=self.campo_aprendizado.toPlainText(),
            o_que_mudou=self.campo_mudou.toPlainText(), autor=base.autor,
            criado_em=base.criado_em, id=base.id, versao=base.versao)
        return licao, erros

    def _mostrar_pendencias(self, *_args) -> None:
        licao, _ = self.ler()
        faltas = pendencias(licao) if self.pode_editar else []
        self.pendentes.setText("⚠ Falta (não impede salvar): " + ", ".join(faltas)
                               if faltas else "")
        self.pendentes.setVisible(bool(faltas))

    def _aplicar_modo(self) -> None:
        travado = not self.pode_editar
        self.campo_titulo.setReadOnly(travado)
        for campo in (self.campo_aconteceu, self.campo_causa, self.campo_aprendizado,
                      self.campo_mudou):
            campo.setReadOnly(travado)
        self.campo_data.travar(travado)
        self.campo_defeito.setEnabled(not travado)
        self.botao_salvar.setVisible(not travado)
        self.botao_excluir.setVisible(not travado and self.licao.id is not None)
        if travado:
            self.setWindowTitle(f"{self.windowTitle()} — SOMENTE CONSULTA")

    def mostrar_erros(self, erros: list[str]) -> None:
        self.erros.setText("\n".join(f"✖ {erro}" for erro in erros))
        self.erros.setVisible(bool(erros))

    def salvar(self) -> bool:
        if not self.pode_editar:
            return False
        licao, erros = self.ler()
        erros += conferir(licao)
        if erros:
            self.mostrar_erros(erros)
            return False
        try:
            self.licao = self.repo.salvar_licao(licao)
        except ErroDeValidacao as erro:
            self.mostrar_erros(erro.mensagens)
            return False
        self.accept()
        return True

    def excluir(self) -> None:
        if self.licao.id is None or not self.pode_editar:
            return
        if QMessageBox.question(self, "Mandar para a Lixeira",
                                "Mandar esta lição para a Lixeira?\n\nDá para restaurar "
                                "depois.") != QMessageBox.Yes:
            return
        try:
            self.repo.excluir_licao(self.licao.id, getpass.getuser())
        except ErroDeValidacao as erro:
            self.mostrar_erros(erro.mensagens)
            return
        self.accept()


def licoes_em_html(licoes: list[Licao]) -> str:
    """Texto para ler as lições de um defeito (na RNC), uma embaixo da outra."""
    partes = []
    for li in licoes:
        def bloco(rotulo: str, texto: str) -> str:
            if not texto.strip():
                return ""
            corpo = html.escape(texto).replace("\n", "<br>")
            return f"<p><b>{rotulo}:</b><br>{corpo}</p>"
        quando = f"{li.data:%d/%m/%Y}" if li.data else ""
        partes.append(
            f"<h3>{html.escape(li.titulo)}</h3>"
            f"<p><i>{html.escape(defeito_por_extenso(li.defeito))} — {quando}</i></p>"
            + bloco("O que aprendemos", li.aprendizado) + bloco("O que aconteceu",
                                                                li.o_que_aconteceu)
            + bloco("Causa", li.causa) + bloco("O que mudou", li.o_que_mudou))
    return "<hr>".join(partes)


class JanelaLicoesDoDefeito(QDialog):
    """Só leitura: as lições já registradas para o defeito escolhido na RNC."""

    def __init__(self, licoes: list[Licao], defeito: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"Lições aprendidas — {defeito_por_extenso(defeito)}")
        self.setStyleSheet(estilo())
        self.setMinimumSize(900, 640)
        tela = QVBoxLayout(self)
        self.texto = QTextBrowser()
        self.texto.setHtml(licoes_em_html(licoes))
        tela.addWidget(self.texto, 1)
        fechar = QPushButton("Fechar")
        fechar.clicked.connect(self.accept)
        linha = QHBoxLayout()
        linha.addStretch(1)
        linha.addWidget(fechar)
        tela.addLayout(linha)
