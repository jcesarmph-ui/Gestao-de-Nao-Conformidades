"""Ficha da RNC em QML (fase 0.7): página dentro da janela, com "Voltar à lista".

Mesmas regras da ficha antiga (`interface/janela_rnc.py`): só data e cliente/fornecedor são
obrigatórios (erro em vermelho); o resto que faltar vira aviso amarelo e não impede salvar;
prazo de avaliação só informativo; cliente novo pergunta "Criar novo" / "Voltar e escolher da
lista"; no modo consulta tudo fica travado. As fichas da devolução, da ação corretiva e das
lições ainda são as antigas (abrem por cima até serem refeitas).

`FichaRnc` é a ponte: guarda os valores digitados (`definir`), calcula os avisos e grava. O QML
(`qml/FichaRnc.qml`) só desenha.
"""

import datetime
import getpass
import os
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtWidgets import QFileDialog, QMessageBox, QWidget

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface_qml import conflito
from gestao_rnc.regras import padronizacao
from gestao_rnc.regras.acao_corretiva import motivos_para_abrir
from gestao_rnc.regras.acao_corretiva import numero_por_extenso as numero_ac
from gestao_rnc.regras.codigos import (
    DEFEITOS,
    DETECTADO_POR,
    DISPOSICOES,
    OPERACOES,
    ORIGENS,
    defeito_por_extenso,
)
from gestao_rnc.regras.numeracao import formatar, separar
from gestao_rnc.regras.prazos import prazo_avaliacao
from gestao_rnc.regras.rnc import (
    Rnc,
    conferir,
    data_hora_do_texto,
    kg_do_texto,
    kg_para_tela,
    pendencias,
)

DICAS = {
    "numero": ("Número sugerido pelo programa (dá para mudar). Depois o programa continua a "
                   "partir do maior número do ano. Escreva-o na folha antes de digitalizar."),
    "operacao": "Serviço: a bobina é do cliente, a MG só corta. "
                "Venda: a MG compra, corta e vende.",
    "detectado": "Quem achou o problema. Achado pelo cliente = escape (a falha passou por nós).",
    "origem": "De onde veio o problema (não é a causa raiz: essa fica na análise 8D).",
    "disposicao": "O que fazer com o material. Aceito com concessão: o cliente aceita como está.",
    "lote": "Lote MG (MG-20xxx): é ele que rastreia o material, até nas sobras SB-001/CH-001.",
    "parado": "Com o cliente parado, o prazo para avaliar o material cai de 4 h para 2 h.",
    "prazo": "4 horas úteis desde a chegada (2 h com o cliente parado). "
             "Horário útil: segunda a sexta, 7h–12h e 13h–17h.",
    "acao": "Ação corretiva (8D): descobrir a causa raiz e impedir que o problema volte.",
}
TEXTOS = ("chegada", "nf", "of", "cliente", "produto", "lote", "quantidade", "descricao",
          "aprovada", "reprovada", "detectado_resp", "info_visuais", "analise_resp",
          "disposicao_desc", "orientacao", "orientacao_resp", "aprov_resp")
DATAS = (("detectado_data", "Data do detector"), ("analise_data", "Data da análise"),
         ("orientacao_data", "Data da orientação"), ("aprov_data", "Data da aprovação"))
ESCOLHAS = ("aprov_seguida", "aprov_nova", "aprov_produto")   # sim / nao (/ na) ou None
LISTAS = ("operacao", "detectado", "origem", "defeito", "disposicao")
CAIXAS = ("parado",)


def _dia_para_tela(dia: datetime.date | None) -> str:
    return dia.strftime("%d/%m/%Y") if dia else ""


def _dia_do_texto(texto: str) -> datetime.date | None:
    """dd/mm/aaaa → data; vazio → None; inválido → ValueError."""
    texto = (texto or "").strip()
    return datetime.datetime.strptime(texto, "%d/%m/%Y").date() if texto else None


def _opcoes(valores: list[str]) -> list[dict]:
    return [{"valor": v, "texto": v} for v in valores]


