"""Ficha da lição aprendida em QML (fase 0.7): página dentro da janela.

Mesmas regras da ficha antiga (`interface/janela_licao.py`): só o título é obrigatório; sem o
que aprendemos ou sem defeito vira aviso amarelo. Abre pela lista de lições ou pelo D8 da ação
corretiva (já preenchida). No QML desta página, o nome `ficha` aponta para este objeto.
"""

import datetime
import getpass

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtWidgets import QMessageBox, QWidget

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface_qml import conflito
from gestao_rnc.regras.acao_corretiva import numero_por_extenso as numero_ac
from gestao_rnc.regras.codigos import DEFEITOS, defeito_por_extenso
from gestao_rnc.regras.datas import data_do_texto
from gestao_rnc.regras.licao import AJUDA, Licao, conferir, pendencias


class FichaLicao(QObject):
    carregou = Signal()
    mudou = Signal()
    terminou = Signal(bool)
    opcoesMudaram = Signal()  # noqa: N815 — só para as listas do QML (sem códigos novos aqui)

    def __init__(self, repo: Repositorio, janela: QWidget | None = None) -> None:
        super().__init__()
        self.repo = repo
        self.janela = janela
        self.licao: Licao | None = None
        self.valores: dict = {}
        self.pode_editar = True
        self.alterado = False
        self._erros: list[str] = []

    def abrir(self, licao: Licao | None, pode_editar: bool = True) -> None:
        self.licao = licao or Licao(autor=getpass.getuser(), data=datetime.date.today())
        self.pode_editar = pode_editar and not self.repo.modo_consulta
        self.alterado = False
        self._erros = []
        li = self.licao
        self.valores = {"titulo": li.titulo, "defeito": li.defeito,
                        "data": li.data.strftime("%d/%m/%Y") if li.data else "",
                        "aconteceu": li.o_que_aconteceu, "causa": li.causa,
                        "aprendizado": li.aprendizado, "mudou": li.o_que_mudou}
        self.carregou.emit()
        self.mudou.emit()

    # --- O que o QML lê ----------------------------------------------------------------------

    @Property(bool, notify=mudou)
    def podeEditar(self) -> bool:  # noqa: N802
        return self.pode_editar

    @Property(bool, notify=mudou)
    def nova(self) -> bool:
        return bool(self.licao and self.licao.id is None)

    @Property("QVariantMap", notify=carregou)
    def campos(self) -> dict:
        return self.valores

    @Property("QVariantMap", constant=True)
    def opcoes(self) -> dict:
        return {"defeito": [{"valor": c, "texto": defeito_por_extenso(c)} for c, _n in DEFEITOS]}

    @Property("QVariantMap", constant=True)
    def dicas(self) -> dict:
        return {"ajuda": AJUDA}

    @Property(str, notify=mudou)
    def lancado(self) -> str:
        return self.licao.autor if self.licao else ""

    @Property(str, notify=mudou)
    def origem(self) -> str:
        """A ação corretiva de onde a lição veio."""
        acao = (self.repo.obter_acao(self.licao.acao_id)
                if self.licao and self.licao.acao_id else None)
        return (f"{numero_ac(acao.numero)} — {acao.titulo}" if acao
                else "— (lançada sem ação corretiva)")

    @Property(str, notify=mudou)
    def erros(self) -> str:
        return "\n".join(f"✖ {erro}" for erro in self._erros)

    @Property(str, notify=mudou)
    def pendentes(self) -> str:
        if not (self.licao and self.pode_editar):
            return ""
        faltas = pendencias(self.ler()[0])
        return "⚠ Falta (não impede salvar): " + ", ".join(faltas) if faltas else ""

    # --- O que o QML chama -------------------------------------------------------------------

    @Slot(str, "QVariant")
    def definir(self, campo: str, valor) -> None:
        if not self.pode_editar or self.valores.get(campo) == valor:
            return
        self.valores[campo] = (valor or None) if campo == "defeito" else valor
        self.alterado = True
        self.mudou.emit()

    @Slot(result=bool)
    def salvar(self) -> bool:
        if not self.pode_editar:
            return False
        licao, erros = self.ler()
        erros += conferir(licao)
        if erros:
            self._erros = erros
            self.mudou.emit()
            return False
        try:
            resultado = conflito.gravar(
                self.janela, f"lição \"{licao.titulo}\"",
                lambda forcar: self.repo.salvar_licao(licao, forcar=forcar))
            if resultado == conflito.VER:
                self.abrir(self.repo.obter_licao(licao.id), self.pode_editar)
                return False
            if resultado == conflito.VOLTAR:
                return False
            self.licao = resultado
        except ErroDeValidacao as erro:
            self._erros = erro.mensagens
            self.mudou.emit()
            return False
        self.alterado = False
        self.terminou.emit(True)
        return True

    @Slot()
    def voltar(self) -> None:
        if self.alterado and self.pode_editar:
            resposta = QMessageBox.question(
                self.janela, "Sair sem salvar",
                "Há mudanças nesta lição que não foram salvas.\n\nSair mesmo assim?")
            if resposta != QMessageBox.Yes:
                return
        self.alterado = False
        self.terminou.emit(False)

    @Slot()
    def excluir(self) -> None:
        if self.licao is None or self.licao.id is None or not self.pode_editar:
            return
        if QMessageBox.question(self.janela, "Mandar para a Lixeira",
                                "Mandar esta lição para a Lixeira?\n\nDá para restaurar "
                                "depois.") != QMessageBox.Yes:
            return
        try:
            self.repo.excluir_licao(self.licao.id, getpass.getuser())
        except ErroDeValidacao as erro:
            self._erros = erro.mensagens
            self.mudou.emit()
            return
        self.alterado = False
        self.terminou.emit(True)

    def ler(self) -> tuple[Licao, list[str]]:
        v, erros, data = self.valores, [], None
        if v["data"].strip():
            try:
                data = data_do_texto(v["data"])
            except ValueError:
                erros.append("Data inválida, use dd/mm/aaaa.")
        base = self.licao
        licao = Licao(titulo=v["titulo"], defeito=v["defeito"], acao_id=base.acao_id, data=data,
                      o_que_aconteceu=v["aconteceu"], causa=v["causa"],
                      aprendizado=v["aprendizado"], o_que_mudou=v["mudou"], autor=base.autor,
                      criado_em=base.criado_em, id=base.id, versao=base.versao)
        return licao, erros
