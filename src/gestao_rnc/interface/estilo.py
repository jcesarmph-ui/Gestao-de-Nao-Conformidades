"""Tema e cores — o mesmo padrão visual de todos os programas da MG (ver CLAUDE.md do usuário).

Fundo preto, contornos e títulos brancos; vermelho só no botão principal e em erros/problemas;
amarelo em avisos; verde no que está certo. Modo claro (cinza) escolhido por cada pessoa.
Copiado do SistemaCalibracao 1.4.1 (`interface/estilo.py`), sem as faixas próprias de lá.
"""

from gestao_rnc.interface.tema_icones import arquivo_do_icone

# Cada cor tem um nome; cada tema é uma tabela com os mesmos nomes (pedido de 2026-11-10: modo
# claro e escuro escolhido pela pessoa). O escuro é o padrão de todos os programas da MG.
ESCURO = {
    "fundo": "#000000", "caixa": "#0a0a0a", "campo": "#161616", "campo_borda": "#3a3a3a",
    "borda": "#e0e0e0", "titulo": "#ffffff", "selecao": "#424242", "botao": "#c62828",
    "botao_mouse": "#e53935",
    # Passar o mouse no que é clicável clareia (pedido de 2026-11-03, item 2 do teste).
    "mouse": "#2e2e2e", "mouse_tabela": "#1e1e1e", "mouse_painel": "#161616",
    "certo": "#43a047", "aviso": "#ffd54f", "erro": "#ef5350", "dentro": "#1b5e20",
    "fora": "#b71c1c",
    "texto": "#f0f0f0", "texto_campo": "#ffffff", "dica": "#9e9e9e", "desativado": "#6e6e6e",
    "desativado_dia": "#5a5a5a", "selecao_texto": "#ffffff", "selecao_linha": "#ffffff",
    "aviso_fundo": "#ffd54f", "neutra_fundo": "#161616", "neutra_letra": "#9e9e9e",
}

# Tema claro: contornos e títulos escuros sobre fundo claro. O amarelo de aviso, como letra, fica
# num âmbar escuro (amarelo-claro sobre branco não se lê); como fundo continua o amarelo.
_CLARO = {
    "botao": "#c62828", "botao_mouse": "#e53935", "certo": "#2e7d32", "aviso": "#8d6e00",
    "erro": "#c62828", "dentro": "#1b5e20", "fora": "#b71c1c", "aviso_fundo": "#ffd54f",
}
# Escolhido pelo usuário por foto em 2026-11-10 (entre cinza, gelo e branco).
CLARO = {
    **_CLARO,
    "fundo": "#c9c9c9", "caixa": "#dedede", "campo": "#f5f5f5", "campo_borda": "#8a8a8a",
    "borda": "#2b2b2b", "titulo": "#111111", "selecao": "#a9a9a9", "mouse": "#cfcfcf",
    "mouse_tabela": "#d2d2d2", "mouse_painel": "#d4d4d4", "texto": "#141414",
    "texto_campo": "#000000", "dica": "#555555", "desativado": "#8f8f8f",
    "desativado_dia": "#9a9a9a", "selecao_texto": "#000000", "selecao_linha": "#2b2b2b",
    "neutra_fundo": "#bdbdbd", "neutra_letra": "#424242",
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
QLineEdit, QComboBox, QDateEdit {{ background: {campo}; border: 1px solid {campo_borda};
    border-radius: 4px; padding: 6px; color: {texto_campo}; selection-background-color: {selecao};
    selection-color: {selecao_texto}; }}
QLineEdit:focus, QComboBox:focus {{ border: 1px solid {borda}; }}
QComboBox:hover:enabled {{ background: {mouse}; }}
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
#titulo {{ font-size: 22pt; font-weight: bold; letter-spacing: 3px; color: {titulo}; }}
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
                         calendario=arquivo_do_icone("calendar_month", CORES["titulo"]))
