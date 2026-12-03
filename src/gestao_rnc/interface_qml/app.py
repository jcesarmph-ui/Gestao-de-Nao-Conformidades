"""Abre o programa com a interface em QML — é o programa principal desde a fase 0.7.

Tudo numa janela só (pedido do usuário em 2026-11-27: "quero que mude a tela na mesma
janela"). A janela é a de sempre (`interface/janela.py`: páginas, trava de edição, avisos); o
menu e o Painel são QML encaixados nela com `QQuickWidget`. Cada página refeita em QML entra no
mesmo lugar, até não sobrar tela antiga.

Rodar: `.venv/Scripts/python -m gestao_rnc` (ou o `.exe`). A interface antiga (`interface/`)
fica só como base das páginas que a janela QML ainda herda.
"""

import ctypes
import getpass
import os
import platform
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, QObject, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QIcon
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from gestao_rnc.dados.repositorio import ErroDeValidacao
from gestao_rnc.interface.app import abrir_banco, pasta_dados_padrao
from gestao_rnc.interface.estilo import CORES, aplicar_tema, estilo, tema_atual
from gestao_rnc.interface.janela import LARGURA_MENU, JanelaPrincipal
from gestao_rnc.interface.preferencias import ler_tema
from gestao_rnc.interface.recursos import ocultar_pasta, recurso
from gestao_rnc.interface_qml.codigos import Codigos
from gestao_rnc.interface_qml.ficha_acao import FichaAcao
from gestao_rnc.interface_qml.ficha_devolucao import FichaDevolucao
from gestao_rnc.interface_qml.ficha_licao import FichaLicao
from gestao_rnc.interface_qml.ficha_rnc import FichaRnc
from gestao_rnc.interface_qml.pagina_indicadores import PaginaIndicadoresQml
from gestao_rnc.interface_qml.pagina_lixeira import PaginaLixeiraQml
from gestao_rnc.interface_qml.pagina_rncs import (
    PaginaAcoesQml,
    PaginaDevolucoesQml,
    PaginaLicoesQml,
    PaginaRncsQml,
)
from gestao_rnc.interface_qml.ponte import TEMAS, Ponte

PASTA_QML = Path(__file__).parent / "qml"
ATUALIZAR_LISTAS_MS = 30_000   # listas relidas sozinhas (o que outras pessoas salvaram)

# As telas antigas que ainda aparecem (cabeçalho, perguntas) ganham as cores do QML.
def cores_antigas(nome: str) -> dict:
    c = TEMAS[nome]
    return {"fundo": c["palco"], "caixa": c["cartao"], "campo": c["campo"],
            "campo_borda": c["linha"], "borda": c["palcoBorda"], "selecao": c["mouse"],
            "mouse": c["mouse"], "mouse_tabela": c["mouse"], "mouse_painel": c["mouse"],
            "neutra_fundo": c["campo"], "lateral": c["menuBase"], "texto": c["texto"],
            "titulo": c["texto"], "dica": c["dica"]}


def aplicar_tema_qml(nome: str) -> None:
    aplicar_tema(nome)
    CORES.update(cores_antigas(tema_atual()))


class AtivarAoClicar(QObject):
    """Primeiro clique num campo com a janela inativa (vindo de outro programa): o Windows
    ativava a janela, mas o campo não recebia o teclado e era preciso clicar de novo. Agora o
    clique ativa a janela e o quadro QML ANTES de chegar ao campo."""

    def eventFilter(self, objeto, evento) -> bool:  # noqa: N802 — nome exigido pelo Qt
        if evento.type() == QEvent.MouseButtonPress and isinstance(objeto, QQuickWidget):
            janela = objeto.window()
            if not janela.isActiveWindow():
                janela.activateWindow()
            if not objeto.hasFocus():
                objeto.setFocus(Qt.MouseFocusReason)
        return False


