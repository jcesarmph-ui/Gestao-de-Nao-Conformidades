"""Ficha da ação corretiva (8D, base RQ22) em QML (fase 0.7): página dentro da janela.

Mesmas regras da ficha antiga (`interface/janela_acao.py`): só a ligação com uma RNC é
obrigatória; o que falta aparece em amarelo sem impedir salvar nem encerrar; situação, prazo da
contenção, data da eficácia e custo total calculados. Uma aba por disciplina (D1 a D8), com o
Ishikawa desenhado e os 5 Porquês no D5. A lição aprendida (D8) ainda abre a ficha antiga.

No QML desta página, o nome `ficha` aponta para este objeto (mesmas peças de formulário).
"""

import datetime
import getpass

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtWidgets import QMessageBox, QWidget

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface_qml import conflito
from gestao_rnc.regras import padronizacao
from gestao_rnc.regras.acao_corretiva import (
    AJUDA,
    ETAPAS_FALHA,
    PADRONIZAR,
    QUANTOS_PORQUES,
    RESULTADOS_EFICACIA,
    SEIS_M,
    TIPOS_ACAO,
    AcaoCorretiva,
    Tarefa,
    conferir,
    custo_total,
    numero_por_extenso,
    pendencias,
    prazo_contencao,
    reais_do_texto,
    reais_para_tela,
    situacao,
    verificar_eficacia_em,
)
from gestao_rnc.regras.codigos import DEFEITOS, defeito_por_extenso
from gestao_rnc.regras.datas import data_do_texto
from gestao_rnc.regras.licao import da_acao
from gestao_rnc.regras.rnc import Rnc

LINHAS_TAREFAS = 8
ABAS = ["D1 Problema", "D2 Equipe", "D3 Contenção", "D4 Onde falhou", "D5 Causa raiz",
        "D6 Ações", "D7 Padronizar", "D8 Eficácia"]


def _data_para_tela(dia) -> str:
    return dia.strftime("%d/%m/%Y") if dia else ""


def _opcoes(valores: list[str]) -> list[dict]:
    return [{"valor": v, "texto": v} for v in valores]


def descrever_rnc(rnc: Rnc) -> str:
    return (f"RNC {rnc.numero} — {rnc.chegada:%d/%m/%Y} — {rnc.cliente} — "
            f"{defeito_por_extenso(rnc.defeito) or 'sem defeito'}"
            + (f" — lote {rnc.lote}" if rnc.lote else ""))