class FichaRnc(QObject):
    carregou = Signal()       # outra RNC aberta: os campos releem os valores
    mudou = Signal()          # avisos, erros, botões
    terminou = Signal(bool)   # fechou a ficha (True = gravou algo)
    opcoesMudaram = Signal()  # noqa: N815 — código de defeito ou disposição novo

    def __init__(self, repo: Repositorio, janela: QWidget | None = None) -> None:
        super().__init__()
        self.repo = repo
        self.janela = janela      # "pai" das perguntas e das fichas antigas
        self.rnc: Rnc | None = None
        self.numero = ""
        self.valores: dict = {}
        self.pode_editar = True
        self.alterado = False
        self.gravou = False
        self.pdfs: list[str] = []          # já gravados
        self.pdfs_novos: list[Path] = []   # escolhidos agora, copiados ao salvar
        self.confirmou_nome_novo = False
        self.nomes: list[str] = []
        self._erros: list[str] = []
        self.ultima_acao = self.ultimas_licoes = None
        self.ao_abrir_acao = None        # ... e a ação corretiva
        self.abrir(None)

    # --- Abrir -----------------------------------------------------------------------------

    def abrir(self, rnc: Rnc | None, pode_editar: bool = True,
              agora: datetime.datetime | None = None) -> None:
        agora = agora or datetime.datetime.now()
        self.rnc = rnc
        self.pode_editar = pode_editar and not self.repo.modo_consulta
        self.numero = rnc.numero if rnc else self.repo.proximo_numero(agora.year)
        self.nomes = self.repo.nomes_usados()
        self.pdfs = self.repo.pdfs_da_rnc(rnc.id, rnc.pdf) if rnc else []
        self.pdfs_novos = []
        self.confirmou_nome_novo = False
        self.alterado = self.gravou = False
        self._erros = []
        r = rnc
        self.sugerido = self.numero
        self.valores = {
            "numero": self.numero,
            "chegada": (r.chegada if r else agora).strftime("%d/%m/%Y %H:%M"),
            "parado": bool(r and r.cliente_parado), "nf": r.nf if r else "",
            "of": r.of if r else "", "cliente": r.cliente if r else "",
            "operacao": r.operacao if r else None, "produto": r.produto if r else "",
            "lote": r.lote if r else "",
            "quantidade": kg_para_tela(r.quantidade_kg) if r else "",
            "detectado": r.detectado_por if r else None, "origem": r.origem if r else None,
            "defeito": r.defeito if r else None, "descricao": r.descricao if r else "",
            "disposicao": r.disposicao if r else None,
            "aprovada": kg_para_tela(r.aprovada_kg) if r else "",
            "reprovada": kg_para_tela(r.reprovada_kg) if r else "",
            "detectado_resp": r.detectado_nome if r else "",
            "detectado_data": _dia_para_tela(r.detectado_data if r else None),
            "info_visuais": r.info_visuais if r else "",
            "analise_resp": r.analise_responsavel if r else "",
            "analise_data": _dia_para_tela(r.analise_data if r else None),
            "disposicao_desc": r.disposicao_descricao if r else "",
            "orientacao": r.orientacao_retrabalho if r else "",
            "orientacao_resp": r.orientacao_responsavel if r else "",
            "orientacao_data": _dia_para_tela(r.orientacao_data if r else None),
            "aprov_seguida": r.aprov_seguida if r else None,
            "aprov_nova": r.aprov_nova_rncp if r else None,
            "aprov_produto": r.aprov_produto if r else None,
            "aprov_resp": r.aprov_responsavel if r else "",
            "aprov_data": _dia_para_tela(r.aprov_data if r else None),
        }
        self.carregou.emit()
        self.mudou.emit()

    # --- O que o QML lê ----------------------------------------------------------------------

    @Property(str, notify=mudou)
    def titulo(self) -> str:
        texto = f"RNC {self.numero}" + (" — nova" if self.rnc is None else "")
        return texto + ("" if self.pode_editar else " — SOMENTE CONSULTA")

    @Property(str, notify=mudou)
    def numeroRnc(self) -> str:  # noqa: N802
        return self.numero

    @Property(bool, notify=mudou)
    def podeEditar(self) -> bool:  # noqa: N802
        return self.pode_editar

    @Property(bool, notify=mudou)
    def nova(self) -> bool:
        return self.rnc is None

    @Property("QVariantMap", notify=carregou)
    def campos(self) -> dict:
        return self.valores

    @Property("QVariantMap", constant=True)
    def dicas(self) -> dict:
        return DICAS

    @Property("QVariantMap", notify=opcoesMudaram)
    def opcoes(self) -> dict:
        return {"operacao": _opcoes(OPERACOES), "detectado": _opcoes(DETECTADO_POR),
                "origem": _opcoes(ORIGENS), "disposicao": _opcoes(DISPOSICOES),
                "defeito": [{"valor": c, "texto": defeito_por_extenso(c)} for c, _n in DEFEITOS]}

    @Property(str, notify=mudou)
    def lancado(self) -> str:
        r = self.rnc
        quem = r.lancado_por if r else getpass.getuser()
        quando = f" em {r.criado_em:%d/%m/%Y %H:%M}" if r and r.criado_em else ""
        return quem + quando

    @Property(str, notify=mudou)
    def prazo(self) -> str:
        chegada = data_hora_do_texto(self.valores["chegada"])
        if chegada is None:
            return "— (falta a data da chegada)"
        return f"até {prazo_avaliacao(chegada, self.valores['parado']):%d/%m %H:%M}"

    @Property(str, notify=mudou)
    def erros(self) -> str:
        return "\n".join(f"✖ {erro}" for erro in self._erros)

    @Property(str, notify=mudou)
    def pendentes(self) -> str:
        if not self.pode_editar:
            return ""
        faltam = pendencias(self.ler()[0])
        return (f"⚠ Falta preencher: {', '.join(faltam)} (dá para salvar assim e completar "
                "depois).") if faltam else ""

    @Property(str, notify=mudou)
    def avisoCliente(self) -> str:  # noqa: N802
        return padronizacao.aviso_nome_novo(self.valores["cliente"], self.nomes)

    @Property("QVariantList", notify=mudou)
    def listaPdfs(self) -> list[dict]:  # noqa: N802
        return ([{"nome": Path(c).name, "novo": False} for c in self.pdfs]
                + [{"nome": f"{c.name} (vai para a rede ao salvar)", "novo": True}
                   for c in self.pdfs_novos])

    @Property(str, notify=mudou)
    def botaoAcao(self) -> str:  # noqa: N802
        ligadas = self._acoes_ligadas()
        if not (self.pode_editar or ligadas):
            return ""
        return f"Abrir {numero_ac(ligadas[0][1])}" if ligadas else "Abrir ação corretiva"

    @Property(str, notify=mudou)
    def avisoAcao(self) -> str:  # noqa: N802
        motivos = motivos_para_abrir(self.ler()[0], self.repo.listar_rncs(),
                                     bool(self._acoes_ligadas()))
        return f"⚠ Sugestão: abrir ação corretiva — {'; '.join(motivos)}." if motivos else ""

    @Property(str, notify=mudou)
    def licoes(self) -> str:
        defeito = self.valores["defeito"]
        quantas = len(self.repo.listar_licoes(defeito=defeito)) if defeito else 0
        if not quantas:
            return ""
        return (f"{quantas} lição aprendida sobre este defeito — ver" if quantas == 1
                else f"{quantas} lições aprendidas sobre este defeito — ver")

    # --- O que o QML chama -------------------------------------------------------------------

    @Slot(str, "QVariant")
    def definir(self, campo: str, valor) -> None:
        if not self.pode_editar or self.valores.get(campo) == valor:
            return
        if (campo in LISTAS or campo in ESCOLHAS) and valor == "":
            valor = None
        self.valores[campo] = valor
        self.alterado = True
        if campo == "numero":
            self.numero = valor.strip()
        if campo == "cliente":
            self.confirmou_nome_novo = False
        self.mudou.emit()

    @Slot(str, result="QVariantList")
    def sugestoes(self, texto: str) -> list[str]:
        """Nomes já usados que têm o texto (lista do campo cliente, estilo Google)."""
        if not texto.strip():
            return []
        return padronizacao.filtrar(texto, self.nomes)[:12]

    @Slot(result=bool)
    def salvar(self) -> bool:
        if not self._gravar():
            return False
        self.terminou.emit(True)
        return True

    @Slot()
    def voltar(self) -> None:
        """Voltar à lista (pergunta se há algo digitado sem salvar)."""
        if self.alterado and self.pode_editar:
            resposta = QMessageBox.question(
                self.janela, "Sair sem salvar",
                "Há mudanças nesta RNC que não foram salvas.\n\nSair mesmo assim?")
            if resposta != QMessageBox.Yes:
                return
        self.alterado = False
        self.terminou.emit(self.gravou)

    @Slot()
    def excluir(self) -> None:
        if self.rnc is None or not self.pode_editar:
            return
        resposta = QMessageBox.question(
            self.janela, "Mandar para a Lixeira",
            f"Mandar a RNC {self.rnc.numero} para a Lixeira?\n\nDá para restaurar depois.")
        if resposta != QMessageBox.Yes:
            return
        try:
            self.repo.excluir_rnc(self.rnc.id, getpass.getuser())
        except ErroDeValidacao as erro:
            self._mostrar_erros(erro.mensagens)
            return
        self.alterado = False
        self.terminou.emit(True)

    @Slot()
    def escolherPdf(self) -> None:  # noqa: N802
        if not self.repo.pasta_pdfs():
            pasta = QFileDialog.getExistingDirectory(
                self.janela, "Pasta da rede onde ficam os PDFs das RNCs (escolha só uma vez)")
            if not pasta:
                return
            try:
                self.repo.definir_pasta_pdfs(pasta)
            except ErroDeValidacao as erro:
                self._mostrar_erros(erro.mensagens)
                return
        arquivos, _ = QFileDialog.getOpenFileNames(self.janela, "PDFs digitalizados da RNC", "",
                                                   "PDF (*.pdf)")
        if arquivos:
            self.pdfs_novos += [Path(a) for a in arquivos]
            self.alterado = True
            self.mudou.emit()

    def _caminho_pdf(self, indice: int) -> Path | None:
        if 0 <= indice < len(self.pdfs):
            return Path(self.pdfs[indice])
        indice -= len(self.pdfs)
        return self.pdfs_novos[indice] if 0 <= indice < len(self.pdfs_novos) else None

    @Slot(int)
    def abrirPdf(self, indice: int) -> None:  # noqa: N802
        caminho = self._caminho_pdf(indice)
        if caminho is None or not caminho.is_file():
            self._mostrar_erros([f"PDF não encontrado: {caminho}"])
            return
        os.startfile(str(caminho))  # noqa: S606 — abre no leitor de PDF do Windows

    @Slot(int)
    def removerPdf(self, indice: int) -> None:  # noqa: N802
        """Tira o PDF da ficha (o arquivo continua na pasta da rede)."""
        if not self.pode_editar or self._caminho_pdf(indice) is None:
            return
        if indice < len(self.pdfs):
            del self.pdfs[indice]
        else:
            del self.pdfs_novos[indice - len(self.pdfs)]
        self.alterado = True
        self.mudou.emit()

    def _gravar_se_preciso(self) -> bool:
        """Antes de abrir a devolução/ação: grava só se a RNC é nova ou tem mudança.

        Gravar sem mudança aumentava a versão da ficha à toa (e mostrava "Salvo").
        """
        if not self.pode_editar or (self.rnc is not None and self.rnc.id is not None
                                    and not self.alterado):
            return True
        return self._gravar()

    @Slot()
    def abrirAcao(self) -> None:  # noqa: N802
        from gestao_rnc.interface.janela_acao import JanelaAcao

        if not self._gravar_se_preciso():
            return
        ligadas = self._acoes_ligadas()
        acao = self.repo.obter_acao(ligadas[0][0]) if ligadas else None
        if self.ao_abrir_acao is not None:
            self.ao_abrir_acao(acao, self.rnc, self.pode_editar)
            return
        ficha = JanelaAcao(self.repo, acao, rnc=self.rnc, pode_editar=self.pode_editar,
                           parent=self.janela)
        self.ultima_acao = ficha
        ficha.exec()
        self.mudou.emit()

    @Slot()
    def verLicoes(self) -> None:  # noqa: N802
        from gestao_rnc.interface.janela_licao import JanelaLicoesDoDefeito

        defeito = self.valores["defeito"]
        if defeito:
            janela = JanelaLicoesDoDefeito(self.repo.listar_licoes(defeito=defeito), defeito,
                                           parent=self.janela)
            self.ultimas_licoes = janela
            janela.exec()

    # --- Ler e gravar ------------------------------------------------------------------------

    def ler(self) -> tuple[Rnc, list[str]]:
        """A RNC como está na tela + erros de digitação (número que não é número etc.)."""
        v = self.valores
        erros, kg = [], {}
        for chave, nome in (("quantidade", "Quantidade"), ("aprovada", "Quantidade aprovada"),
                            ("reprovada", "Quantidade reprovada")):
            try:
                kg[chave] = kg_do_texto(v[chave])
            except ValueError:
                kg[chave] = None
                erros.append(f"{nome}: digite só números (ex.: 1.500 ou 1.500,5).")
        chegada = data_hora_do_texto(v["chegada"])
        if chegada is None and v["chegada"].strip():
            erros.append("Data da chegada inválida: use dd/mm/aaaa hh:mm.")
        dias = {}
        for chave, nome in DATAS:
            try:
                dias[chave] = _dia_do_texto(v[chave])
            except ValueError:
                dias[chave] = None
                erros.append(f"{nome} inválida: use dd/mm/aaaa.")
        partes = separar(v["numero"])
        numero = formatar(*partes) if partes else v["numero"].strip()
        if partes and self.repo.numero_em_uso(numero, self.rnc.id if self.rnc else None):
            erros.append(f"O número {numero} já é de outra RNC (veja também a Lixeira).")
        base = self.rnc
        rnc = Rnc(
            numero=numero, chegada=chegada, cliente=v["cliente"], defeito=v["defeito"],
            origem=v["origem"], detectado_por=v["detectado"], cliente_parado=v["parado"],
            operacao=v["operacao"], produto=v["produto"], lote=v["lote"],
            quantidade_kg=kg["quantidade"], descricao=v["descricao"],
            disposicao=v["disposicao"], aprovada_kg=kg["aprovada"],
            reprovada_kg=kg["reprovada"], nf=v["nf"], of=v["of"],
            detectado_nome=v["detectado_resp"], detectado_data=dias["detectado_data"],
            info_visuais=v["info_visuais"], analise_responsavel=v["analise_resp"],
            analise_data=dias["analise_data"], disposicao_descricao=v["disposicao_desc"],
            orientacao_retrabalho=v["orientacao"], orientacao_responsavel=v["orientacao_resp"],
            orientacao_data=dias["orientacao_data"], aprov_seguida=v["aprov_seguida"],
            aprov_nova_rncp=v["aprov_nova"], aprov_produto=v["aprov_produto"],
            aprov_responsavel=v["aprov_resp"], aprov_data=dias["aprov_data"],
            pdf=base.pdf if base else None,
            lancado_por=base.lancado_por if base else getpass.getuser(),
            criado_em=base.criado_em if base else None, id=base.id if base else None,
            versao=base.versao if base else 0)
        return rnc, erros

    def _mostrar_erros(self, erros: list[str]) -> None:
        self._erros = erros
        self.mudou.emit()

    def pergunta_nome_novo(self, nome: str) -> bool:
        """Nome que nenhuma RNC usa: "Criar novo" ou "Voltar e escolher da lista"."""
        lista = padronizacao.parecidos(nome, self.nomes)
        texto = f"\"{nome}\" ainda não foi usado em nenhuma RNC."
        if lista:
            texto += f"\n\nParecidos: {', '.join(lista)}"
        caixa = QMessageBox(QMessageBox.Question, "Cliente / fornecedor novo", texto,
                            parent=self.janela)
        criar = caixa.addButton("Criar novo", QMessageBox.AcceptRole)
        caixa.addButton("Voltar e escolher da lista", QMessageBox.RejectRole)
        caixa.exec()
        return caixa.clickedButton() is criar

    def _gravar(self) -> bool:
        """Grava sem sair da ficha (Salvar volta à lista; devolução/ação continuam nela)."""
        if not self.pode_editar:
            return False
        rnc, erros = self.ler()
        erros += conferir(rnc)
        if erros:
            self._mostrar_erros(erros)
            return False
        if padronizacao.nome_novo(rnc.cliente, self.nomes) and not self.confirmou_nome_novo:
            if not self.pergunta_nome_novo(rnc.cliente.strip()):
                return False
            self.confirmou_nome_novo = True
        try:
            if rnc.id is None:
                rnc = self.repo.incluir_rnc(
                    rnc, numero_digitado=rnc.numero != self.sugerido)
            else:
                resultado = conflito.gravar(
                    self.janela, f"RNC {rnc.numero}",
                    lambda forcar: self.repo.alterar_rnc(rnc, forcar=forcar))
                if resultado == conflito.VER:
                    self.abrir(self.repo.obter_rnc(rnc.id), self.pode_editar)
                    return False
                if resultado == conflito.VOLTAR:
                    return False
            if rnc.id is not None and (self.pdfs_novos or self.pdfs != self.repo.pdfs_da_rnc(
                    rnc.id, rnc.pdf)):
                for arquivo in self.pdfs_novos:
                    self.pdfs.append(self.repo.copiar_pdf(arquivo, rnc.numero, varios=True))
                self.repo.gravar_pdfs_rnc(rnc.id, self.pdfs)
                rnc.pdf = self.pdfs[0] if self.pdfs else None
        except ErroDeValidacao as erro:
            self._mostrar_erros(erro.mensagens)
            return False
        self.rnc = rnc
        self.numero = rnc.numero   # outro computador pode ter usado o número antes
        if self.valores["numero"] != rnc.numero:
            self.valores["numero"] = rnc.numero
            self.carregou.emit()
        self.pdfs_novos = []
        self.alterado = False
        self.gravou = True
        self._erros = []
        self.mudou.emit()
        return True


    def _acoes_ligadas(self) -> list[tuple[int, str]]:
        if self.rnc is None or self.rnc.id is None:
            return []
        return self.repo.acoes_da_rnc().get(self.rnc.id, [])
