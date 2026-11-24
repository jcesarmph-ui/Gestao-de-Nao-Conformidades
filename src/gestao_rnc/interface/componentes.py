"""Peças de tela usadas em mais de uma parte do programa (padrão do SistemaCalibracao)."""

import datetime
import difflib

from PySide6.QtCore import QEvent, QObject, QPoint, QSize, QStringListModel, Qt, Signal
from PySide6.QtGui import QColor, QTextCharFormat
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractItemView,
    QAbstractScrollArea,
    QAbstractSpinBox,
    QApplication,
    QCalendarWidget,
    QComboBox,
    QCompleter,
    QDialog,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTabBar,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QWidget,
)

from gestao_rnc.interface.estilo import CORES, estilo
from gestao_rnc.interface.tema_icones import por_icone
from gestao_rnc.regras.padronizacao import chave


class FiltroRodaDoMouse(QObject):
    """A roda do mouse só rola a tela: nunca troca opção, data ou aba (padrão do usuário).

    Em cima de lista de opções, campo de data/número ou barra de abas, a rolagem vai para quem
    está por trás (a tabela ou a página). Também põe a mãozinha em tudo o que é clicável e
    impede que Enter/Esc fechem uma janela com coisa digitada.
    """

    SEM_RODA = (QComboBox, QAbstractSpinBox, QTabBar)
    CLICAVEIS = (QAbstractButton, QComboBox, QTabBar)
    ENTER = (Qt.Key_Return, Qt.Key_Enter)

    def eventFilter(self, objeto, evento) -> bool:  # noqa: N802 — nome exigido pelo Qt
        if (evento.type() in (QEvent.Polish, QEvent.EnabledChange)
                and isinstance(objeto, self.CLICAVEIS)):
            objeto.setCursor(Qt.PointingHandCursor if objeto.isEnabled() else Qt.ArrowCursor)
        if evento.type() == QEvent.KeyPress and self._tecla_de_fechar(objeto, evento):
            return True
        if (evento.type() == QEvent.Wheel and evento.modifiers() & Qt.ShiftModifier
                and self._rolar_para_o_lado(objeto, evento)):
            return True
        if evento.type() == QEvent.Wheel and isinstance(objeto, self.SEM_RODA):
            pai = objeto.parentWidget()
            if pai is not None:
                QApplication.sendEvent(pai, evento)
            return True
        return False

    def _tecla_de_fechar(self, objeto, evento) -> bool:
        """Janela só fecha pelo X, por Salvar ou por Cancelar (Enter/Esc não fecham)."""
        if evento.key() == Qt.Key_Escape:
            return isinstance(objeto, QDialog)
        return evento.key() in self.ENTER and isinstance(objeto, (QDialog, QPushButton))

    @staticmethod
    def _rolar_para_o_lado(objeto, evento) -> bool:
        """Shift + roda = rolar para os lados, na primeira área com barra horizontal."""
        passo = evento.angleDelta().y() or evento.angleDelta().x()
        widget = objeto if isinstance(objeto, QWidget) else None
        while widget is not None:
            if isinstance(widget, QAbstractScrollArea):
                barra = widget.horizontalScrollBar()
                if barra.maximum() > barra.minimum():
                    barra.setValue(barra.value() - round(passo / 120 * barra.singleStep() * 3))
                    return True
            widget = widget.parentWidget()
        return False


def instalar_filtro_roda() -> None:
    """Liga o filtro para o programa inteiro (janelas e diálogos), uma vez só."""
    app = QApplication.instance()
    if app is not None and not hasattr(app, "_filtro_roda"):
        app._filtro_roda = FiltroRodaDoMouse(app)
        app.installEventFilter(app._filtro_roda)


class RotuloClicavel(QLabel):
    """Texto que responde ao clique (ex.: o modo no canto, que pede a edição)."""

    clicado = Signal()

    def mousePressEvent(self, evento) -> None:  # noqa: N802 — nome exigido pelo Qt
        if evento.button() == Qt.LeftButton:
            self.clicado.emit()
        super().mousePressEvent(evento)


def tabela_somente_leitura(colunas: list[str]) -> QTableWidget:
    """Lista em que a linha inteira é clicável (clareia com o mouse) e sempre abre o item."""
    tabela = QTableWidget(0, len(colunas))
    tabela.setHorizontalHeaderLabels(colunas)
    tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
    tabela.setSelectionMode(QAbstractItemView.SingleSelection)
    tabela.verticalHeader().setVisible(False)
    tabela.setProperty("clicavel", "true")
    tabela.setMouseTracking(True)
    tabela.viewport().setCursor(Qt.PointingHandCursor)
    tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    tabela.horizontalHeader().setStretchLastSection(True)
    return tabela


def celula(texto: str, dado=None) -> QTableWidgetItem:
    item = QTableWidgetItem(texto)
    if dado is not None:
        item.setData(Qt.UserRole, dado)
    return item


