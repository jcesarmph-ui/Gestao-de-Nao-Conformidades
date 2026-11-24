"""Abre o programa: banco da pasta de dados (com o backup do dia) e a janela em tela cheia."""

import ctypes
import datetime
import getpass
import os
import platform
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox

from gestao_rnc.dados.local_banco import eh_copia, local_do_banco
from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.estilo import aplicar_tema
from gestao_rnc.interface.janela import NOME_BANCO, JanelaPrincipal
from gestao_rnc.interface.preferencias import ler_tema
from gestao_rnc.interface.recursos import ocultar_pasta, recurso


def pasta_dados_padrao() -> Path:
    """Variável GESTAO_RNC_DADOS, senão dados/ ao lado do .exe (ou na pasta do projeto)."""
    if os.environ.get("GESTAO_RNC_DADOS"):
        return Path(os.environ["GESTAO_RNC_DADOS"])
    if getattr(sys, "frozen", False):
        pasta_exe = Path(sys.executable).parent
        if pasta_exe.name == "programa":  # aberto direto da pasta "programa" (sem o lançador)
            return pasta_exe.parent / "dados"
        return pasta_exe / "dados"
    if (Path.cwd() / "dados").is_dir():
        return Path.cwd() / "dados"
    return Path(__file__).resolve().parents[3] / "dados"


class PastaNaoEncontrada(Exception):
    pass


def abrir_banco(pasta: Path) -> tuple[Repositorio, str | None]:
    """Abre o banco da pasta e diz se é uma CÓPIA (devolve o caminho do oficial) ou não (None).

    A pasta `dados` precisa existir (assim o programa nunca cria um banco num lugar errado). Sem
    o arquivo do banco dentro dela, é a primeira vez: o banco é criado vazio. Banco sem lugar
    oficial marcado adota este lugar como oficial.
    """
    if not pasta.is_dir():
        raise PastaNaoEncontrada(
            f"Não achei a pasta de dados:\n{pasta}\n\nO programa precisa da pasta \"dados\" ao "
            "lado dele. Confira se a pasta foi copiada ou movida inteira.")
    banco = pasta / NOME_BANCO
    repositorio = Repositorio.abrir(banco)
    oficial = repositorio.pasta_oficial()
    if oficial is None:
        repositorio.marcar_pasta_oficial(local_do_banco(banco))
        oficial = local_do_banco(banco)
    if eh_copia(banco, oficial):
        return repositorio, oficial
    repositorio.marcar_implantacao(datetime.date.today())  # só grava da primeira vez
    return repositorio, None


def main() -> int:
    if sys.platform == "win32":
        # Sem isso o Windows agrupa a janela sob o python.exe e mostra o ícone do Python.
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("MG.GestaoRNC")
    app = QApplication(sys.argv)
    aplicar_tema(ler_tema())  # claro ou escuro, como a pessoa deixou da última vez
    pasta = pasta_dados_padrao()
    try:
        repositorio, oficial = abrir_banco(pasta)
    except Exception as erro:  # noqa: BLE001 — qualquer falha ao abrir vira mensagem na tela
        QMessageBox.critical(None, "Erro ao abrir o banco de dados", str(erro))
        return 1
    if getattr(sys, "frozen", False):
        ocultar_pasta(pasta)  # na rede, só o .exe aparece
    icone = recurso("icone_mg.png", pasta)
    if icone.is_file():
        app.setWindowIcon(QIcon(str(icone)))
    janela = JanelaPrincipal(repositorio, pasta, identidade=(getpass.getuser(), platform.node()),
                             copia_de=oficial)
    janela.showMaximized()
    # Conferência: com GESTAO_RNC_FOTO=<arquivo.png>, abre, tira a foto da janela e fecha.
    foto = os.environ.get("GESTAO_RNC_FOTO")
    if foto:
        def fotografar_e_sair() -> None:
            janela.grab().save(foto)
            janela.close()
        QTimer.singleShot(3000, fotografar_e_sair)
    try:
        return app.exec()
    finally:
        repositorio.fechar()


if __name__ == "__main__":
    sys.exit(main())
