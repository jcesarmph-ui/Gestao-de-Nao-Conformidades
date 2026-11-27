"""Página RNCs em QML (fase 0.7): pesquisa, contagem, NOVA RNC e a lista.

Mesmo comportamento da lista antiga (`interface/paginas.py` `PaginaRncs`): pesquisa sem ligar
para maiúsculas/acentos em nº, cliente, lote, NF, OF, defeito, RRDM e AC; a linha inteira é
clicável e sempre abre a ficha; no modo consulta o botão NOVA RNC some. A ficha ainda é a antiga.
"""

from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QColor
from PySide6.QtQuickWidgets import QQuickWidget

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.janela_rnc import JanelaRnc
from gestao_rnc.interface.paginas import _texto_da_pesquisa
from gestao_rnc.regras.acao_corretiva import numero_por_extenso as numero_ac
from gestao_rnc.regras.codigos import defeito_por_extenso
from gestao_rnc.regras.devolucao import numero_por_extenso as numero_rrdm
from gestao_rnc.regras.padronizacao import chave
from gestao_rnc.regras.rnc import Rnc, kg_para_tela, pendencias

PASTA_QML = Path(__file__).parent / "qml"


class ListaRncs(QObject):
    """O que a página QML mostra (`lista` no QML)."""

    mudou = Signal()
    modoMudou = Signal()  # noqa: N815

    def __init__(self, pagina: "PaginaRncsQml") -> None:
        super().__init__()
        self.pagina = pagina
        self._procurado = ""
        self._linhas: list[dict] = []
        self._pode_editar = True

    @Property("QVariantList", notify=mudou)
    def linhas(self) -> list[dict]:
        return self._linhas

    @Property(str, notify=mudou)
    def contagem(self) -> str:
        total, vistas = len(self.pagina.rncs), len(self._linhas)
        if vistas != total:
            return f"{vistas} de {total}"
        return f"{total} RNC" + ("s" if total != 1 else "")

    @Property(bool, notify=mudou)
    def vazia(self) -> bool:
        return not self.pagina.rncs

    @Property(bool, notify=modoMudou)
    def podeEditar(self) -> bool:  # noqa: N802
        return self._pode_editar

    @Slot(str)
    def pesquisar(self, texto: str) -> None:
        self._procurado = texto
        self.preencher()

    @Slot(int)
    def abrir(self, id_rnc: int) -> None:
        self.pagina.abrir(self.pagina.repo.obter_rnc(id_rnc) if id_rnc else None)

    def definir_modo(self, pode_editar: bool) -> None:
        self._pode_editar = pode_editar
        self.modoMudou.emit()

    def preencher(self) -> None:
        p = self.pagina
        procurado = chave(self._procurado)
        self._linhas = []
        for r in p.rncs:
            rrdm, acoes = p.rrdm.get(r.id), p.acoes.get(r.id, "")
            if procurado and procurado not in chave(_texto_da_pesquisa(r, rrdm, acoes)):
                continue
            self._linhas.append({
                "id": r.id, "numero": r.numero, "chegada": f"{r.chegada:%d/%m/%Y %H:%M}",
                "cliente": r.cliente, "lote": r.lote,
                "kg": kg_para_tela(r.quantidade_kg), "defeito": defeito_por_extenso(r.defeito),
                "origem": r.origem or "", "detectado": r.detectado_por or "",
                "disposicao": r.disposicao or "",
                "devolucao": numero_rrdm(rrdm) if rrdm else ("Sim" if r.teve_devolucao else ""),
                "acao": acoes, "falta": bool(pendencias(r)),
            })
        self.mudou.emit()


class PaginaRncsQml(QQuickWidget):
    """Mesma "cara" para a janela que a página antiga: mudou, rncs, atualizar, definir_modo."""

    mudou = Signal()

    def __init__(self, repo: Repositorio, ponte) -> None:
        super().__init__()
        self.repo = repo
        self.pode_editar = True
        self.rncs: list[Rnc] = []
        self.rrdm: dict[int, str] = {}
        self.acoes: dict[int, str] = {}
        self.ultima_ficha: JanelaRnc | None = None
        self.ao_abrir = None   # a janela QML abre a ficha como página (mesma janela)
        self.lista = ListaRncs(self)
        self.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.rootContext().setContextProperty("ponte", ponte)
        self.rootContext().setContextProperty("lista", self.lista)
        self.pintar_fundo(ponte.cores["fundo"])
        self.atualizar()
        self.setSource(QUrl.fromLocalFile(str(PASTA_QML / "PaginaRncs.qml")))
        if self.status() == QQuickWidget.Error:
            raise RuntimeError(f"Erro no PaginaRncs.qml: {self.errors()}")
        self.setMinimumHeight(700)

    def pintar_fundo(self, cor: str) -> None:
        self.setClearColor(QColor(cor))

    def atualizar(self) -> None:
        self.rncs = self.repo.listar_rncs()
        self.rrdm = self.repo.numeros_rrdm()
        self.acoes = {rnc_id: ", ".join(numero_ac(n) for _i, n in lista)
                      for rnc_id, lista in self.repo.acoes_da_rnc().items()}
        self.lista.preencher()

    def definir_modo(self, pode_editar: bool) -> None:
        self.pode_editar = pode_editar
        self.lista.definir_modo(pode_editar)

    def abrir(self, rnc: Rnc | None) -> None:
        if self.ao_abrir is not None:
            self.ao_abrir(rnc)
            return
        ficha = JanelaRnc(self.repo, rnc, self.pode_editar, parent=self)
        self.ultima_ficha = ficha
        if ficha.exec():
            self.atualizar()
            self.mudou.emit()
