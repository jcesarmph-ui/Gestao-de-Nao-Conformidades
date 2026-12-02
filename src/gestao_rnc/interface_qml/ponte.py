"""Ponte entre o Python e a tela em QML (fase 0.7).

Em QML, a tela (arquivos .qml) só desenha; os números vêm daqui. Esta classe é um QObject: cada
`Property` vira um valor que o QML lê (ex.: `ponte.cartoes`) e cada `Slot` vira uma função que o
QML chama (ex.: `ponte.trocarTema()`). Quando um valor muda, o sinal `mudou` avisa o QML, que
redesenha sozinho.

As regras (`regras/`) e o banco (`dados/`) são os mesmos da interface antiga.
"""

import datetime
import tempfile
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QColor, QImage

from gestao_rnc import __version__
from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.recursos import recurso
from gestao_rnc.interface.tema_icones import arquivo_do_icone
from gestao_rnc.regras import indicadores as ind
from gestao_rnc.regras.acao_corretiva import numero_por_extenso as numero_ac
from gestao_rnc.regras.acao_corretiva import reincidencias_sem_acao, situacao
from gestao_rnc.regras.codigos import DEFEITOS
from gestao_rnc.regras.rnc import pendencias

# Cores. Estrutura (pedido de 2026-11-30, "está muito genérico"): fundo da janela em degradê,
# um PALCO (painel grande com cor própria) onde ficam as páginas, cartões num tom diferente do
# palco e o menu também em degradê.
# Significado das cores igual em todos os programas: vermelho = ação principal/erro,
# amarelo = aviso, verde = certo.
SIGNIFICADO = {
    "escuro": {"principal": "#c62828", "principalMouse": "#e53935", "certo": "#43a047",
               "aviso": "#ffd54f", "erro": "#ef5350", "avisoTexto": "#ffd54f"},
    "claro": {"principal": "#c62828", "principalMouse": "#e53935", "certo": "#2e7d32",
              "aviso": "#ffd54f", "erro": "#c62828", "avisoTexto": "#8d6e00"},
}


def _paleta(escuro: dict, claro: dict) -> dict:
    return {"escuro": {**escuro, **SIGNIFICADO["escuro"]},
            "claro": {**claro, **SIGNIFICADO["claro"]}}


# Índigo (escolhido pelo usuário em 2026-11-30): roxo-azulado profundo, destaque lavanda.
TEMAS = _paleta(
    {"fundoTopo": "#211d52", "fundoBase": "#0a0920", "menuTopo": "#18153f",
     "menuBase": "#08071a", "palco": "#1c1947", "palcoBorda": "#3a3580",
     "fundo": "#1c1947", "cartao": "#27235e", "texto": "#ecebff", "dica": "#a7a3d6",
     "linha": "#36317a", "pilula": "#b6abff", "pilulaTexto": "#1d1060", "numero": "#c2b8ff",
     "menuTexto": "#d0ccf5", "mouse": "#332e74", "campo": "#16143a", "info": "#8c7ff0"},
    {"fundoTopo": "#d6d2f2", "fundoBase": "#aea6e0", "menuTopo": "#262063",
     "menuBase": "#120f38", "palco": "#f3f1fd", "palcoBorda": "#bcb5e6",
     "fundo": "#f3f1fd", "cartao": "#ffffff", "texto": "#1b1840", "dica": "#625d8c",
     "linha": "#e1ddf6", "pilula": "#b6abff", "pilulaTexto": "#1d1060", "numero": "#4b3fb0",
     "menuTexto": "#d0ccf5", "mouse": "#e7e3fa", "campo": "#f8f7fe", "info": "#4b3fb0"})
PAGINAS = ["Painel", "RNCs", "Devoluções", "Ações corretivas", "Lições aprendidas",
           "Indicadores", "Lixeira"]


def logo_com_letra_preta(origem: Path) -> Path:
    """Cópia do logo com as letras brancas pintadas de preto (para o tema claro).

    Só os pontos quase brancos mudam; o símbolo colorido fica igual.
    """
    imagem = QImage(str(origem)).convertToFormat(QImage.Format_ARGB32)
    for y in range(imagem.height()):
        for x in range(imagem.width()):
            cor = imagem.pixelColor(x, y)
            if cor.alpha() > 0 and min(cor.red(), cor.green(), cor.blue()) > 200:
                imagem.setPixelColor(x, y, QColor(20, 20, 20, cor.alpha()))
    destino = Path(tempfile.gettempdir()) / "gestao_rnc_logo_claro.png"
    imagem.save(str(destino))
    return destino


