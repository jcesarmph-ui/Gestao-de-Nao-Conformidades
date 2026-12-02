"""Lixeira em QML (fase 0.7): RNCs, ações e lições excluídas.

Mesmo comportamento da página antiga (`interface/paginas.py`), mas cada linha tem os próprios
botões "Restaurar" e "Excluir permanentemente" (não precisa clicar na linha antes). Apagar de
vez pergunta antes; no modo consulta os botões somem.
"""

from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QColor
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QMessageBox

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.regras.acao_corretiva import numero_por_extenso as numero_ac
from gestao_rnc.regras.codigos import defeito_por_extenso

PASTA_QML = Path(__file__).parent / "qml"


class Lixeira(QObject):
    """O que a tela mostra (`lixeira` no QML)."""

    mudou = Signal()

    def __init__(self, pagina: "PaginaLixeiraQml") -> None:
        super().__init__()
        self.pagina = pagina
        self._linhas: list[dict] = []
        self._erro = ""
        self._pode_editar = True

    @Property("QVariantList", notify=mudou)
    def linhas(self) -> list[dict]:
        return self._linhas

    @Property(str, notify=mudou)
    def erro(self) -> str:
        return self._erro

    @Property(bool, notify=mudou)
    def podeEditar(self) -> bool:  # noqa: N802
        return self._pode_editar

    @Slot(int)
    def restaurar(self, indice: int) -> None:
        self.pagina.restaurar(self._linhas[indice])

    @Slot(int)
    def apagar(self, indice: int) -> None:
        self.pagina.apagar(self._linhas[indice])

    def mostrar(self, linhas: list[dict] | None = None, erro: str = "") -> None:
        if linhas is not None:
            self._linhas = linhas
        self._erro = erro
        self.mudou.emit()


class PaginaLixeiraQml(QQuickWidget):
    """A janela usa: mudou, atualizar e definir_modo (igual à página antiga)."""

    mudou = Signal()

    def __init__(self, repo: Repositorio, ponte) -> None:
        super().__init__()
        self.repo = repo
        self.lixeira = Lixeira(self)
        self.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.rootContext().setContextProperty("ponte", ponte)
        self.rootContext().setContextProperty("lixeira", self.lixeira)
        self.setClearColor(QColor(ponte.cores["fundo"]))
        self.atualizar()
        self.setSource(QUrl.fromLocalFile(str(PASTA_QML / "PaginaLixeira.qml")))
        if self.status() == QQuickWidget.Error:
            raise RuntimeError(f"Erro no PaginaLixeira.qml: {self.errors()}")
        self.setMinimumHeight(700)

    def atualizar(self) -> None:
        linhas = [{"tipo": "rnc", "id": r.id, "nomeTipo": "RNC", "numero": r.numero,
                   "titulo": r.cliente, "defeito": defeito_por_extenso(r.defeito),
                   "quando": r.excluida_em, "quem": r.excluida_por or "",
                   "nome": f"RNC {r.numero}"}
                  for r in self.repo.listar_rncs(lixeira=True)]
        linhas += [{"tipo": "devolucao", "id": d.id, "nomeTipo": "Devolução (RRDM)",
                    "numero": d.numero, "titulo": d.cliente,
                    "defeito": defeito_por_extenso(d.motivo), "quando": d.excluida_em,
                    "quem": d.excluida_por or "", "nome": f"RRDM {d.numero}"}
                   for d in self.repo.listar_devolucoes(lixeira=True)]
        linhas += [{"tipo": "acao", "id": a.id, "nomeTipo": "Ação corretiva",
                    "numero": numero_ac(a.numero), "titulo": a.titulo, "defeito": "",
                    "quando": a.excluida_em, "quem": a.excluida_por or "",
                    "nome": f"ação {numero_ac(a.numero)}"}
                   for a in self.repo.listar_acoes(lixeira=True)]
        linhas += [{"tipo": "licao", "id": li.id, "nomeTipo": "Lição aprendida", "numero": "",
                    "titulo": li.titulo, "defeito": defeito_por_extenso(li.defeito),
                    "quando": li.excluida_em, "quem": li.excluida_por or "",
                    "nome": f"lição \"{li.titulo}\""}
                   for li in self.repo.listar_licoes(lixeira=True)]
        linhas.sort(key=lambda linha: linha["quando"], reverse=True)  # mais recentes primeiro
        for linha in linhas:
            linha["quando"] = f"{linha['quando']:%d/%m/%Y %H:%M}"
        self.lixeira.mostrar(linhas, self.lixeira.erro)

    def definir_modo(self, pode_editar: bool) -> None:
        self.lixeira._pode_editar = pode_editar
        self.lixeira.mostrar()

    def _fazer(self, acoes: dict, linha: dict) -> None:
        try:
            acoes[linha["tipo"]](linha["id"])
        except ErroDeValidacao as erro:
            self.lixeira.mostrar(erro=" ".join(erro.mensagens))
            return
        self.lixeira.mostrar(erro="")
        self.atualizar()
        self.mudou.emit()

    def restaurar(self, linha: dict) -> None:
        self._fazer({"rnc": self.repo.restaurar_rnc, "devolucao": self.repo.restaurar_devolucao,
                     "acao": self.repo.restaurar_acao,
                     "licao": self.repo.restaurar_licao}, linha)

    def apagar(self, linha: dict, confirmar: bool = True) -> None:
        if confirmar and QMessageBox.question(
                self, "Excluir permanentemente",
                f"Apagar de vez a {linha['nome']}? Isto não tem volta.") != QMessageBox.Yes:
            return
        self._fazer({"rnc": self.repo.excluir_rnc_permanente,
                     "devolucao": self.repo.excluir_devolucao_permanente,
                     "acao": self.repo.excluir_acao_permanente,
                     "licao": self.repo.excluir_licao_permanente}, linha)
