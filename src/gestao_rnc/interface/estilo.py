"""Tema e cores do GestaoRNC.

Base copiada do SistemaCalibracao 1.4.1 (`interface/estilo.py`), mas com identidade própria
(escolha do usuário em 2026-11-24): menu lateral, escuro **azul-noite** e claro **gelo azulado**.
Continua valendo o significado das cores: vermelho só no botão principal e em erros/problemas;
amarelo em avisos; verde no que está certo.
"""

from gestao_rnc.interface.tema_icones import arquivo_do_icone

# Cada cor tem um nome; cada tema é uma tabela com os mesmos nomes (pedido de 2026-11-10: modo
# claro e escuro escolhido pela pessoa). O escuro é o padrão de todos os programas da MG.
ESCURO = {
    "fundo": "#0d1b2a", "caixa": "#13263a", "campo": "#1b3049", "campo_borda": "#2f4a6b",
    "borda": "#4f6f94", "titulo": "#ffffff", "selecao": "#2f4a6b", "botao": "#c62828",
    "botao_mouse": "#e53935",
    # Passar o mouse no que é clicável clareia (pedido de 2026-11-03, item 2 do teste).
    "mouse": "#24405f", "mouse_tabela": "#1b3049", "mouse_painel": "#1b3049",
    "certo": "#43a047", "aviso": "#ffd54f", "erro": "#ef5350", "dentro": "#1b5e20",
    "fora": "#b71c1c",
    "texto": "#e3ecf5", "texto_campo": "#ffffff", "dica": "#90a4ba", "desativado": "#5d7088",
    "desativado_dia": "#4f6177", "selecao_texto": "#ffffff", "selecao_linha": "#ffffff",
    "aviso_fundo": "#ffd54f", "neutra_fundo": "#1b3049", "neutra_letra": "#90a4ba",
    # Menu lateral: sempre escuro (nos dois temas), com o item aberto em azul.
    "lateral": "#08131f", "menu": "#b8c7d8", "menu_mouse": "#13263a", "destaque": "#4f8fd6",
}

# Tema claro: contornos e títulos escuros sobre fundo claro. O amarelo de aviso, como letra, fica
# num âmbar escuro (amarelo-claro sobre branco não se lê); como fundo continua o amarelo.
_CLARO = {
    "botao": "#c62828", "botao_mouse": "#e53935", "certo": "#2e7d32", "aviso": "#8d6e00",
    "erro": "#c62828", "dentro": "#1b5e20", "fora": "#b71c1c", "aviso_fundo": "#ffd54f",
}
CLARO = {
    **_CLARO,
    "fundo": "#e8eef5", "caixa": "#f7fafd", "campo": "#ffffff", "campo_borda": "#a9bacd",
    "borda": "#7d93ad", "titulo": "#0f2a44", "selecao": "#c9d7e6", "mouse": "#dde7f2",
    "mouse_tabela": "#e3ebf4", "mouse_painel": "#e6edf5", "texto": "#14283d",
    "texto_campo": "#000000", "dica": "#5b6f85", "desativado": "#8a9bb0",
    "desativado_dia": "#9aa9bb", "selecao_texto": "#000000", "selecao_linha": "#0f2a44",
    "neutra_fundo": "#dde7f2", "neutra_letra": "#3d5168",
    "lateral": "#0f2a44", "menu": "#c3d2e2", "menu_mouse": "#1b3d5e", "destaque": "#1f5f9e",
}
TEMAS = {"escuro": ESCURO, "claro": CLARO}

# As telas leem daqui; `aplicar_tema` troca o conteúdo (o mesmo dicionário, então quem já
# importou CORES enxerga a troca). Deve ser chamado antes de montar as janelas.
CORES = dict(ESCURO)
_tema = ["escuro"]


