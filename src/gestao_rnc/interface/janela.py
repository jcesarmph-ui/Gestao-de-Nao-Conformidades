"""Janela principal: menu lateral (identidade do GestaoRNC), páginas e a trava de edição.

A trava segue o SistemaCalibracao (`interface/janela.py`): quem abre primeiro edita; os outros
consultam, com o texto pequeno "Modo consulta - usuário - PC" no canto (clicar pede a edição).
Fase 0.2: páginas RNCs (lista + ficha) e Lixeira.
"""

import datetime
from pathlib import Path

from PySide6.QtCore import QEvent, QSize, Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from gestao_rnc import __version__
from gestao_rnc.dados.local_banco import local_do_banco
from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio, Trava
from gestao_rnc.interface.componentes import RotuloClicavel, instalar_filtro_roda
from gestao_rnc.interface.estilo import CORES, aplicar_tema, estilo, tema_claro
from gestao_rnc.interface.pagina_indicadores import PaginaIndicadores
from gestao_rnc.interface.paginas import (
    PaginaAcoes,
    PaginaDevolucoesSimples,
    PaginaLicoes,
    PaginaLixeira,
    PaginaRncs,
)
from gestao_rnc.interface.preferencias import gravar_tema
from gestao_rnc.interface.recursos import recurso
from gestao_rnc.interface.tema_icones import icone, pixmap, por_icone, repintar_icones
from gestao_rnc.regras.acao_corretiva import reincidencias_sem_acao, situacao
from gestao_rnc.regras.trava import (
    INTERVALO_CONSULTA,
    INTERVALO_SINAL,
    TEMPO_PARADO,
    ObservadorDeSinal,
)

TITULO = "GESTÃO DE NÃO CONFORMIDADES"
NOME_BANCO = "gestao_rnc.db"

# Caixas do painel (a conta de cada uma chega com as fases 0.2 a 0.6). A dica explica o termo
# para quem não é da Qualidade.
INDICADORES = [
    ("Avaliação atrasada", "Material esperando ser medido/inspecionado além do prazo"),
    ("Prazos vencendo", "Etapas que vencem nos próximos dias"),
    ("RNCs abertas", "Registros de não conformidade ainda não encerrados"),
    ("Eficácia a verificar", "Ações implantadas que precisam ser conferidas: o problema voltou?"),
    ("Reincidência sem ação", "Problemas repetidos (mesmo defeito 3× no mesmo cliente em 90 dias)"
     " sem ação corretiva"),
]
# Páginas do menu lateral (Indicadores na fase 0.6).
PAGINAS = ["Painel", "RNCs", "Devoluções", "Ações corretivas", "Lições aprendidas",
           "Indicadores", "Lixeira"]
LARGURA_MENU = 250


