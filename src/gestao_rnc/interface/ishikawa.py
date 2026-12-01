"""Diagrama de Ishikawa (espinha de peixe) desenhado na tela — fase 0.4.

O usuário só digita nas espinhas (pedido de 2026-11-24): seis caixas (6M), três em cima e três
embaixo, ligadas por linhas inclinadas à espinha central, que termina na "cabeça" com o problema.
Uma causa por linha em cada caixa. As linhas são pintadas com as cores do tema.
"""

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QPlainTextEdit,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from gestao_rnc.interface.estilo import CORES
from gestao_rnc.regras.acao_corretiva import AJUDA, SEIS_M

ALTURA_ESPINHA = 56   # faixa do meio, onde passa a espinha central
LARGURA_CABECA = 230


class DiagramaIshikawa(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setToolTip(AJUDA["ishikawa"])
        self.campos: dict[str, QPlainTextEdit] = {}
        self._blocos: list[tuple[QWidget, bool]] = []  # (bloco, está em cima)
        grade = QGridLayout(self)
        grade.setContentsMargins(4, 4, 4, 4)
        grade.setHorizontalSpacing(34)
        grade.setVerticalSpacing(0)
        for indice, (nome, dica) in enumerate(SEIS_M):
            em_cima = indice < 3
            bloco = QWidget()
            coluna = QVBoxLayout(bloco)
            coluna.setContentsMargins(0, 0, 0, 0)
            coluna.setSpacing(2)
            titulo = QLabel(nome, objectName="nome_cartao", alignment=Qt.AlignCenter)
            titulo.setToolTip(dica)
            campo = QPlainTextEdit()
            campo.setPlaceholderText(f"Uma causa por linha\n({dica.split(':')[0]})")
            campo.setToolTip(dica)
            campo.setMinimumHeight(96)
            campo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            if em_cima:
                coluna.addWidget(titulo)
                coluna.addWidget(campo)
            else:
                coluna.addWidget(campo)
                coluna.addWidget(titulo)
            self.campos[nome] = campo
            self._blocos.append((bloco, em_cima))
            grade.addWidget(bloco, 0 if em_cima else 2, indice % 3)
        grade.setRowMinimumHeight(1, ALTURA_ESPINHA)
        self.cabeca = QLabel(objectName="cabeca_ishikawa", wordWrap=True,
                             alignment=Qt.AlignCenter)
        self.cabeca.setFixedWidth(LARGURA_CABECA)
        self.cabeca.setMinimumHeight(ALTURA_ESPINHA + 40)
        grade.addWidget(self.cabeca, 0, 3, 3, 1, Qt.AlignVCenter)
        for coluna in range(3):
            grade.setColumnStretch(coluna, 1)
        self.definir_problema("")

    def definir_problema(self, texto: str) -> None:
        """A cabeça do peixe mostra o problema (efeito)."""
        texto = " ".join(texto.split())
        if len(texto) > 120:
            texto = texto[:117] + "…"
        self.cabeca.setText(texto or "Problema\n(escreva no D1)")
        self.cabeca.setStyleSheet(
            f"background: {CORES['campo']}; color: {CORES['texto']}; font-weight: bold; "
            f"border: 2px solid {CORES['titulo']}; border-radius: 8px; padding: 8px;")

    def valores(self) -> dict[str, list[str]]:
        resultado = {}
        for nome, campo in self.campos.items():
            linhas = [linha.strip() for linha in campo.toPlainText().splitlines()
                      if linha.strip()]
            if linhas:
                resultado[nome] = linhas
        return resultado

    def preencher(self, ishikawa: dict[str, list[str]]) -> None:
        for nome, campo in self.campos.items():
            campo.setPlainText("\n".join(ishikawa.get(nome, [])))

    def travar(self, travado: bool) -> None:
        for campo in self.campos.values():
            campo.setReadOnly(travado)

    def paintEvent(self, evento) -> None:  # noqa: N802 — nome do Qt
        """Espinha central até a cabeça (com ponta de seta) e uma espinha inclinada por caixa."""
        super().paintEvent(evento)
        if not self._blocos:
            return
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        cor = QColor(CORES["titulo"])
        pintor.setPen(QPen(cor, 3))
        cima = self._blocos[0][0].geometry()
        baixo = self._blocos[3][0].geometry()
        y = (cima.bottom() + baixo.top()) / 2
        inicio = cima.left()
        fim = self.cabeca.geometry().left()
        pintor.drawLine(QPointF(inicio, y), QPointF(fim - 10, y))
        pintor.setBrush(cor)
        pintor.drawPolygon(QPolygonF([QPointF(fim, y), QPointF(fim - 14, y - 7),
                                      QPointF(fim - 14, y + 7)]))
        pintor.setPen(QPen(cor, 2))
        for bloco, em_cima in self._blocos:
            g = bloco.geometry()
            # a espinha sai do meio da borda da caixa e encosta na central, inclinada à direita
            x0 = g.center().x()
            y0 = g.bottom() if em_cima else g.top()
            pintor.drawLine(QPointF(x0, y0), QPointF(x0 + ALTURA_ESPINHA * 0.6, y))
        pintor.end()