ESTILO = """
QWidget {{ font-size: 13pt; color: {texto}; font-family: "Segoe UI"; }}
QMainWindow, #central, #rolagem_central {{ background: {fundo}; }}
QDialog, QMessageBox {{ background: {caixa}; }}
QMessageBox {{ border: 1px solid {borda}; }}
QGroupBox {{ font-weight: bold; background: {caixa}; border: 1px solid {borda};
             border-radius: 6px; margin-top: 12px; padding: 8px 8px 4px 8px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 4px; color: {titulo}; }}
QGroupBox QLabel {{ font-weight: normal; }}
QLineEdit, QComboBox, QDateEdit, QPlainTextEdit, QTextBrowser {{ background: {campo};
    border: 1px solid {campo_borda};
    border-radius: 4px; padding: 6px; color: {texto_campo}; selection-background-color: {selecao};
    selection-color: {selecao_texto}; }}
QLineEdit:focus, QComboBox:focus, QPlainTextEdit:focus {{ border: 1px solid {borda}; }}
QComboBox:hover:enabled {{ background: {mouse}; }}
/* Seta moderna (Material Symbols "expand_more") no lugar da setinha do Windows. */
QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right;
    width: 32px; border: none; background: transparent; }}
QComboBox::down-arrow {{ image: url({seta}); width: 22px; height: 22px; }}
QComboBox::down-arrow:on {{ top: 1px; }}
QComboBox QAbstractItemView {{ background: {campo}; color: {texto};
    selection-background-color: {selecao}; selection-color: {selecao_texto}; }}
QListView#sugestoes {{ background: {campo}; color: {texto}; border: 1px solid {borda};
    selection-background-color: {selecao}; selection-color: {selecao_texto}; outline: none; }}
QListView#sugestoes::item {{ padding: 4px 6px; }}
QListView#sugestoes::item:hover {{ background: {mouse}; }}
QPushButton {{ background: {campo}; border: 1px solid {borda}; border-radius: 6px; padding: 10px; }}
QPushButton:hover:enabled {{ background: {mouse}; color: {texto_campo}; }}
QPushButton:disabled {{ color: {desativado}; border: 1px solid {campo_borda}; }}
/* Campo de data: no lugar da setinha, o ícone de calendário (pedido de 2026-11-10). */
QDateEdit::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right;
    width: 34px; border: none; }}
QDateEdit::down-arrow {{ image: url({calendario}); width: 24px; height: 24px; }}
QToolButton#calendario {{ background: {campo}; border: 1px solid {campo_borda};
    border-radius: 4px; padding: 4px; }}
QToolButton#calendario:hover {{ background: {mouse}; border: 1px solid {borda}; }}
QCalendarWidget QWidget {{ alternate-background-color: {campo}; }}
QCalendarWidget QAbstractItemView {{ background: {campo}; color: {texto};
    selection-background-color: {selecao}; selection-color: {selecao_texto}; outline: none; }}
QCalendarWidget QAbstractItemView:disabled {{ color: {desativado_dia}; }}
QCalendarWidget #qt_calendar_navigationbar {{ background: {caixa};
                                              border-bottom: 1px solid {campo_borda}; }}
QCalendarWidget QToolButton {{ color: {titulo}; background: transparent; padding: 4px 10px;
                               border: none; font-weight: bold; }}
QCalendarWidget QToolButton:hover {{ background: {mouse}; border-radius: 4px; }}
QCalendarWidget QMenu {{ background: {campo}; color: {texto}; }}
QCalendarWidget QMenu::item:selected {{ background: {selecao}; }}
QCalendarWidget QSpinBox {{ background: {campo}; color: {texto_campo};
                            border: 1px solid {campo_borda};
                            selection-background-color: {selecao}; }}
QToolTip {{ background: {campo}; color: {texto}; border: 1px solid {borda}; }}
QTabWidget::pane {{ border: 1px solid {borda}; border-radius: 6px; background: {caixa};
                    top: -1px; }}
QTabBar::tab {{ background: {campo}; border: 1px solid {campo_borda}; padding: 8px 22px;
                margin-right: 4px; border-top-left-radius: 6px; border-top-right-radius: 6px; }}
QTabBar::tab:hover:!selected {{ background: {mouse}; color: {texto_campo}; }}
QTabBar::tab:selected {{ background: {caixa}; border: 1px solid {borda}; border-bottom: none;
                         font-weight: bold; color: {titulo}; }}
QTableWidget {{ background: {caixa}; gridline-color: {campo_borda}; border: none;
                selection-background-color: {selecao}; selection-color: {selecao_texto}; }}
QTableView::item {{ padding: 0 8px; }}
QTableView[clicavel="true"]::item:hover {{ background: {mouse_tabela}; }}
QTableView::item:selected, QTableView::item:selected:!active {{
    background: {selecao}; color: {selecao_texto};
    border-top: 2px solid {selecao_linha}; border-bottom: 2px solid {selecao_linha}; }}
QHeaderView::section {{ background: {campo}; color: {titulo}; font-weight: bold; padding: 6px;
                        border: none; border-right: 1px solid {campo_borda};
                        border-bottom: 1px solid {borda}; }}
QTableCornerButton::section {{ background: {campo}; border: none; }}
QTableView::indicator {{ width: 18px; height: 18px; border: 1px solid {borda}; border-radius: 3px;
                         background: {campo}; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border: 1px solid {borda}; border-radius: 3px;
                       background: {campo}; }}
QTableView::indicator:checked, QCheckBox::indicator:checked {{ background: {titulo}; }}
QCheckBox::indicator:hover:enabled, QTableView::indicator:hover {{ background: {mouse}; }}
QCheckBox::indicator:disabled {{ border: 1px solid {campo_borda}; }}
QScrollBar:vertical {{ background: {caixa}; width: 14px; }}
QScrollBar::handle:vertical {{ background: {campo_borda}; border-radius: 6px; min-height: 30px; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: {caixa}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0px; }}
#titulo {{ font-size: 20pt; font-weight: bold; letter-spacing: 3px; color: {titulo}; }}
#principal {{ background: {botao}; color: #ffffff; border: none; font-size: 20pt;
              font-weight: bold; letter-spacing: 4px; }}
#principal:hover {{ background: {botao_mouse}; }}
/* Botão sol/lua do tema: contorno de botão, clareia com o mouse, afunda ao clicar. */
QToolButton#botao_tema {{ background: {campo}; border: 1px solid {borda}; border-radius: 6px;
    padding: 3px; }}
QToolButton#botao_tema:hover {{ background: {mouse}; }}
QToolButton#botao_tema:pressed {{ background: {selecao}; padding: 4px 2px 2px 4px; }}
#indicador {{ font-size: 28pt; font-weight: bold; }}
#dica {{ color: {dica}; font-style: italic; }}
#avisos {{ color: {aviso}; }}
#erro {{ color: {erro}; }}
#modo {{ color: {titulo}; font-size: 10pt; padding: 1px 4px; }}
#canto {{ font-size: 10pt; padding: 2px 12px; border-radius: 4px; }}
/* Menu lateral (identidade do GestaoRNC): faixa escura à esquerda nos dois temas. */
#lateral {{ background: {lateral}; }}
#lateral QLabel, #lateral #dica {{ color: {menu}; background: transparent; }}
QPushButton#item_menu {{ background: transparent; color: {menu}; border: none;
    border-radius: 8px; padding: 9px 14px; text-align: left; }}
QPushButton#item_menu:hover {{ background: {menu_mouse}; color: #ffffff; }}
QPushButton#item_menu:checked {{ background: {destaque}; color: #ffffff; font-weight: bold; }}
#cartao {{ background: {caixa}; border: 1px solid {borda}; border-radius: 12px; }}
#cartao QLabel {{ background: transparent; }}
#numero_rnc {{ font-size: 18pt; font-weight: bold; color: {titulo}; }}
QLineEdit:read-only, QPlainTextEdit[readOnly="true"] {{ border: 1px solid {caixa}; }}
#nome_cartao {{ color: {titulo}; font-weight: bold; }}
#subtitulo {{ color: {dica}; font-style: italic; font-size: 12pt; }}
RotuloClicavel#modo:hover {{ background: {mouse}; border-radius: 3px; }}
PainelClicavel:hover {{ background: {mouse_painel}; }}
"""


def aplicar_tema(nome: str) -> None:
    """Troca as cores do programa (antes de montar as janelas). Nome desconhecido = escuro."""
    nome = nome if nome in TEMAS else "escuro"
    CORES.clear()
    CORES.update(TEMAS[nome])
    _tema[0] = nome


def tema_atual() -> str:
    return _tema[0]


def tema_claro() -> bool:
    return _tema[0] != "escuro"


def estilo() -> str:
    return ESTILO.format(**CORES,
                         calendario=arquivo_do_icone("calendar_month", CORES["titulo"]),
                         seta=arquivo_do_icone("expand_more", CORES["titulo"]))