class FichaAcao(QObject):
    carregou = Signal()
    mudou = Signal()
    terminou = Signal(bool)
    opcoesMudaram = Signal()  # noqa: N815 — só para as listas do QML (sem códigos novos aqui)

    def __init__(self, repo: Repositorio, janela: QWidget | None = None) -> None:
        super().__init__()
        self.repo = repo
        self.janela = janela
        self.acao: AcaoCorretiva | None = None
        self.valores: dict = {}
        self.marcadas: list[int] = []
        self.equipe: list[str] = []
        self.pessoas: list[str] = []
        self.pode_editar = True
        self.alterado = False
        self.gravou = False
        self._erros: list[str] = []
        self.ultima_licao = None
        self.ao_abrir_licao = None   # a janela QML abre a lição como página

    # --- Abrir -----------------------------------------------------------------------------

    def abrir(self, acao: AcaoCorretiva | None, rnc: Rnc | None = None,
              pode_editar: bool = True, agora: datetime.datetime | None = None) -> None:
        agora = agora or datetime.datetime.now()
        if acao is None:
            acao = AcaoCorretiva(
                rnc_ids=[rnc.id] if rnc and rnc.id else [],
                numero=self.repo.proximo_ac(agora.year),
                aberta_em=agora.replace(second=0, microsecond=0),
                lancado_por=getpass.getuser(),
                titulo=(f"{dict(DEFEITOS).get(rnc.defeito, rnc.defeito)} — {rnc.cliente}"
                        if rnc and rnc.defeito else ""),
                problema=rnc.descricao if rnc else "")
        self.acao = acao
        self.pode_editar = pode_editar and not self.repo.modo_consulta
        self.alterado = self.gravou = False
        self._erros = []
        self.marcadas = list(acao.rnc_ids)
        self.equipe = list(acao.equipe)
        self.pessoas = self.repo.nomes_pessoas()
        a = acao
        v = {
            "titulo": a.titulo,
            "aberta": f"{a.aberta_em:%d/%m/%Y %H:%M}" if a.aberta_em else "",
            "problema": a.problema, "abrangencia": a.abrangencia, "contencao": a.contencao,
            "contencao_feita": _data_para_tela(a.contencao_feita_em),
            "etapa_ocorrencia": a.etapa_ocorrencia, "etapa_deteccao": a.etapa_deteccao,
            "modo_falha": a.modo_falha, "causa_oc": a.causa_ocorrencia,
            "causa_de": a.causa_deteccao, "padronizar_texto": a.padronizar_texto,
            "eficacia_texto": a.eficacia_texto, "resultado": a.eficacia_resultado,
            "encerrada": _data_para_tela(a.encerrada_em), "pessoa": "",
        }
        for indice, (nome, _dica) in enumerate(SEIS_M):
            v[f"ish{indice}"] = "\n".join(a.ishikawa.get(nome, []))
        for n in range(QUANTOS_PORQUES):
            v[f"po{n}"] = a.porques_ocorrencia[n] if n < len(a.porques_ocorrencia) else ""
            v[f"pd{n}"] = a.porques_deteccao[n] if n < len(a.porques_deteccao) else ""
        for n in range(LINHAS_TAREFAS):
            t = a.tarefas[n] if n < len(a.tarefas) else Tarefa()
            v.update({f"t{n}_desc": t.descricao, f"t{n}_tipo": t.tipo,
                      f"t{n}_resp": t.responsavel, f"t{n}_prazo": _data_para_tela(t.prazo),
                      f"t{n}_custo": reais_para_tela(t.custo),
                      f"t{n}_concl": _data_para_tela(t.concluida_em)})
        for chave, _texto in PADRONIZAR:
            v[f"pad_{chave}"] = chave in a.padronizar
        self.valores = v
        self.carregou.emit()
        self.mudou.emit()

    # --- O que o QML lê ----------------------------------------------------------------------

    @Property(bool, notify=mudou)
    def podeEditar(self) -> bool:  # noqa: N802
        return self.pode_editar

    @Property(bool, notify=mudou)
    def nova(self) -> bool:
        return bool(self.acao and self.acao.id is None)

    @Property("QVariantMap", notify=carregou)
    def campos(self) -> dict:
        return self.valores

    @Property("QVariantMap", constant=True)
    def opcoes(self) -> dict:
        return {"etapa_ocorrencia": _opcoes(ETAPAS_FALHA),
                "etapa_deteccao": _opcoes(ETAPAS_FALHA),
                "resultado": _opcoes(RESULTADOS_EFICACIA), "tipo": _opcoes(TIPOS_ACAO)}

    @Property("QVariantMap", constant=True)
    def dicas(self) -> dict:
        return {**AJUDA, "numero": "Número dado pelo programa."}

    @Property("QVariantList", constant=True)
    def abas(self) -> list[str]:
        return ABAS

    @Property("QVariantList", constant=True)
    def seisM(self) -> list[dict]:  # noqa: N802
        return [{"nome": nome, "dica": dica} for nome, dica in SEIS_M]

    @Property("QVariantList", constant=True)
    def padronizar(self) -> list[dict]:
        return [{"chave": f"pad_{c}", "texto": t} for c, t in PADRONIZAR]

    @Property(str, notify=mudou)
    def numero(self) -> str:
        return numero_por_extenso(self.acao.numero) if self.acao else ""

    @Property(str, notify=mudou)
    def lancado(self) -> str:
        return self.acao.lancado_por if self.acao else ""

    @Property(str, notify=mudou)
    def situacao(self) -> str:
        return situacao(self.ler()[0]) if self.acao else ""

    @Property(str, notify=mudou)
    def cabeca(self) -> str:
        """Texto da "cabeça" do Ishikawa: o problema."""
        if not self.acao:
            return ""
        return self.valores["titulo"].strip() or self.valores["problema"].strip() or "Problema"

    @Property(str, notify=mudou)
    def prazoContencao(self) -> str:  # noqa: N802
        prazo = prazo_contencao(self.ler()[0]) if self.acao else None
        return f"até {prazo:%d/%m/%Y %H:%M} (24 h depois da abertura)" if prazo else "—"

    @Property(str, notify=mudou)
    def verificarEm(self) -> str:  # noqa: N802
        dia = verificar_eficacia_em(self.ler()[0]) if self.acao else None
        return f"{dia:%d/%m/%Y} (90 dias depois da última ação concluída)" if dia else "—"

    @Property(str, notify=mudou)
    def custoTotal(self) -> str:  # noqa: N802
        total = custo_total(self.ler()[0]) if self.acao else None
        return reais_para_tela(total, com_rs=True) if total is not None else "—"

    @Property("QVariantList", notify=mudou)
    def rncs(self) -> list[dict]:
        """Todas as RNCs fora da Lixeira; as desta ação marcadas e no topo."""
        lista = self.repo.listar_rncs()
        lista.sort(key=lambda r: r.id not in self.marcadas)
        return [{"id": r.id, "texto": descrever_rnc(r), "marcada": r.id in self.marcadas}
                for r in lista]

    @Property("QVariantList", notify=mudou)
    def pessoasEquipe(self) -> list[str]:  # noqa: N802
        return self.equipe

    @Property(str, notify=mudou)
    def erros(self) -> str:
        return "\n".join(f"✖ {erro}" for erro in self._erros)

    @Property(str, notify=mudou)
    def pendentes(self) -> str:
        if not (self.acao and self.pode_editar):
            return ""
        faltas = pendencias(self.ler()[0])
        return "⚠ Falta (não impede salvar): " + "  ·  ".join(faltas) if faltas else ""

    @Property(str, notify=mudou)
    def botaoLicao(self) -> str:  # noqa: N802
        licoes = self._licoes()
        if not (self.pode_editar or licoes):
            return ""
        return "Abrir lição aprendida" if licoes else "Registrar lição aprendida"

    # --- O que o QML chama -------------------------------------------------------------------

    @Slot(str, "QVariant")
    def definir(self, campo: str, valor) -> None:
        if not self.pode_editar or self.valores.get(campo) == valor:
            return
        if campo in ("etapa_ocorrencia", "etapa_deteccao", "resultado") or \
                campo.endswith("_tipo"):
            valor = valor or None
        self.valores[campo] = valor
        if campo != "pessoa":
            self.alterado = True
        self.mudou.emit()

    @Slot(int, bool)
    def marcarRnc(self, id_rnc: int, marcada: bool) -> None:  # noqa: N802
        if not self.pode_editar:
            return
        if marcada and id_rnc not in self.marcadas:
            self.marcadas.append(id_rnc)
        elif not marcada and id_rnc in self.marcadas:
            self.marcadas.remove(id_rnc)
        self.alterado = True
        self.mudou.emit()

    @Slot(str, result="QVariantList")
    def sugestoes(self, texto: str) -> list[str]:
        return padronizacao.filtrar(texto, self.pessoas)[:12] if texto.strip() else []

    @Slot()
    def adicionarPessoa(self) -> None:  # noqa: N802
        nome = " ".join(self.valores.get("pessoa", "").split())
        if not nome or not self.pode_editar:
            return
        if nome.casefold() not in [p.casefold() for p in self.equipe]:
            self.equipe.append(nome)
            self.alterado = True
        self.valores["pessoa"] = ""
        self.carregou.emit()   # limpa o campo
        self.mudou.emit()

    @Slot(str)
    def tirarPessoa(self, nome: str) -> None:  # noqa: N802
        if self.pode_editar and nome in self.equipe:
            self.equipe.remove(nome)
            self.alterado = True
            self.mudou.emit()

    @Slot(result=bool)
    def salvar(self) -> bool:
        if not self._gravar():
            return False
        self.terminou.emit(True)
        return True

    @Slot()
    def voltar(self) -> None:
        if self.alterado and self.pode_editar:
            resposta = QMessageBox.question(
                self.janela, "Sair sem salvar",
                "Há mudanças nesta ação corretiva que não foram salvas.\n\nSair mesmo assim?")
            if resposta != QMessageBox.Yes:
                return
        self.alterado = False
        self.terminou.emit(self.gravou)

    @Slot()
    def excluir(self) -> None:
        if self.acao is None or self.acao.id is None or not self.pode_editar:
            return
        resposta = QMessageBox.question(
            self.janela, "Mandar para a Lixeira",
            f"Mandar a ação {numero_por_extenso(self.acao.numero)} para a Lixeira?\n\n"
            "Dá para restaurar depois.")
        if resposta != QMessageBox.Yes:
            return
        try:
            self.repo.excluir_acao(self.acao.id, getpass.getuser())
        except ErroDeValidacao as erro:
            self._erros = erro.mensagens
            self.mudou.emit()
            return
        self.alterado = False
        self.terminou.emit(True)

    @Slot()
    def abrirLicao(self) -> None:  # noqa: N802
        """Abre a lição desta ação ou cria uma já preenchida (a ação é gravada antes)."""
        from gestao_rnc.interface.janela_licao import JanelaLicao

        if self.pode_editar and not self._gravar():
            return
        licoes = self._licoes()
        if licoes:
            licao = licoes[0]
        else:
            rncs = [self.repo.obter_rnc(i) for i in self.acao.rnc_ids]
            defeitos = [r.defeito for r in rncs if r and r.defeito]
            licao = da_acao(self.acao, max(set(defeitos), key=defeitos.count) if defeitos
                            else None, getpass.getuser(), datetime.date.today())
        if self.ao_abrir_licao is not None:
            self.ao_abrir_licao(licao, self.pode_editar)
            return
        ficha = JanelaLicao(self.repo, licao, self.pode_editar, parent=self.janela)
        self.ultima_licao = ficha
        ficha.exec()
        self.mudou.emit()

    # --- Ler e gravar ------------------------------------------------------------------------

    def ler(self) -> tuple[AcaoCorretiva, list[str]]:
        v, erros = self.valores, []

        def dia(chave: str, nome: str):
            texto = (v.get(chave) or "").strip()
            if not texto:
                return None
            try:
                return data_do_texto(texto)
            except ValueError:
                erros.append(f"{nome}: data inválida, use dd/mm/aaaa.")
                return None

        aberta = self.acao.aberta_em
        if v["aberta"].strip():
            try:
                aberta = datetime.datetime.strptime(v["aberta"].strip(), "%d/%m/%Y %H:%M")
            except ValueError:
                erros.append("Aberta em: use dd/mm/aaaa hh:mm.")
        tarefas = []
        for n in range(LINHAS_TAREFAS):
            try:
                custo = reais_do_texto(v[f"t{n}_custo"])
            except ValueError:
                custo = None
                erros.append(f"Ação {n + 1} do D6: custo só com números (ex.: 350,00).")
            tarefa = Tarefa(descricao=v[f"t{n}_desc"], tipo=v[f"t{n}_tipo"],
                            responsavel=v[f"t{n}_resp"],
                            prazo=dia(f"t{n}_prazo", f"Prazo da ação {n + 1}"), custo=custo,
                            concluida_em=dia(f"t{n}_concl", f"Conclusão da ação {n + 1}"))
            if not tarefa.vazia():
                tarefas.append(tarefa)
        feita = dia("contencao_feita", "Contenção feita em")
        ishikawa = {}
        for indice, (nome, _dica) in enumerate(SEIS_M):
            linhas = [li.strip() for li in v[f"ish{indice}"].splitlines() if li.strip()]
            if linhas:
                ishikawa[nome] = linhas
        porques_oc = [v[f"po{n}"] for n in range(QUANTOS_PORQUES)]
        porques_de = [v[f"pd{n}"] for n in range(QUANTOS_PORQUES)]
        for lista in (porques_oc, porques_de):   # porquês vazios no fim não contam
            while lista and not lista[-1].strip():
                lista.pop()
        a = self.acao
        acao = AcaoCorretiva(
            rnc_ids=list(self.marcadas), numero=a.numero, aberta_em=aberta,
            titulo=v["titulo"], problema=v["problema"], abrangencia=v["abrangencia"],
            equipe=list(self.equipe), contencao=v["contencao"],
            contencao_feita_em=(datetime.datetime.combine(feita, datetime.time())
                                if feita else None),
            etapa_ocorrencia=v["etapa_ocorrencia"], etapa_deteccao=v["etapa_deteccao"],
            modo_falha=v["modo_falha"], ishikawa=ishikawa, porques_ocorrencia=porques_oc,
            porques_deteccao=porques_de, causa_ocorrencia=v["causa_oc"],
            causa_deteccao=v["causa_de"], tarefas=tarefas,
            padronizar=[c for c, _t in PADRONIZAR if v[f"pad_{c}"]],
            padronizar_texto=v["padronizar_texto"], eficacia_texto=v["eficacia_texto"],
            eficacia_resultado=v["resultado"], encerrada_em=dia("encerrada", "Encerrada em"),
            lancado_por=a.lancado_por, criado_em=a.criado_em, id=a.id, versao=a.versao)
        return acao, erros

    def _gravar(self) -> bool:
        if not self.pode_editar:
            return False
        acao, erros = self.ler()
        erros += [e for e in conferir(acao) if e not in erros]
        if erros:
            self._erros = erros
            self.mudou.emit()
            return False
        try:
            resultado = conflito.gravar(
                self.janela, f"ação {acao.numero}",
                lambda forcar: self.repo.salvar_acao(acao, forcar=forcar))
            if resultado == conflito.VER:
                self.abrir(self.repo.obter_acao(acao.id), None, self.pode_editar)
                return False
            if resultado == conflito.VOLTAR:
                return False
            self.acao = resultado
        except ErroDeValidacao as erro:
            self._erros = erro.mensagens
            self.mudou.emit()
            return False
        self.alterado = False
        self.gravou = True
        self._erros = []
        self.mudou.emit()
        return True

    def _licoes(self) -> list:
        return self.repo.licoes_da_acao(self.acao.id) if self.acao and self.acao.id else []