class Ponte(QObject):
    mudou = Signal()          # dados do painel mudaram
    temaMudou = Signal()      # noqa: N815 — nomes em camelCase, como o QML espera
    pediuPagina = Signal(int)  # noqa: N815 — clique no menu: a janela troca a página
    paginaMudou = Signal()    # noqa: N815

    def __init__(self, repo: Repositorio, pasta_dados: Path, tema: str = "escuro",
                 hoje: datetime.date | None = None, ao_trocar_tema=None) -> None:
        super().__init__()
        self.repo = repo
        self.pasta_dados = pasta_dados
        self._tema = tema if tema in TEMAS else "escuro"
        self._hoje = hoje
        self.ao_trocar_tema = ao_trocar_tema   # grava a escolha da pessoa (QSettings)
        self._cartoes: list[dict] = []
        self._ultimas: list[dict] = []
        self._pareto: list[dict] = []
        self._logo_claro: Path | None = None
        self._pagina = 0
        self.atualizar()

    # --- Valores que o QML lê ---------------------------------------------------------------

    @Property(str, constant=True)
    def versao(self) -> str:
        return __version__

    @Property("QVariantList", constant=True)
    def paginas(self) -> list[str]:
        return PAGINAS

    @Property(str, notify=temaMudou)
    def tema(self) -> str:
        return self._tema

    @Property("QVariantMap", notify=temaMudou)
    def cores(self) -> dict:
        return TEMAS[self._tema]

    @Property(QUrl, notify=temaMudou)
    def logo(self) -> QUrl:
        arquivo = recurso("logo_mg.png", self.pasta_dados)
        if not arquivo.is_file():
            return QUrl()
        # O menu é escuro nas duas versões: o logo fica sempre com a letra branca.
        if self._tema == "claro" and TEMAS["claro"].get("menuClaro"):
            if self._logo_claro is None:
                self._logo_claro = logo_com_letra_preta(arquivo)
            arquivo = self._logo_claro
        return QUrl.fromLocalFile(str(arquivo))

    @Property("QVariantList", notify=mudou)
    def cartoes(self) -> list[dict]:
        return self._cartoes

    @Property("QVariantList", notify=mudou)
    def ultimas(self) -> list[dict]:
        return self._ultimas

    @Property("QVariantList", notify=mudou)
    def pareto(self) -> list[dict]:
        return self._pareto

    @Property(str, notify=mudou)
    def anoAtual(self) -> str:  # noqa: N802
        return str(self.hoje().year)

    # --- Funções que o QML chama ------------------------------------------------------------

    @Slot(str, str, result=QUrl)
    def icone(self, nome: str, cor: str) -> QUrl:
        """Ícone Material pintado na cor pedida (arquivo na pasta temporária)."""
        return QUrl.fromLocalFile(str(arquivo_do_icone(nome, cor)))

    @Slot()
    def trocarTema(self) -> None:  # noqa: N802
        self._tema = "claro" if self._tema == "escuro" else "escuro"
        if self.ao_trocar_tema:
            self.ao_trocar_tema(self._tema)
        self.temaMudou.emit()

    @Property(int, notify=paginaMudou)
    def paginaAtual(self) -> int:  # noqa: N802
        return self._pagina

    @Slot(int)
    def abrirPagina(self, numero: int) -> None:  # noqa: N802
        """Clique no menu: marca a página (pílula azul) e pede à janela para mostrá-la."""
        self.marcar_pagina(numero)
        self.pediuPagina.emit(numero)

    def marcar_pagina(self, numero: int) -> None:
        if numero != self._pagina:
            self._pagina = numero
            self.paginaMudou.emit()

    def definir_tema(self, tema: str) -> None:
        """A janela trocou o tema: o QML acompanha (sem gravar de novo)."""
        if tema in TEMAS and tema != self._tema:
            self._tema = tema
            self.temaMudou.emit()

    @Slot()
    def atualizar(self) -> None:
        hoje = self.hoje()
        rncs = self.repo.listar_rncs()
        acoes = self.repo.listar_acoes()
        ligacoes = self.repo.acoes_da_rnc()
        do_ano = [r for r in rncs if r.chegada and r.chegada.year == hoje.year]
        devolucoes_mes = sum(1 for d in self.repo.listar_devolucoes() if d.recebida_em
                             and (d.recebida_em.year, d.recebida_em.month)
                             == (hoje.year, hoje.month))
        reincidencia = reincidencias_sem_acao(rncs, set(ligacoes))
        self._cartoes = [
            {"valor": len(do_ano), "nome": f"RNCs em {hoje.year}",
             "dica": "Registros de não conformidade que chegaram este ano"},
            {"valor": devolucoes_mes, "nome": "Devoluções no mês",
             "dica": "Devoluções de material (RRDM) recebidas neste mês"},
            {"valor": sum(1 for a in acoes if not a.encerrada_em),
             "nome": "Ações corretivas abertas",
             "dica": "Ações corretivas (8D) ainda não encerradas"},
            {"valor": sum(1 for a in acoes if situacao(a) == "D8 — verificar eficácia"),
             "nome": "Eficácia a verificar",
             "dica": "Ações implantadas que precisam ser conferidas: o problema voltou?"},
            {"valor": reincidencia, "nome": "Reincidência sem ação",
             "dica": "Problemas repetidos (mesmo defeito 3× no mesmo cliente em 90 dias)"
              " sem ação corretiva"},
        ]
        nomes = dict(DEFEITOS)
        self._ultimas = []
        for r in rncs[:14]:
            acao = ligacoes.get(r.id)
            if acao:
                etiqueta, cor = numero_ac(acao[0][1]), "info"
            elif pendencias(r):
                etiqueta, cor = "Falta preencher", "aviso"
            else:
                etiqueta, cor = "Completa", "certo"
            self._ultimas.append({
                "numero": r.numero, "cliente": r.cliente,
                "defeito": nomes.get(r.defeito, "—"), "etiqueta": etiqueta, "cor": cor})
        barras = ind.pareto_defeitos([r for r in do_ano if r.defeito])[:10]
        maior = barras[0].quantidade if barras else 1
        self._pareto = [{"nome": nomes.get(b.nome.split(" ", 1)[0], b.nome),
                         "quantidade": b.quantidade, "fracao": b.quantidade / maior}
                        for b in barras]
        self.mudou.emit()

    def hoje(self) -> datetime.date:
        return self._hoje or datetime.date.today()