class JanelaQml(JanelaPrincipal):
    """A janela de sempre, com o menu, o Painel, a lista e a ficha da RNC em QML."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.setStyleSheet(self._estilo_qml())
        # Ficha da RNC: página da própria janela (fora do menu), aberta pela lista.
        self.codigos = Codigos(self.repo)   # códigos de defeito/disposição criados pela tela
        self.ficha = FichaRnc(self.repo, self)
        self.ficha.terminou.connect(self._ficha_terminou)
        self.ficha_qml = self._quadro_qml("FichaRnc.qml", {"ficha": self.ficha,
                                                           "codigos": self.codigos})
        self.ficha_qml.setMinimumHeight(760)
        self.paginas.addWidget(self.ficha_qml)
        self.pagina_rncs.ao_abrir = self.abrir_ficha
        self.painel_qml.ao_abrir_rnc = self.abrir_ficha       # clique na lista do Painel
        self.painel_qml.ao_abrir_rrdm = self.abrir_devolucao
        # Devolução (RRDM): registro próprio, aberto pela lista de Devoluções.
        self.devolucao = FichaDevolucao(self.repo, self)
        self.devolucao.terminou.connect(self._devolucao_terminou)
        self.devolucao_qml = self._quadro_qml("FichaDevolucao.qml", {
            "ficha": self.devolucao, "codigos": self.codigos})
        # Código novo criado numa ficha aparece também na outra.
        self.codigos.mudou.connect(self.ficha.opcoesMudaram)
        self.codigos.mudou.connect(self.devolucao.opcoesMudaram)
        self.devolucao_qml.setMinimumHeight(760)
        self.paginas.addWidget(self.devolucao_qml)
        self.pagina_devolucoes.ao_abrir = self.abrir_devolucao
        # Ação corretiva (8D): página aberta pela RNC ou pela lista de ações.
        self.acao = FichaAcao(self.repo, self)
        self.acao.terminou.connect(self._acao_terminou)
        self.acao_qml = self._quadro_qml("FichaAcao.qml", {"ficha": self.acao})
        self.acao_qml.setMinimumHeight(760)
        self.paginas.addWidget(self.acao_qml)
        self.volta_da_acao: QWidget | None = None
        self.volta_da_ficha: QWidget | None = None
        self.ficha.ao_abrir_acao = self.abrir_acao
        self.pagina_acoes.ao_abrir = lambda acao: self.abrir_acao(acao, None, self._pode_editar)
        # Lição aprendida: página aberta pela lista de lições ou pelo D8 da ação.
        self.licao = FichaLicao(self.repo, self)
        self.licao.terminou.connect(self._licao_terminou)
        self.licao_qml = self._quadro_qml("FichaLicao.qml", {"ficha": self.licao})
        self.licao_qml.setMinimumHeight(760)
        self.paginas.addWidget(self.licao_qml)
        self.volta_da_licao: QWidget | None = None
        self.pagina_licoes.ao_abrir = lambda licao: self.abrir_licao(licao, self._pode_editar)
        self.acao.ao_abrir_licao = self.abrir_licao

    # --- Sem trava do programa inteiro (ADR 0003) ---------------------------------------------

    def _ligar_trava(self) -> None:
        """Todos editam ao mesmo tempo. Só quando duas pessoas salvam a MESMA ficha aparece a
        pergunta (interface_qml/conflito.py). As listas se atualizam sozinhas a cada 30 s."""
        usuario, computador = self.identidade
        self.repo.usuario = f"{usuario} - {computador}"
        self.aplicar_modo(None)
        self.rotulo_modo.hide()
        self.cadeado.hide()
        self.relogio_listas = QTimer(self)
        self.relogio_listas.setInterval(ATUALIZAR_LISTAS_MS)
        self.relogio_listas.timeout.connect(self._atualizar_sozinho)
        self.relogio_listas.start()

    def _atualizar_sozinho(self) -> None:
        """Relê o que outras pessoas salvaram (as fichas abertas não mudam no meio da digitação)."""
        try:
            self.atualizar_dados()
        except ErroDeValidacao:   # banco ocupado: tenta de novo daqui a 30 s
            pass

    def _aviso_da_ficha(self, texto: str, certo: bool) -> None:
        """Aviso flutuante (o mesmo do "Salvo" de sempre): verde deu certo, vermelho não."""
        if certo:
            self.mostrar_salvo()
        else:
            self.mostrar_aviso("✖ " + texto, CORES["fora"], CORES["erro"])

    def _ponte(self) -> Ponte:
        if not hasattr(self, "ponte"):
            self.ponte = Ponte(self.repo, self.pasta_dados, tema_atual())
            self.ponte.pediuPagina.connect(self.abrir_pagina)
            self.ponte.avisou.connect(self._aviso_da_ficha)
        return self.ponte

    def _quadro_qml(self, arquivo: str, extras: dict | None = None) -> QQuickWidget:
        quadro = QQuickWidget()
        quadro.setResizeMode(QQuickWidget.SizeRootObjectToView)
        if not hasattr(self, "_ativar_ao_clicar"):   # vale para todos os quadros QML
            self._ativar_ao_clicar = AtivarAoClicar(self)
            QApplication.instance().installEventFilter(self._ativar_ao_clicar)
        quadro.rootContext().setContextProperty("ponte", self._ponte())
        for nome, objeto in (extras or {}).items():
            quadro.rootContext().setContextProperty(nome, objeto)
        quadro.setClearColor(QColor(TEMAS[tema_atual()]["fundo"]))
        quadro.setSource(QUrl.fromLocalFile(str(PASTA_QML / arquivo)))
        if quadro.status() == QQuickWidget.Error:
            raise RuntimeError(f"Erro no {arquivo}: {quadro.errors()}")
        return quadro

    def _criar_pagina_rncs(self) -> QWidget:
        return PaginaRncsQml(self.repo, self._ponte())

    def _criar_pagina_devolucoes(self) -> QWidget:
        return PaginaDevolucoesQml(self.repo, self._ponte())

    def _criar_pagina_acoes(self) -> QWidget:
        return PaginaAcoesQml(self.repo, self._ponte())

    def _criar_pagina_licoes(self) -> QWidget:
        return PaginaLicoesQml(self.repo, self._ponte())

    def _criar_pagina_indicadores(self) -> QWidget:
        return self.painel_qml    # o Painel e os Indicadores são a mesma página

    def _envolver_paginas(self, paginas: QWidget) -> QWidget:
        """O PALCO: painel grande com cor própria em volta das páginas, sobre o fundo em degradê
        (pedido de 2026-11-30: os dados não podem parecer jogados em cantos da tela)."""
        self.palco = QFrame(objectName="palco")
        dentro = QVBoxLayout(self.palco)
        dentro.setContentsMargins(22, 8, 22, 22)
        dentro.addWidget(paginas)
        return self.palco

    def _estilo_qml(self) -> str:
        """Degradê do fundo e o palco, por cima do estilo das telas antigas."""
        c = TEMAS[tema_atual()]
        degrade = ("qlineargradient(x1:0, y1:0, x2:1, y2:1, "
                   f"stop:0 {c['fundoTopo']}, stop:1 {c['fundoBase']})")
        return (estilo()
                + f"#central, #rolagem_central {{ background: {degrade}; }}"
                + f"#palco {{ background: {c['palco']}; border: 1px solid {c['palcoBorda']};"
                + " border-radius: 26px; }"
                + f"#titulo {{ color: {c['texto']}; }} #subtitulo {{ color: {c['dica']}; }}")

    def _criar_pagina_lixeira(self) -> QWidget:
        return PaginaLixeiraQml(self.repo, self._ponte())

    def _menu_lateral(self) -> QWidget:
        self.itens_menu = []
        self.logo = QLabel()   # o logo agora é desenhado no QML
        self.menu_qml = self._quadro_qml("MenuLateral.qml")
        self.menu_qml.setFixedWidth(LARGURA_MENU)
        return self.menu_qml

    def _pagina_painel(self) -> QWidget:
        self.valores_painel = {nome: QLabel() for nome in
                               ("RNCs abertas", "Eficácia a verificar", "Reincidência sem ação")}
        self.painel_qml = PaginaIndicadoresQml(self.repo, self._ponte())
        self.painel_qml.setMinimumHeight(760)
        return self.painel_qml

    def _pintar_logo(self) -> None:
        """O logo é do QML (troca a letra para preta no claro sozinho)."""

    def abrir_pagina(self, numero: int) -> None:
        if not self._pode_sair_da_ficha():
            self._ponte().marcar_pagina(1)
            return
        self.paginas.setCurrentIndex(numero)
        self._ponte().marcar_pagina(numero)
        if numero == 0:
            self.atualizar_dados()   # o Painel mostra sempre o que acabou de ser salvo

    # --- Ficha da RNC (página) ----------------------------------------------------------------

    def _lembrar_origem(self, lista: QWidget) -> None:
        """"Voltar" leva de volta à página de onde a ficha foi aberta (lista ou Painel)."""
        atual = self.paginas.currentWidget()
        self.volta_da_ficha = atual if atual is self.painel_qml else lista

    def _voltar_da_ficha(self, lista: QWidget, numero_da_lista: int) -> None:
        destino = self.volta_da_ficha if self.volta_da_ficha is self.painel_qml else lista
        self.paginas.setCurrentWidget(destino)
        self._ponte().marcar_pagina(0 if destino is self.painel_qml else numero_da_lista)

    def abrir_ficha(self, rnc) -> None:
        self._lembrar_origem(self.pagina_rncs)
        self.ficha.abrir(rnc, pode_editar=self._pode_editar)
        self.paginas.setCurrentWidget(self.ficha_qml)
        self._ponte().marcar_pagina(0 if self.volta_da_ficha is self.painel_qml else 1)
        self.ficha_qml.setFocus()

    def _ficha_terminou(self, gravou: bool) -> None:
        self._voltar_da_ficha(self.pagina_rncs, 1)
        if gravou:
            self.atualizar_dados()

    def abrir_devolucao(self, devolucao) -> None:
        self._lembrar_origem(self.pagina_devolucoes)
        self.devolucao.abrir(devolucao, pode_editar=self._pode_editar)
        self.paginas.setCurrentWidget(self.devolucao_qml)
        self._ponte().marcar_pagina(0 if self.volta_da_ficha is self.painel_qml else 2)
        self.devolucao_qml.setFocus()

    def _devolucao_terminou(self, gravou: bool) -> None:
        self._voltar_da_ficha(self.pagina_devolucoes, 2)
        if gravou:
            self.atualizar_dados()

    def abrir_acao(self, acao, rnc, pode_editar: bool) -> None:
        """Abre a ação; "Voltar" leva de volta à página de onde veio (RNC ou lista)."""
        self.volta_da_acao = self.paginas.currentWidget()
        self.acao.abrir(acao, rnc, pode_editar)
        self.paginas.setCurrentWidget(self.acao_qml)
        self._ponte().marcar_pagina(1 if self.volta_da_acao is self.ficha_qml else 3)

    def _acao_terminou(self, gravou: bool) -> None:
        self.paginas.setCurrentWidget(self.volta_da_acao or self.pagina_acoes)
        self.ficha.mudou.emit()   # botão "Abrir AC …" na RNC
        if gravou:
            self.atualizar_dados()

    def abrir_licao(self, licao, pode_editar: bool) -> None:
        self.volta_da_licao = self.paginas.currentWidget()
        self.licao.abrir(licao, pode_editar)
        self.paginas.setCurrentWidget(self.licao_qml)
        self._ponte().marcar_pagina(4 if self.volta_da_licao is self.pagina_licoes else 3)

    def _licao_terminou(self, gravou: bool) -> None:
        self.paginas.setCurrentWidget(self.volta_da_licao or self.pagina_licoes)
        self.acao.mudou.emit()    # botão "Abrir lição aprendida" no D8
        if gravou:
            self.atualizar_dados()

    def _ficha_aberta(self):
        """A ficha (RNC ou devolução) que está na tela, ou None."""
        atual = self.paginas.currentWidget()
        if atual is getattr(self, "ficha_qml", None):
            return self.ficha
        if atual is getattr(self, "devolucao_qml", None):
            return self.devolucao
        if atual is getattr(self, "acao_qml", None):
            return self.acao
        if atual is getattr(self, "licao_qml", None):
            return self.licao
        return None

    def _pode_sair_da_ficha(self) -> bool:
        """Saindo de uma ficha pelo menu com algo digitado sem salvar: pergunta antes."""
        ficha = self._ficha_aberta()
        if ficha is None or not (ficha.alterado and ficha.pode_editar):
            return True
        resposta = QMessageBox.question(
            self, "Sair sem salvar",
            "Há mudanças nesta ficha que não foram salvas.\n\nSair mesmo assim?")
        if resposta == QMessageBox.Yes:
            ficha.alterado = False
            return True
        return False

    def tem_alteracao(self) -> bool:
        abertas = (getattr(self, "ficha", None), getattr(self, "devolucao", None),
                   getattr(self, "acao", None), getattr(self, "licao", None))
        return super().tem_alteracao() or any(f and f.alterado for f in abertas)

    def atualizar_dados(self) -> None:
        super().atualizar_dados()
        self._ponte().atualizar()

    def _quadros(self) -> list[QQuickWidget]:
        return [self.menu_qml, self.painel_qml, self.pagina_rncs, self.ficha_qml,
                self.devolucao_qml, self.acao_qml, self.licao_qml, self.pagina_devolucoes,
                self.pagina_acoes, self.pagina_licoes, self.pagina_lixeira]

    def encerrar(self) -> None:
        """Desmonta as telas QML na ordem certa ao fechar o programa."""
        for quadro in self._quadros():
            quadro.setSource(QUrl())
        self.paginas.setParent(None)
        self.deleteLater()
        QApplication.processEvents()

    def trocar_tema(self) -> None:
        super().trocar_tema()
        CORES.update(cores_antigas(tema_atual()))
        self.setStyleSheet(self._estilo_qml())
        self._ponte().definir_tema(tema_atual())
        for quadro in self._quadros():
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
    if getattr(sys, "frozen", False):
        ocultar_pasta(pasta)  # na rede, só o .exe aparece
    icone = recurso("icone_mg.png", pasta)
    if icone.is_file():
        app.setWindowIcon(QIcon(str(icone)))
    janela = JanelaQml(repositorio, pasta, identidade=(getpass.getuser(), platform.node()),
                       copia_de=oficial)
    janela.showMaximized()
    # Conferência: com GESTAO_RNC_FOTO=<arquivo.png>, abre, tira a foto da janela e fecha.
    foto = os.environ.get("GESTAO_RNC_FOTO")
    if foto:
        def fotografar_e_sair(janela=janela) -> None:
            janela.grab().save(foto)
            janela.close()
        QTimer.singleShot(3000, fotografar_e_sair)
    try:
        return app.exec()
    finally:
        # As telas QML precisam sair antes da ponte e do banco (senão o programa fecha com
        # "falha de memória", código 139).
        janela.encerrar()
        del janela
        repositorio.fechar()


if __name__ == "__main__":
    sys.exit(main())