def calendario_do_tema(calendario: QCalendarWidget) -> None:
    """Fim de semana na mesma cor dos outros dias (vermelho é só para erro), sem nº da semana."""
    calendario.setVerticalHeaderFormat(QCalendarWidget.NoVerticalHeader)
    formato = QTextCharFormat()
    formato.setForeground(QColor(CORES["texto"]))
    for dia in (Qt.Saturday, Qt.Sunday):
        calendario.setWeekdayTextFormat(dia, formato)


class BotaoCalendario(QToolButton):
    """Ícone de calendário ao lado de um campo de data (dd/mm/aaaa, com ou sem hh:mm): escolher
    o dia escreve a data no campo e mantém a hora que já estava. O campo aceita digitação."""

    def __init__(self, campo: QLineEdit, parent=None) -> None:
        super().__init__(parent)
        self.campo = campo
        self.setObjectName("calendario")
        por_icone(self, "calendar_month", CORES["titulo"])
        self.setIconSize(QSize(24, 24))
        self.setToolTip("Abrir o calendário (ou digite no campo: dd/mm/aaaa hh:mm).")
        self.calendario = QCalendarWidget()
        self.calendario.setWindowFlags(Qt.Popup)
        self.calendario.setGridVisible(False)
        self.calendario.clicked.connect(self._escolheu)
        self.clicked.connect(self.abrir)

    def abrir(self) -> None:
        texto = self.campo.text().strip()
        try:
            dia = datetime.datetime.strptime(texto[:10], "%d/%m/%Y").date()
        except ValueError:
            dia = datetime.date.today()
        calendario_do_tema(self.calendario)
        self.calendario.setSelectedDate(dia)
        self.calendario.adjustSize()
        self.calendario.move(self.campo.mapToGlobal(QPoint(0, self.campo.height())))
        self.calendario.show()

    def _escolheu(self, data) -> None:
        hora = self.campo.text().strip()[10:].strip()
        texto = data.toPython().strftime("%d/%m/%Y")
        self.campo.setText(f"{texto} {hora}" if hora else texto)
        self.calendario.hide()


class CampoComSugestoes(QLineEdit):
    """Campo com sugestões enquanto se digita, como a pesquisa do Google (padrão do usuário):
    mostra os nomes já usados que têm o que foi digitado em qualquer parte, sem ligar para
    maiúsculas nem acentos. Clicar (ou Enter) escreve o nome do jeito certo. Nome novo é aceito,
    mas a tela avisa (amarelo) e pergunta ao salvar. Copiado do SistemaCalibracao."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.opcoes: list[str] = []
        self._modelo = QStringListModel(self)
        self.sugestoes = QCompleter(self._modelo, self)
        self.sugestoes.setWidget(self)
        self.sugestoes.setCompletionMode(QCompleter.UnfilteredPopupCompletion)
        self.sugestoes.setMaxVisibleItems(12)
        self.sugestoes.popup().setObjectName("sugestoes")  # contraste: regra própria no estilo
        self.sugestoes.activated.connect(self.escolher)
        self.textEdited.connect(self.mostrar_sugestoes)

    def definir_opcoes(self, opcoes: list[str]) -> None:
        self.opcoes = list(opcoes)

    def filtradas(self) -> list[str]:
        procurado = chave(self.text())
        return [opcao for opcao in self.opcoes if procurado in chave(opcao)]

    def mostrar_sugestoes(self, _texto: str = "") -> None:
        filtradas = self.filtradas()
        self._modelo.setStringList(filtradas)
        if filtradas and self.text().strip():
            # A lista é uma janelinha solta: não herda o estilo da tela (contraste do tema).
            self.sugestoes.popup().setStyleSheet(estilo())
            self.sugestoes.complete()
        else:
            self.sugestoes.popup().hide()

    def escolher(self, opcao: str) -> None:
        self.setText(opcao)
        self.sugestoes.popup().hide()

    def nome_novo(self) -> bool:
        """True se o nome digitado ainda não foi usado em nenhuma RNC."""
        texto = self.text().strip()
        return bool(texto) and chave(texto) not in {chave(o) for o in self.opcoes}

    def parecidos(self) -> list[str]:
        """Nomes já usados parecidos com o digitado ("Cliente Alfa Ltda" → "Cliente Alfa")."""
        k = chave(self.text())
        compacto = k.replace(" ", "").replace("-", "").replace(".", "")
        achados = []
        for opcao in self.opcoes:
            ko = chave(opcao)
            ko_compacto = ko.replace(" ", "").replace("-", "").replace(".", "")
            if k and (k in ko or ko in k or difflib.SequenceMatcher(
                    None, compacto, ko_compacto).ratio() >= 0.75):
                achados.append(opcao)
        return achados[:4]

    def aviso(self) -> str:
        """Aviso amarelo de nome novo (vazio se não há, ou se ainda é pedaço de um da lista)."""
        if not self.nome_novo():
            return ""
        if any(chave(self.text()) in chave(opcao) for opcao in self.opcoes):
            return ""
        parecidos = self.parecidos()
        parece = (f" Parece com: {', '.join(parecidos)} — se for o mesmo, escolha na lista."
                  if parecidos else "")
        return f"⚠ \"{self.text().strip()}\" é um nome novo (nenhuma RNC usa).{parece}"
