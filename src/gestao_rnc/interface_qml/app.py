"""Abre o programa com a interface nova em QML (fase 0.7, em construção).

Troca feita aos poucos: o Painel já é QML; as outras páginas e as fichas ainda abrem as telas
antigas (PySide6 Widgets), que funcionam juntas no mesmo programa. Quando tudo estiver em QML,
este passa a ser o `app.py` principal.

Rodar: `.venv/Scripts/python -m gestao_rnc.interface_qml.app`
"""

import ctypes
import getpass
import platform
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QMessageBox

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.app import abrir_banco, pasta_dados_padrao
from gestao_rnc.interface.estilo import aplicar_tema, estilo
from gestao_rnc.interface.preferencias import gravar_tema, ler_tema
from gestao_rnc.interface.recursos import recurso
from gestao_rnc.interface_qml.ponte import Ponte

PASTA_QML = Path(__file__).parent / "qml"


class ProgramaQml:
    """A janela QML, a ponte com os dados e as telas antigas que ainda são usadas."""

    def __init__(self, repo: Repositorio, pasta_dados: Path, tema: str = "escuro",
                 identidade: tuple[str, str] | None = None, gravar=gravar_tema,
                 hoje=None) -> None:
        self.repo = repo
        self.pasta_dados = pasta_dados
        self.identidade = identidade
        self.janela_antiga = None
        QQuickStyle.setStyle("Basic")   # estilo simples, que aceita as nossas cores
        self.ponte = Ponte(repo, pasta_dados, tema, hoje=hoje, ao_trocar_tema=gravar)
        self.ponte.pediuPagina.connect(self.abrir_pagina_antiga)
        self.ponte.pediuNovaRnc.connect(self.nova_rnc)
        self.motor = QQmlApplicationEngine()
        self.motor.rootContext().setContextProperty("ponte", self.ponte)
        self.motor.load(QUrl.fromLocalFile(str(PASTA_QML / "Main.qml")))
        if not self.motor.rootObjects():
            raise RuntimeError("A tela QML não abriu (erro no arquivo .qml).")
        self.janela = self.motor.rootObjects()[0]

    def _tema_das_telas_antigas(self) -> None:
        aplicar_tema(self.ponte.tema)

    def abrir_pagina_antiga(self, numero: int) -> None:
        """Página ainda não refeita em QML: abre a janela antiga nela."""
        from gestao_rnc.interface.janela import JanelaPrincipal

        self._tema_das_telas_antigas()
        if self.janela_antiga is None:
            self.janela_antiga = JanelaPrincipal(self.repo, self.pasta_dados, self.identidade)
            self.janela_antiga.destroyed.connect(lambda: setattr(self, "janela_antiga", None))
        else:
            self.janela_antiga.setStyleSheet(estilo())
        self.janela_antiga.abrir_pagina(numero)
        self.janela_antiga.showMaximized()
        self.janela_antiga.raise_()

    def nova_rnc(self) -> None:
        from gestao_rnc.interface.janela_rnc import JanelaRnc

        self._tema_das_telas_antigas()
        ficha = JanelaRnc(self.repo, None)
        ficha.setStyleSheet(estilo())
        if ficha.exec():
            self.ponte.atualizar()


def main() -> int:
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MG.GestaoRNC")
    app = QApplication(sys.argv)
    pasta = pasta_dados_padrao()
    try:
        repositorio, _oficial = abrir_banco(pasta)
    except Exception as erro:  # noqa: BLE001 — qualquer falha ao abrir vira mensagem na tela
        QMessageBox.critical(None, "Erro ao abrir o banco de dados", str(erro))
        return 1
    icone = recurso("icone_mg.png", pasta)
    if icone.is_file():
        app.setWindowIcon(QIcon(str(icone)))
    programa = ProgramaQml(repositorio, pasta, ler_tema(),
                           identidade=(getpass.getuser(), platform.node()))
    programa.janela.showMaximized()
    try:
        return app.exec()
    finally:
        repositorio.fechar()


if __name__ == "__main__":
    sys.exit(main())
