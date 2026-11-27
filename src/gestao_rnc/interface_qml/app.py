"""Abre o programa com a interface nova em QML (fase 0.7, em construção).

Tudo numa janela só (pedido do usuário em 2026-11-27: "quero que mude a tela na mesma
janela"). A janela é a de sempre (`interface/janela.py`: páginas, trava de edição, avisos); o
menu e o Painel são QML encaixados nela com `QQuickWidget`. Cada página refeita em QML entra no
mesmo lugar, até não sobrar tela antiga.

Rodar: `.venv/Scripts/python -m gestao_rnc.interface_qml.app`
"""

import ctypes
import getpass
import platform
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QColor, QIcon
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QWidget

from gestao_rnc.interface.app import abrir_banco, pasta_dados_padrao
from gestao_rnc.interface.estilo import CORES, aplicar_tema, estilo, tema_atual
from gestao_rnc.interface.janela import LARGURA_MENU, JanelaPrincipal
from gestao_rnc.interface.preferencias import ler_tema
from gestao_rnc.interface.recursos import recurso
from gestao_rnc.interface_qml.pagina_rncs import PaginaRncsQml
from gestao_rnc.interface_qml.ponte import TEMAS, Ponte

PASTA_QML = Path(__file__).parent / "qml"

# As telas antigas, enquanto existirem, ganham as cores do QML para não destoar.
CORES_ANTIGAS = {
    "escuro": {"fundo": "#101418", "caixa": "#1d2329", "campo": "#262e36",
               "campo_borda": "#3a444e", "borda": "#4a5560", "selecao": "#2c3a48",
               "mouse": "#262e36", "mouse_tabela": "#262e36", "mouse_painel": "#262e36",
               "neutra_fundo": "#262e36", "lateral": "#1b2229"},
    "claro": {"fundo": "#f3f6fa", "caixa": "#ffffff", "campo": "#ffffff",
              "campo_borda": "#c3ccd6", "borda": "#9aa7b5", "lateral": "#e3e9f0"},
}


def aplicar_tema_qml(nome: str) -> None:
    aplicar_tema(nome)
    CORES.update(CORES_ANTIGAS[tema_atual()])


class JanelaQml(JanelaPrincipal):
    """A janela de sempre, com o menu e o Painel em QML."""

    def _ponte(self) -> Ponte:
        if not hasattr(self, "ponte"):
            self.ponte = Ponte(self.repo, self.pasta_dados, tema_atual())
            self.ponte.pediuPagina.connect(self.abrir_pagina)
        return self.ponte

    def _quadro_qml(self, arquivo: str) -> QQuickWidget:
        quadro = QQuickWidget()
        quadro.setResizeMode(QQuickWidget.SizeRootObjectToView)
        quadro.rootContext().setContextProperty("ponte", self._ponte())
        quadro.setClearColor(QColor(TEMAS[tema_atual()]["fundo"]))
        quadro.setSource(QUrl.fromLocalFile(str(PASTA_QML / arquivo)))
        if quadro.status() == QQuickWidget.Error:
            raise RuntimeError(f"Erro no {arquivo}: {quadro.errors()}")
        return quadro

    def _criar_pagina_rncs(self) -> QWidget:
        return PaginaRncsQml(self.repo, self._ponte())

    def _menu_lateral(self) -> QWidget:
        self.itens_menu = []
        self.logo = QLabel()   # o logo agora é desenhado no QML
        self.menu_qml = self._quadro_qml("MenuLateral.qml")
        self.menu_qml.setFixedWidth(LARGURA_MENU)
        return self.menu_qml

    def _pagina_painel(self) -> QWidget:
        self.valores_painel = {nome: QLabel() for nome in
                               ("RNCs abertas", "Eficácia a verificar", "Reincidência sem ação")}
        self.painel_qml = self._quadro_qml("PaginaPainel.qml")
        self.painel_qml.setMinimumHeight(760)
        return self.painel_qml

    def _pintar_logo(self) -> None:
        """O logo é do QML (troca a letra para preta no claro sozinho)."""

    def abrir_pagina(self, numero: int) -> None:
        self.paginas.setCurrentIndex(numero)
        self._ponte().marcar_pagina(numero)

    def atualizar_dados(self) -> None:
        super().atualizar_dados()
        self._ponte().atualizar()

    def trocar_tema(self) -> None:
        super().trocar_tema()
        CORES.update(CORES_ANTIGAS[tema_atual()])
        self.setStyleSheet(estilo())
        self._ponte().definir_tema(tema_atual())
        for quadro in (self.menu_qml, self.painel_qml, self.pagina_rncs):
            quadro.setClearColor(QColor(TEMAS[tema_atual()]["fundo"]))


def main() -> int:
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MG.GestaoRNC")
    app = QApplication(sys.argv)
    aplicar_tema_qml(ler_tema())
    pasta = pasta_dados_padrao()
    try:
        repositorio, oficial = abrir_banco(pasta)
    except Exception as erro:  # noqa: BLE001 — qualquer falha ao abrir vira mensagem na tela
        QMessageBox.critical(None, "Erro ao abrir o banco de dados", str(erro))
        return 1
    icone = recurso("icone_mg.png", pasta)
    if icone.is_file():
        app.setWindowIcon(QIcon(str(icone)))
    janela = JanelaQml(repositorio, pasta, identidade=(getpass.getuser(), platform.node()),
                       copia_de=oficial)
    janela.showMaximized()
    try:
        return app.exec()
    finally:
        repositorio.fechar()


if __name__ == "__main__":
    sys.exit(main())
