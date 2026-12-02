"""Criar códigos novos pela tela (pedido de 2026-12-02): defeito/motivo e disposição.

Os códigos de fábrica ficam em `regras/codigos.py`; os que a pessoa cria vão para o banco
(`codigo_extra`) e passam a valer para todos. Ao criar um defeito, o programa sugere a família
pelo nome ("risco na superfície" → Superfície) e mostra o código que será criado (SUP-06).

No QML, o objeto `codigos` serve às fichas da RNC e da RRDM (`qml/NovoCodigo.qml`).
"""

from PySide6.QtCore import Property, QObject, Signal, Slot

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.regras.codigos import FAMILIAS, proximo_codigo, sugerir_familia


class Codigos(QObject):
    mudou = Signal()        # lista de defeitos ou de disposições ganhou um item
    erroMudou = Signal()    # noqa: N815

    def __init__(self, repo: Repositorio) -> None:
        super().__init__()
        self.repo = repo
        self._erro = ""

    @Property("QVariantList", constant=True)
    def familias(self) -> list[dict]:
        return [{"sigla": sigla, "texto": f"{nome} ({sigla})"} for sigla, nome in FAMILIAS.items()]

    @Property(str, notify=erroMudou)
    def erro(self) -> str:
        return self._erro

    def _definir_erro(self, texto: str) -> None:
        self._erro = texto
        self.erroMudou.emit()

    @Slot(str, result=str)
    def sugerirFamilia(self, nome: str) -> str:  # noqa: N802
        """Sigla sugerida para o nome digitado ("" se nenhuma combina)."""
        return sugerir_familia(nome) or ""

    @Slot(str, result=str)
    def proximoCodigo(self, sigla: str) -> str:  # noqa: N802
        return proximo_codigo(sigla) if sigla in FAMILIAS else ""

    @Slot(str, str, result=str)
    def criarDefeito(self, sigla: str, nome: str) -> str:  # noqa: N802
        """Cria o código e devolve (ex.: "SUP-06"); em caso de erro devolve "" e preenche `erro`."""
        try:
            codigo = self.repo.criar_defeito(sigla, nome)
        except ErroDeValidacao as erro:
            self._definir_erro(" ".join(erro.mensagens))
            return ""
        self._definir_erro("")
        self.mudou.emit()
        return codigo

    @Slot(str, result=str)
    def criarDisposicao(self, nome: str) -> str:  # noqa: N802
        try:
            criado = self.repo.criar_disposicao(nome)
        except ErroDeValidacao as erro:
            self._definir_erro(" ".join(erro.mensagens))
            return ""
        self._definir_erro("")
        self.mudou.emit()
        return criado

    @Slot()
    def limparErro(self) -> None:  # noqa: N802
        self._definir_erro("")