class JanelaPrincipal(QMainWindow):
    def __init__(self, repositorio: Repositorio, pasta_dados: Path,
                 identidade: tuple[str, str] | None = None,
                 copia_de: str | None = None) -> None:
        super().__init__()
        self.repo = repositorio
        self.pasta_dados = pasta_dados
        self._pode_editar = True

        self.de_teste = repositorio.banco_de_teste()
        self.titulo_janela = (
            f"Gestão de Não Conformidades — MG Centro de Serviços — versão {__version__}"
            + (" — TESTE" if self.de_teste else ""))
        self.setWindowTitle(self.titulo_janela)
        self.setStyleSheet(estilo())
        instalar_filtro_roda()  # a roda do mouse só rola, nunca muda nada

        self.paginas = QStackedWidget()
        self.paginas.addWidget(self._pagina_painel())
        self.pagina_rncs = self._criar_pagina_rncs()
        self.pagina_devolucoes = self._criar_pagina_devolucoes()
        self.pagina_acoes = self._criar_pagina_acoes()
        self.pagina_licoes = self._criar_pagina_licoes()
        self.pagina_indicadores = self._criar_pagina_indicadores()
        self.pagina_lixeira = self._criar_pagina_lixeira()
        self.paginas.addWidget(self.pagina_rncs)
        self.paginas.addWidget(self.pagina_devolucoes)
        self.paginas.addWidget(self.pagina_acoes)
        self.paginas.addWidget(self.pagina_licoes)
        if self.pagina_indicadores is not self.paginas.widget(0):   # QML: Painel = Indicadores
            self.paginas.addWidget(self.pagina_indicadores)
        self.paginas.addWidget(self.pagina_lixeira)
        for pagina in (self.pagina_rncs, self.pagina_devolucoes, self.pagina_acoes,
                       self.pagina_licoes, self.pagina_indicadores, self.pagina_lixeira):
            pagina.mudou.connect(self.atualizar_dados)
        self.atualizar_dados()

        tela = QVBoxLayout()
        tela.setContentsMargins(28, 20, 28, 20)
        tela.addLayout(self._cabecalho())
        self.faixa_teste = QLabel(
            "VERSÃO DE TESTE — os dados daqui não valem: pode incluir, mudar e excluir à vontade",
            objectName="faixa_teste", alignment=Qt.AlignCenter)
        self.faixa_teste.setStyleSheet(f"background: {CORES['aviso_fundo']}; color: #000000; "
                                       "padding: 4px; font-weight: bold;")
        if not self.de_teste:
            self.faixa_teste.hide()
        tela.addWidget(self.faixa_teste)
        self.aviso_copia = RotuloClicavel(objectName="aviso_copia", wordWrap=True)
        self.aviso_copia.setStyleSheet(f"background: {CORES['aviso_fundo']}; color: #000000; "
                                       "padding: 6px; font-weight: bold;")
        self.aviso_copia.setCursor(Qt.PointingHandCursor)
        self.aviso_copia.clicado.connect(self.mudar_pasta_oficial)
        self.aviso_copia.hide()
        tela.addWidget(self.aviso_copia)
        tela.addWidget(self._envolver_paginas(self.paginas), 1)
        corpo = QWidget(objectName="central")
        corpo.setLayout(tela)
        rolagem = QScrollArea(objectName="rolagem_central", widgetResizable=True)
        rolagem.setFrameShape(QScrollArea.NoFrame)
        rolagem.setWidget(corpo)
        central = QWidget(objectName="central")
        lado_a_lado = QHBoxLayout(central)
        lado_a_lado.setContentsMargins(0, 0, 0, 0)
        lado_a_lado.setSpacing(0)
        lado_a_lado.addWidget(self._menu_lateral())
        lado_a_lado.addWidget(rolagem, 1)
        self.setCentralWidget(central)

        # Aviso flutuante ("Salvo", resposta do pedido de edição); some sozinho.
        self.aviso_salvo = QLabel(self, objectName="aviso_salvo")
        self.aviso_salvo.hide()
        self.relogio_salvo = QTimer(self, singleShot=True, interval=3500)
        self.relogio_salvo.timeout.connect(self._apagar_aviso)
        self.repo.ao_gravar = self.mostrar_salvo

        # Trava de edição (só quando a janela sabe quem está usando: no programa de verdade).
        self.identidade = identidade
        self.observador = ObservadorDeSinal()
        self.relogio = QTimer(self)
        self.relogio.setInterval(int(INTERVALO_SINAL.total_seconds() * 1000))
        self.relogio.timeout.connect(self.a_cada_sinal)
        self.relogio_pedido = QTimer(self)
        self.relogio_pedido.setInterval(5000)
        self.relogio_pedido.timeout.connect(self.verificar_pedido)
        self.pedido_enviado = False
        self.situacao_pedido = ""          # "" / "enviado" / "aceito" / "recusado"
        self.caixa_pedido: QMessageBox | None = None
        self._pedido_mostrado = None
        self.ultima_atividade = self.agora()
        self.liberou_parado_em: datetime.datetime | None = None
        self.copia_de = copia_de
        if copia_de is not None:
            # Cópia: a trava daqui não vale para ninguém, então nunca edita.
            self.repo.modo_consulta = True
            self.aplicar_modo(None)
            pasta = Path(copia_de).parent.parent
            self.aviso_copia.setText(
                f"⚠ Esta é uma CÓPIA do banco: o oficial fica em {pasta}. Aqui é só consulta "
                "e os dados podem estar desatualizados. Se a pasta oficial do programa mudou "
                "para cá, clique aqui.")
            self.aviso_copia.show()
        elif identidade is not None:
            self._ligar_trava()

    def _criar_pagina_rncs(self) -> QWidget:
        """Lista de RNCs (a interface QML troca por uma página própria)."""
        return PaginaRncs(self.repo)

    def _criar_pagina_devolucoes(self) -> QWidget:
        """Lista de devoluções (a interface QML troca por uma página própria)."""
        return PaginaDevolucoesSimples(self.repo)

    def _criar_pagina_acoes(self) -> QWidget:
        return PaginaAcoes(self.repo)

    def _envolver_paginas(self, paginas: QWidget) -> QWidget:
        """Onde as páginas ficam (a interface QML põe um painel com cor própria em volta)."""
        return paginas

    def _criar_pagina_lixeira(self) -> QWidget:
        return PaginaLixeira(self.repo)

    def _criar_pagina_indicadores(self) -> QWidget:
        return PaginaIndicadores(self.repo)

    def _criar_pagina_licoes(self) -> QWidget:
        return PaginaLicoes(self.repo)

    def _ligar_trava(self) -> None:
        self.tentar_editar()
        self.relogio.start()
        self.relogio_pedido.start()
        QApplication.instance().installEventFilter(self)  # mouse/teclado = não está parado

    # --- Montagem da tela -------------------------------------------------------------------

    def _menu_lateral(self) -> QFrame:
        """Faixa escura à esquerda: logo, as páginas e a versão embaixo."""
        menu = QFrame(objectName="lateral")
        menu.setFixedWidth(LARGURA_MENU)
        coluna = QVBoxLayout(menu)
        coluna.setContentsMargins(18, 18, 18, 18)
        coluna.setSpacing(6)
        self.logo = QLabel("")
        self._pintar_logo()
        coluna.addWidget(self.logo)
        coluna.addSpacing(24)
        self.grupo_menu = QButtonGroup(self)
        self.itens_menu: list[QPushButton] = []
        for numero, nome in enumerate(PAGINAS):
            item = QPushButton(nome, objectName="item_menu", checkable=True)
            item.setCursor(Qt.PointingHandCursor)
            self.grupo_menu.addButton(item, numero)
            self.itens_menu.append(item)
            coluna.addWidget(item)
        self.itens_menu[0].setChecked(True)
        self.grupo_menu.idClicked.connect(self.abrir_pagina)
        coluna.addStretch(1)
        coluna.addWidget(QLabel(f"versão {__version__}", objectName="dica"))
        return menu

    def atualizar_dados(self) -> None:
        """Depois de gravar (ou, no modo consulta, a cada 10 s): listas e painel relidos."""
        self.pagina_rncs.atualizar()
        self.pagina_devolucoes.atualizar()
        self.pagina_acoes.atualizar()
        self.pagina_licoes.atualizar()
        self.pagina_indicadores.atualizar()
        self.pagina_lixeira.atualizar()
        rncs = self.pagina_rncs.rncs
        self.valores_painel["RNCs abertas"].setText(str(len(rncs)))
        acoes = self.pagina_acoes.acoes
        self.valores_painel["Eficácia a verificar"].setText(str(sum(
            1 for a in acoes if situacao(a) == "D8 — verificar eficácia")))
        com_acao = set(self.repo.acoes_da_rnc())
        self.valores_painel["Reincidência sem ação"].setText(
            str(reincidencias_sem_acao(rncs, com_acao)))

    def abrir_pagina(self, numero: int) -> None:
        self.itens_menu[numero].setChecked(True)
        self.paginas.setCurrentIndex(numero)

    def _cabecalho(self) -> QHBoxLayout:
        """Título e uma frase de resumo à esquerda; à direita, o tema e o modo."""
        titulo = f"{TITULO} — TESTE" if self.de_teste else TITULO
        textos = QVBoxLayout()
        textos.setSpacing(0)
        textos.addWidget(QLabel(titulo, objectName="titulo"))
        self.subtitulo = QLabel("Registro, análise e acompanhamento das não conformidades",
                                objectName="subtitulo")
        textos.addWidget(self.subtitulo)
        linha = QHBoxLayout()
        linha.addLayout(textos)
        linha.addStretch(1)
        self.rotulo_modo = RotuloClicavel("Modo edição", objectName="modo")
        self.rotulo_modo.clicado.connect(self.pedir_edicao)
        self.botao_atualizar = QPushButton("Atualizar", objectName="canto")
        self.botao_atualizar.setToolTip("Mostra agora o que o outro computador mudou "
                                        "(sozinho, a tela se atualiza a cada 10 segundos).")
        self.botao_atualizar.clicked.connect(self.atualizar_agora)
        self.botao_pedir = QPushButton("Pedir edição", objectName="canto")
        self.botao_pedir.setToolTip("Pede para quem está editando liberar a edição para você.")
        self.botao_pedir.clicked.connect(self.pedir_edicao)
        por_icone(self.botao_atualizar, "refresh", CORES["titulo"])
        por_icone(self.botao_pedir, "back_hand", CORES["titulo"])
        self.cadeado = QLabel()
        self.cadeado.setPixmap(pixmap("lock_open", CORES["titulo"], 16))
        for botao in (self.botao_atualizar, self.botao_pedir):
            botao.hide()
        self.botao_tema = QToolButton(objectName="botao_tema")
        self.botao_tema.setCursor(Qt.PointingHandCursor)
        self.botao_tema.setIconSize(QSize(20, 20))
        self.botao_tema.clicked.connect(self.trocar_tema)
        self._pintar_botao_tema()
        canto = QHBoxLayout()
        canto.setSpacing(8)
        canto.addWidget(self.botao_atualizar)
        canto.addWidget(self.botao_pedir)
        canto.addWidget(self.botao_tema)
        canto.addSpacing(6)
        canto.addWidget(self.cadeado)
        canto.addWidget(self.rotulo_modo)
        linha.addLayout(canto)
        return linha

    def _pagina_painel(self) -> QWidget:
        """Cartões do mesmo tamanho; os números chegam nas próximas fases."""
        pagina = QWidget()
        coluna = QVBoxLayout(pagina)
        coluna.setContentsMargins(0, 14, 0, 0)
        faixa = QHBoxLayout()
        self.valores_painel: dict[str, QLabel] = {}
        for nome, dica in INDICADORES:
            cartao = QFrame(objectName="cartao")
            cartao.setToolTip(dica)
            dentro = QVBoxLayout(cartao)
            valor = QLabel("—", objectName="indicador")
            self.valores_painel[nome] = valor
            dentro.addWidget(valor)
            dentro.addWidget(QLabel(nome, objectName="nome_cartao"))
            dentro.addWidget(QLabel(dica, objectName="dica", wordWrap=True))
            dentro.addStretch(1)
            faixa.addWidget(cartao, 1)
        coluna.addLayout(faixa)
        coluna.addStretch(1)
        return pagina

    def _pintar_logo(self) -> None:
        arquivo_logo = recurso("logo_mg.png", self.pasta_dados)
        if arquivo_logo.is_file():
            # O menu é escuro nos dois temas: o logo fica sempre com a letra branca.
            self.logo.setPixmap(QPixmap(str(arquivo_logo)).scaledToHeight(
                56, Qt.SmoothTransformation))

    def _pintar_botao_tema(self) -> None:
        """No escuro mostra o sol (vai para o claro); no claro, a lua."""
        claro = tema_claro()
        self.botao_tema.setIcon(icone("dark_mode" if claro else "light_mode", CORES["titulo"]))
        self.botao_tema.setToolTip("Mudar para modo escuro" if claro
                                   else "Mudar para modo claro")

    def trocar_tema(self) -> None:
        """Claro ↔ escuro na hora, sem fechar nada; guarda a escolha da pessoa."""
        antigas = dict(CORES)
        novo = "escuro" if tema_claro() else "claro"
        aplicar_tema(novo)
        gravar_tema(novo)
        repintar_icones(antigas, CORES)
        self.setStyleSheet(estilo())
        self._pintar_logo()
        self._pintar_botao_tema()
        self.cadeado.setPixmap(pixmap("lock_open" if self._pode_editar else "lock",
                                      CORES["titulo"], 16))

    # --- Avisos flutuantes ------------------------------------------------------------------

    def mostrar_salvo(self) -> None:
        self.mostrar_aviso("✔ Salvo", CORES["dentro"], CORES["certo"])

    def mostrar_aviso(self, texto: str, fundo: str, borda: str, ms: int = 3500) -> None:
        self.aviso_salvo.setText(texto)
        self.aviso_salvo.setStyleSheet(f"background: {fundo}; color: #ffffff; "
                                       "font-size: 16pt; font-weight: bold; padding: 8px 40px; "
                                       f"border: 2px solid {borda}; border-radius: 6px;")
        self.relogio_salvo.setInterval(ms)
        self.aviso_salvo.adjustSize()
        pagina = self.paginas.mapTo(self, self.paginas.rect().topLeft())
        self.aviso_salvo.move(self.width() - self.aviso_salvo.width() - 24, pagina.y())
        self.aviso_salvo.show()
        self.aviso_salvo.raise_()
        self.relogio_salvo.stop()
        QTimer.singleShot(0, self.relogio_salvo.start)

    def _apagar_aviso(self) -> None:
        self.aviso_salvo.hide()
        if self.situacao_pedido == "aceito":
            self.situacao_pedido = ""
            self._contorno_do_modo()

    def _contorno_do_modo(self) -> None:
        """Contorno do texto do canto: amarelo = pedido esperando resposta; verde = aceito;
        vermelho = recusado."""
        cor = {"enviado": CORES["aviso"], "aceito": CORES["certo"],
               "recusado": CORES["botao"]}.get(self.situacao_pedido)
        self.rotulo_modo.setStyleSheet(f"border: 2px solid {cor}; border-radius: 3px;"
                                       if cor else "")

    # --- Trava de edição --------------------------------------------------------------------

    @staticmethod
    def agora() -> datetime.datetime:
        return datetime.datetime.now()

    def tem_alteracao(self) -> bool:
        """Algo digitado e não salvo (as telas de cadastro respondem a partir da fase 0.2)."""
        return False

    def tentar_editar(self, assumir_sinal: int | None = None) -> None:
        usuario, computador = self.identidade
        try:
            dono = self.repo.tentar_editar(usuario, computador, self.agora(), assumir_sinal)
        except ErroDeValidacao:  # banco ocupado: segue como estava e tenta no próximo sinal
            return
        self.aplicar_modo(dono)

    def aplicar_modo(self, dono: Trava | None) -> None:
        """dono None = esta janela edita; senão, modo consulta mostrando quem edita."""
        pode = dono is None and not self.repo.modo_consulta
        self.cadeado.setPixmap(pixmap("lock_open" if pode else "lock", CORES["titulo"], 16))
        estava_consultando = not self._pode_editar
        self._pode_editar = pode
        self.setWindowTitle(self.titulo_janela if pode
                            else f"{self.titulo_janela} — SOMENTE CONSULTA")
        self.relogio.setInterval(int((INTERVALO_SINAL if pode else INTERVALO_CONSULTA)
                                     .total_seconds() * 1000))
        pede = not pode and self.copia_de is None and self.identidade is not None
        self.botao_pedir.setVisible(pede)
        self.botao_pedir.setEnabled(not self.pedido_enviado)
        self.botao_pedir.setText("Pedido enviado" if self.pedido_enviado else "Pedir edição")
        self.botao_atualizar.setVisible(pede and dono is not None)
        self.pagina_rncs.definir_modo(pode)
        self.pagina_devolucoes.definir_modo(pode)
        self.pagina_acoes.definir_modo(pode)
        self.pagina_licoes.definir_modo(pode)
        self.pagina_lixeira.definir_modo(pode)
        if pode:
            if estava_consultando and self.identidade is not None:
                self.situacao_pedido = "aceito"
                self.mostrar_aviso("✔ Edição liberada: agora você pode editar",
                                   CORES["dentro"], CORES["certo"], 6000)
            self.pedido_enviado = False
            self.rotulo_modo.setText("Modo edição")
            self.rotulo_modo.setCursor(Qt.ArrowCursor)
            self.rotulo_modo.setToolTip("")
            self._contorno_do_modo()
            return
        if self.situacao_pedido == "aceito":
            self.situacao_pedido = ""
        self._contorno_do_modo()
        self.observador.ver(dono.sinal if dono else None, self.agora())
        if self.copia_de is not None:
            self.rotulo_modo.setText("Modo consulta - cópia do banco")
            self.rotulo_modo.setCursor(Qt.ArrowCursor)
            self.rotulo_modo.setToolTip("Este banco é uma cópia: veja o aviso amarelo.")
            return
        texto = f"Modo consulta - {dono.usuario} - {dono.computador}" if dono else "Modo consulta"
        if self.situacao_pedido in ("enviado", "recusado"):
            texto += f" - pedido {self.situacao_pedido}"
        self.rotulo_modo.setText(texto)
        self.rotulo_modo.setCursor(Qt.PointingHandCursor)
        self.rotulo_modo.setToolTip("Outra pessoa está editando; aqui só se vê. Clique para pedir "
                                    "que ela libere a edição.")

    def mudar_pasta_oficial(self) -> None:
        texto, ok = QInputDialog.getText(
            self, "A pasta oficial mudou para cá?",
            "Só confirme se o programa foi MOVIDO para esta pasta e todos vão abrir daqui.\n"
            "Se esta é só uma cópia, cancele: o que for gravado aqui não vai para o oficial.\n\n"
            "Digite MUDAR para confirmar:")
        if ok and not self.confirmar_pasta_oficial(texto):
            QMessageBox.warning(self, "Não mudou", "Nada foi mudado: era preciso digitar MUDAR.")

    def confirmar_pasta_oficial(self, texto: str) -> bool:
        """Com MUDAR digitado, este lugar vira o oficial e o programa volta ao normal."""
        if texto.strip().upper() != "MUDAR":
            return False
        self.repo.marcar_pasta_oficial(local_do_banco(self.pasta_dados / NOME_BANCO))
        self.copia_de = None
        self.aviso_copia.hide()
        self.repo.modo_consulta = False
        if self.identidade is not None:
            self._ligar_trava()
        else:
            self.aplicar_modo(None)
        return True

    def pedir_edicao(self) -> None:
        """Clique no texto do modo consulta: pede para quem edita liberar."""
        if not self.repo.modo_consulta or self.identidade is None or self.copia_de is not None:
            return
        usuario, computador = self.identidade
        try:
            enviado = self.repo.pedir_edicao(usuario, computador, self.agora())
        except ErroDeValidacao:
            return
        if not enviado:  # ninguém editando: já passa para edição
            self.tentar_editar()
            return
        self.pedido_enviado, self.situacao_pedido = True, "enviado"
        self.aplicar_modo(self.repo.obter_trava())

    def verificar_pedido(self) -> None:
        """A cada 5 s. Quem edita: mostra o pedido. Quem pediu: vê se foi liberado ou recusado."""
        trava = self.repo.obter_trava()
        if not self.repo.modo_consulta:
            if trava and trava.pedido_usuario:
                chave = (trava.pedido_usuario, trava.pedido_computador, trava.pedido_em)
                if chave != self._pedido_mostrado:
                    self._pedido_mostrado = chave
                    self._mostrar_pedido(trava)
            return
        if not self.pedido_enviado:
            return
        if trava is None:
            self.tentar_editar()  # liberou: passa para edição
        elif trava.pedido_usuario is None:
            self.pedido_enviado, self.situacao_pedido = False, "recusado"
            self.aplicar_modo(trava)
            self.mostrar_aviso(f"✖ Pedido recusado: {trava.usuario} continua editando",
                               CORES["fora"], CORES["botao"], 6000)

    def _mostrar_pedido(self, trava: Trava) -> None:
        texto = (f"{trava.pedido_usuario} ({trava.pedido_computador}) pediu para editar o "
                 "programa.\n\nSe liberar, este computador passa para o modo consulta.")
        if self.tem_alteracao():
            texto += "\n\nAtenção: há alterações digitadas e não salvas. Salve antes de liberar."
        caixa = QMessageBox(QMessageBox.Question, "Pedido para editar", texto, parent=self)
        liberar = caixa.addButton("Liberar agora", QMessageBox.AcceptRole)
        caixa.addButton("Continuar editando", QMessageBox.RejectRole)
        caixa.setModal(False)  # não trava o programa de quem está editando
        caixa.buttonClicked.connect(lambda botao: self.responder_pedido(botao is liberar))
        self.caixa_pedido = caixa
        caixa.show()

    def responder_pedido(self, liberar: bool) -> None:
        if self.caixa_pedido is not None:
            self.caixa_pedido.close()
            self.caixa_pedido = None
        if self.repo.modo_consulta:
            return
        if liberar:
            self.repo.liberar_trava()
            self.repo.modo_consulta = True
            self.liberou_parado_em = self.agora()  # não pega de volta sozinho
            self.aplicar_modo(None)
        else:
            self.repo.recusar_pedido()

    def eventFilter(self, objeto, evento) -> bool:  # noqa: N802 — nome exigido pelo Qt
        if evento.type() in (QEvent.MouseButtonPress, QEvent.KeyPress, QEvent.Wheel):
            self.ultima_atividade = self.agora()
        return super().eventFilter(objeto, evento)

    def _parado_sem_pendencia(self) -> bool:
        """30 minutos sem mouse nem teclado e nada digitado sem salvar."""
        if self.agora() - self.ultima_atividade < TEMPO_PARADO:
            return False
        janela_aberta = QApplication.activeModalWidget() is not None
        return not janela_aberta and not self.tem_alteracao()

    def a_cada_sinal(self) -> None:
        """Quem edita (a cada 30 s) avisa que continua; quem consulta (a cada 10 s) relê e passa
        sozinho para edição quando ninguém mais estiver editando."""
        agora = self.agora()
        if not self.repo.modo_consulta:
            if self._parado_sem_pendencia():
                self.repo.liberar_trava()
                self.repo.modo_consulta = True
                self.liberou_parado_em = agora
                if self.caixa_pedido is not None:
                    self.caixa_pedido.close()
                    self.caixa_pedido = None
                self.aplicar_modo(None)
            elif not self.repo.dar_sinal(agora):
                self.aplicar_modo(self.repo.obter_trava())  # outro assumiu: vira consulta
            return
        dono = self.repo.obter_trava()
        self.observador.ver(dono.sinal if dono else None, agora)
        voltou = self.liberou_parado_em is None or self.ultima_atividade > self.liberou_parado_em
        if voltou and (dono is None or self.observador.parado(agora)):
            self.tentar_editar(self.observador.sinal if dono else None)
        if self.repo.modo_consulta:
            self.aplicar_modo(self.repo.obter_trava())
            self.atualizar_dados()  # quem consulta vê sozinho o que o outro gravou
        else:
            self.liberou_parado_em = None

    def atualizar_agora(self) -> None:
        """Botão "Atualizar" do modo consulta: o mesmo que acontece sozinho a cada 10 s."""
        self.a_cada_sinal()
        if self.repo.modo_consulta:
            self.mostrar_aviso("↻ Atualizado", "#424242", CORES["borda"], 1500)

    def closeEvent(self, evento) -> None:  # noqa: N802 — nome exigido pelo Qt
        self.relogio.stop()
        self.relogio_pedido.stop()
        if self.identidade is not None and not self.repo.modo_consulta:
            self.repo.liberar_trava()
        super().closeEvent(evento)
