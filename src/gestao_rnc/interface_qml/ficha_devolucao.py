"""Ficha da devolução (RQ66) em QML (fase 0.7): página dentro da janela, aberta pela RNC.

Mesmas regras da ficha antiga (`interface/janela_devolucao.py`): tudo opcional; só número
impossível é erro (vermelho); soma do líquido diferente da quantidade é aviso amarelo; o
líquido de cada linha da pesagem é calculado (bruto − tara).

Usa as mesmas peças de formulário da ficha da RNC (`Campo`, `Marcar`, `CampoData`): no QML
desta página, o nome `ficha` aponta para este objeto.
"""

import datetime
import getpass

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtWidgets import QMessageBox, QWidget

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface_qml import conflito
from gestao_rnc.regras.codigos import defeito_por_extenso
from gestao_rnc.regras.devolucao import (
    FATURAMENTO,
    LINHAS_PESAGEM,
    Devolucao,
    Pesagem,
    avisos,
    conferir,
    numero_por_extenso,
    soma_liquido,
)
from gestao_rnc.regras.rnc import Rnc, kg_do_texto, kg_para_tela


def _data_para_tela(dia: datetime.date | None) -> str:
    return dia.strftime("%d/%m/%Y") if dia else ""


def _data_do_texto(texto: str) -> datetime.date | None:
    """dd/mm/aaaa → data; vazio → None; inválido → ValueError."""
    texto = texto.strip()
    return datetime.datetime.strptime(texto, "%d/%m/%Y").date() if texto else None


