"""Peças de tela usadas em mais de uma parte do programa (padrão do SistemaCalibracao)."""

from PySide6.QtCore import QEvent, QObject, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractButton,
    QAbstractScrollArea,
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QDialog,
    QLabel,
    QPushButton,
    QTabBar,
    QWidget,
)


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