class FichaDevolucao(QObject):
    carregou = Signal()
    mudou = Signal()
    terminou = Signal(bool)

    def __init__(self, repo: Repositorio, janela: QWidget | None = None) -> None:
        super().__init__()
        self.repo = repo
        self.janela = janela
        self.rnc: Rnc | None = None
        self.devolucao: Devolucao | None = None
        self.valores: dict = {}
        self.pode_editar = True
        self.alterado = False
        self._erros: list[str] = []

    def abrir(self, rnc: Rnc, pode_editar: bool = True,
              agora: datetime.datetime | None = None) -> None:
        agora = agora or datetime.datetime.now()
        self.rnc = rnc
        self.pode_editar = pode_editar and not self.repo.modo_consulta
        d = self.repo.obter_devolucao(rnc.id) or Devolucao(
            rnc_id=rnc.id, numero=self.repo.proximo_rrdm(agora.year),
            lancado_por=getpass.getuser(), quantidade_kg=rnc.quantidade_kg, nf_cliente=rnc.nf)
        self.devolucao = d
        self.alterado = False
        self._erros = []
        self.valores = {
            "nf": d.nf_cliente, "quantidade": kg_para_tela(d.quantidade_kg),
            "recebida": _data_para_tela(d.recebida_em), "autorizado": d.autorizado_por,
            "motorista": d.motorista, "analise": d.analise,
            "analise_resp": d.analise_responsavel, "analise_data": _data_para_tela(d.analise_data),
            "diretoria": d.disposicao_diretoria, "diretoria_resp": d.disposicao_responsavel,
            "diretoria_data": _data_para_tela(d.disposicao_data),
            "fat_resp": d.faturamento_responsavel,
            "fat_data": _data_para_tela(d.faturamento_data),
            "financeiro": d.comentarios_financeiro,
            **{chave: getattr(d, chave) for chave, _t in FATURAMENTO},
        }
        for linha in range(LINHAS_PESAGEM):
            p = d.pesagens[linha] if linha < len(d.pesagens) else Pesagem()
            self.valores.update({f"p{linha}_nf": p.nf_mg, f"p{linha}_vol": p.vol_of,
                                 f"p{linha}_bruto": kg_para_tela(p.bruto_kg),
                                 f"p{linha}_tara": kg_para_tela(p.tara_kg)})
        self.carregou.emit()
        self.mudou.emit()

    # --- O que o QML lê ----------------------------------------------------------------------

    @Property(bool, notify=mudou)
    def podeEditar(self) -> bool:  # noqa: N802
        return self.pode_editar

    @Property(bool, notify=mudou)
    def nova(self) -> bool:
        return bool(self.devolucao and self.devolucao.id is None)

    @Property("QVariantMap", notify=carregou)
    def campos(self) -> dict:
        return self.valores

    @Property("QVariantMap", constant=True)
    def opcoes(self) -> dict:
        return {}

    @Property("QVariantMap", constant=True)
    def dicas(self) -> dict:
        return {"numero": "Número dado pelo programa (Registro de Recebimento de Devolução de "
                          "Materiais)."}

    @Property("QVariantList", constant=True)
    def faturamento(self) -> list[dict]:
        return [{"chave": chave, "texto": texto} for chave, texto in FATURAMENTO]

    @Property(str, notify=mudou)
    def numero(self) -> str:
        return numero_por_extenso(self.devolucao.numero) if self.devolucao else ""

    @Property(str, notify=mudou)
    def rncNumero(self) -> str:  # noqa: N802
        return self.rnc.numero if self.rnc else ""

    @Property(str, notify=mudou)
    def cliente(self) -> str:
        return (self.rnc.cliente if self.rnc else "") or "—"

    @Property(str, notify=mudou)
    def motivo(self) -> str:
        return (defeito_por_extenso(self.rnc.defeito) if self.rnc else "") or "—"

    @Property(str, notify=mudou)
    def lancado(self) -> str:
        return self.devolucao.lancado_por if self.devolucao else ""

    @Property("QVariantList", notify=mudou)
    def liquidos(self) -> list[str]:
        pesagens, _ = self.pesagens()
        return [kg_para_tela(p.liquido_kg) for p in pesagens]

    @Property(str, notify=mudou)
    def soma(self) -> str:
        soma = soma_liquido(self.pesagens()[0])
        return f"{kg_para_tela(soma)} kg" if soma is not None else "—"

    @Property(str, notify=mudou)
    def erros(self) -> str:
        return "\n".join(f"✖ {erro}" for erro in self._erros)

    @Property(str, notify=mudou)
    def avisos(self) -> str:
        if self.devolucao is None:   # página montada antes de abrir alguma devolução
            return ""
        return "\n".join(f"⚠ {aviso}" for aviso in avisos(self.ler()[0]))

    # --- O que o QML chama -------------------------------------------------------------------

    @Slot(str, "QVariant")
    def definir(self, campo: str, valor) -> None:
        if not self.pode_editar or self.valores.get(campo) == valor:
            return
        self.valores[campo] = valor
        self.alterado = True
        self.mudou.emit()

    @Slot(result=bool)
    def salvar(self) -> bool:
        if not self.pode_editar:
            return False
        devolucao, erros = self.ler()
        erros += [e for e in conferir(devolucao) if e not in erros]
        if erros:
            self._erros = erros
            self.mudou.emit()
            return False
        try:
            resultado = conflito.gravar(
                self.janela, f"devolução {devolucao.numero}",
                lambda forcar: self.repo.salvar_devolucao(devolucao, forcar=forcar))
            if resultado == conflito.VER:
                self.abrir(self.rnc, self.pode_editar)
                return False
            if resultado == conflito.VOLTAR:
                return False
            self.devolucao = resultado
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
                "Há mudanças nesta devolução que não foram salvas.\n\nSair mesmo assim?")
            if resposta != QMessageBox.Yes:
                return
        self.alterado = False
        self.terminou.emit(False)

    # --- Ler ---------------------------------------------------------------------------------

    def pesagens(self) -> tuple[list[Pesagem], list[str]]:
        v, linhas, erros = self.valores, [], []
        for linha in range(LINHAS_PESAGEM):
            pesos = []
            for chave, nome in (("bruto", "peso bruto"), ("tara", "tara")):
                try:
                    pesos.append(kg_do_texto(v.get(f"p{linha}_{chave}", "")))
                except ValueError:
                    pesos.append(None)
                    erros.append(f"Linha {linha + 1} da pesagem: {nome} só com números.")
            linhas.append(Pesagem(v.get(f"p{linha}_nf", ""), v.get(f"p{linha}_vol", ""),
                                  *pesos))
        return linhas, erros

    def ler(self) -> tuple[Devolucao, list[str]]:
        v, erros = self.valores, []

        def kg(chave, nome):
            try:
                return kg_do_texto(v[chave])
            except ValueError:
                erros.append(f"{nome}: digite só números (ex.: 1.500 ou 1.500,5).")
                return None

        def dia(chave, nome):
            try:
                return _data_do_texto(v[chave])
            except ValueError:
                erros.append(f"{nome}: data inválida, use dd/mm/aaaa.")
                return None

        pesagens, erros_pesagem = self.pesagens()
        erros += erros_pesagem
        base = self.devolucao
        devolucao = Devolucao(
            rnc_id=self.rnc.id, numero=base.numero, nf_cliente=v["nf"],
            quantidade_kg=kg("quantidade", "Quantidade"),
            recebida_em=dia("recebida", "Recebida em"),
            autorizado_por=v["autorizado"], motorista=v["motorista"],
            pesagens=[p for p in pesagens if not p.vazia()],
            analise=v["analise"], analise_responsavel=v["analise_resp"],
            analise_data=dia("analise_data", "Data da análise"),
            disposicao_diretoria=v["diretoria"], disposicao_responsavel=v["diretoria_resp"],
            disposicao_data=dia("diretoria_data", "Data da disposição"),
            faturamento_responsavel=v["fat_resp"],
            faturamento_data=dia("fat_data", "Data do faturamento"),
            comentarios_financeiro=v["financeiro"],
            lancado_por=base.lancado_por, criado_em=base.criado_em, id=base.id, versao=base.versao,
            **{chave: bool(v[chave]) for chave, _t in FATURAMENTO})
        return devolucao, erros
