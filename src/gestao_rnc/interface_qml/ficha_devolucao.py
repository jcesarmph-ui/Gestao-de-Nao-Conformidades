"""Ficha da devolução (RRDM, ex-RQ66) em QML: página própria, sem precisar de RNC (1.2.0).

Tudo opcional, menos a data do recebimento e o cliente; número impossível é erro (vermelho);
soma do líquido diferente da quantidade é aviso amarelo; o líquido de cada linha da pesagem é
calculado (bruto − tara). O número da RRDM é editável (o programa sugere o próximo).

Usa as mesmas peças de formulário da ficha da RNC (`Campo`, `Marcar`, `CampoData`): no QML
desta página, o nome `ficha` aponta para este objeto.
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
from gestao_rnc.regras.codigos import DEFEITOS, OPERACOES, ORIGENS, defeito_por_extenso
from gestao_rnc.regras.devolucao import (
    FATURAMENTO,
    LINHAS_PESAGEM,
    Devolucao,
    Pesagem,
    avisos,
    conferir,
    soma_liquido,
)
from gestao_rnc.regras.numeracao import formatar, separar
from gestao_rnc.regras.rnc import kg_do_texto, kg_para_tela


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
    opcoesMudaram = Signal()  # noqa: N815 — código de defeito/motivo novo

    def __init__(self, repo: Repositorio, janela: QWidget | None = None) -> None:
        super().__init__()
        self.repo = repo
        self.janela = janela
        self.devolucao: Devolucao | None = None
        self.sugerido = ""
        self.nomes: list[str] = []
        self.pdf_escolhido: Path | None = None
        self.confirmou_nome_novo = False
        self.gravou = False
        self.valores: dict = {}
        self.pode_editar = True
        self.alterado = False
        self._erros: list[str] = []

    def abrir(self, devolucao: Devolucao | None, pode_editar: bool = True,
              agora: datetime.datetime | None = None) -> None:
        agora = agora or datetime.datetime.now()
        self.pode_editar = pode_editar and not self.repo.modo_consulta
        d = devolucao or Devolucao(
            numero=self.repo.proximo_rrdm(agora.year), recebida_em=agora.date(),
            lancado_por=getpass.getuser())
        self.devolucao = d
        self.sugerido = d.numero
        self.nomes = self.repo.nomes_usados()
        self.pdf_escolhido = None
        self.confirmou_nome_novo = False
        self.gravou = self.alterado = False
        self._erros = []
        self.valores = {
            "numero": d.numero, "cliente": d.cliente, "operacao": d.operacao,
            "produto": d.produto, "lote": d.lote, "motivo": d.motivo, "origem": d.origem,
            "motivo_tipo": d.motivo_tipo, "descricao": d.descricao,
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

    @Property("QVariantMap", notify=opcoesMudaram)
    def opcoes(self) -> dict:
        def lista(valores):
            return [{"valor": v, "texto": v} for v in valores]
        return {"operacao": lista(OPERACOES), "origem": lista(ORIGENS),
                "motivo": [{"valor": c, "texto": defeito_por_extenso(c)} for c, _n in DEFEITOS]}

    @Property("QVariantMap", constant=True)
    def dicas(self) -> dict:
        return {"numero": "Número da RRDM (NNN/AA): o programa sugere o próximo, mas dá para "
                          "digitar o da folha.",
                "lote": "Lote MG (MG-20xxx): é ele que rastreia o material."}

    @Property("QVariantList", constant=True)
    def faturamento(self) -> list[dict]:
        return [{"chave": chave, "texto": texto} for chave, texto in FATURAMENTO]

    @Property(str, notify=mudou)
    def titulo(self) -> str:
        return "RRDM " + (self.valores.get("numero") or "")

    @Property(str, notify=mudou)
    def avisoCliente(self) -> str:  # noqa: N802
        return padronizacao.aviso_nome_novo(self.valores.get("cliente", ""), self.nomes)

    @Property(str, notify=mudou)
    def pdf(self) -> str:
        if self.pdf_escolhido is not None:
            return f"{self.pdf_escolhido.name} (vai para a rede ao salvar)"
        if self.devolucao and self.devolucao.pdf:
            return self.devolucao.pdf
        return "Nenhum PDF anexado"

    @Property(bool, notify=mudou)
    def temPdf(self) -> bool:  # noqa: N802
        return bool(self.pdf_escolhido or (self.devolucao and self.devolucao.pdf))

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
        if campo in ("operacao", "motivo", "origem", "motivo_tipo") and valor == "":
            valor = None
        self.valores[campo] = valor
        self.alterado = True
        if campo == "cliente":
            self.confirmou_nome_novo = False
        self.mudou.emit()

    @Slot(str, result="QVariantList")
    def sugestoes(self, texto: str) -> list[str]:
        if not texto.strip():
            return []
        return padronizacao.filtrar(texto, self.nomes)[:12]

    @Slot(result=bool)
    def salvar(self) -> bool:
        if not self.pode_editar:
            return False
        devolucao, erros = self.ler()
        erros += [e for e in conferir(devolucao) if e not in erros]
        if erros:
            self._mostrar_erros(erros)
            return False
        if padronizacao.nome_novo(devolucao.cliente, self.nomes) and not self.confirmou_nome_novo:
            if not self.pergunta_nome_novo(devolucao.cliente.strip()):
                return False
            self.confirmou_nome_novo = True
        try:
            resultado = conflito.gravar(
                self.janela, f"RRDM {devolucao.numero}",
                lambda forcar: self.repo.salvar_devolucao(
                    devolucao, forcar=forcar,
                    numero_digitado=devolucao.numero != self.sugerido))
            if resultado == conflito.VER:
                self.abrir(self.repo.obter_devolucao(devolucao.id), self.pode_editar)
                return False
            if resultado == conflito.VOLTAR:
                return False
            devolucao = resultado
            if self.pdf_escolhido is not None:
                devolucao.pdf = self.repo.copiar_pdf(self.pdf_escolhido, devolucao.numero, "RRDM")
                devolucao = self.repo.salvar_devolucao(devolucao)
        except ErroDeValidacao as erro:
            self._mostrar_erros(erro.mensagens)
            return False
        self.devolucao = devolucao
        self.pdf_escolhido = None
        self.alterado = False
        self.gravou = True
        self.terminou.emit(True)
        return True

    @Slot()
    def voltar(self) -> None:
        """Voltar à lista (pergunta se há algo digitado sem salvar)."""
        if self.alterado and self.pode_editar:
            resposta = QMessageBox.question(
                self.janela, "Sair sem salvar",
                "Há mudanças nesta devolução que não foram salvas.\n\nSair mesmo assim?")
            if resposta != QMessageBox.Yes:
                return
        self.alterado = False
        self.terminou.emit(self.gravou)

    @Slot()
    def excluir(self) -> None:
        d = self.devolucao
        if d is None or d.id is None or not self.pode_editar:
            return
        resposta = QMessageBox.question(
            self.janela, "Mandar para a Lixeira",
            f"Mandar a RRDM {d.numero} para a Lixeira?\n\nDá para restaurar depois.")
        if resposta != QMessageBox.Yes:
            return
        try:
            self.repo.excluir_devolucao(d.id, getpass.getuser())
        except ErroDeValidacao as erro:
            self._mostrar_erros(erro.mensagens)
            return
        self.alterado = False
        self.terminou.emit(True)

    @Slot()
    def escolherPdf(self) -> None:  # noqa: N802
        if not self.repo.pasta_pdfs():
            pasta = QFileDialog.getExistingDirectory(
                self.janela, "Pasta da rede onde ficam os PDFs (escolha só uma vez)")
            if not pasta:
                return
            try:
                self.repo.definir_pasta_pdfs(pasta)
            except ErroDeValidacao as erro:
                self._mostrar_erros(erro.mensagens)
                return
        arquivo, _ = QFileDialog.getOpenFileName(self.janela, "PDF digitalizado da RRDM", "",
                                                 "PDF (*.pdf)")
        if arquivo:
            self.pdf_escolhido = Path(arquivo)
            self.alterado = True
            self.mudou.emit()

    @Slot()
    def abrirPdf(self) -> None:  # noqa: N802
        d = self.devolucao
        caminho = self.pdf_escolhido or (Path(d.pdf) if d and d.pdf else None)
        if caminho is None or not caminho.is_file():
            self._mostrar_erros([f"PDF não encontrado: {caminho}"])
            return
        os.startfile(str(caminho))  # noqa: S606 — abre no leitor de PDF do Windows

    def _mostrar_erros(self, erros: list[str]) -> None:
        self._erros = erros
        self.mudou.emit()

    def pergunta_nome_novo(self, nome: str) -> bool:
        """Nome que ninguém usa: "Criar novo" ou "Voltar e escolher da lista"."""
        lista = padronizacao.parecidos(nome, self.nomes)
        texto = f"\"{nome}\" ainda não foi usado."
        if lista:
            texto += f"\n\nParecidos: {', '.join(lista)}"
        caixa = QMessageBox(QMessageBox.Question, "Cliente / fornecedor novo", texto,
                            parent=self.janela)
        criar = caixa.addButton("Criar novo", QMessageBox.AcceptRole)
        caixa.addButton("Voltar e escolher da lista", QMessageBox.RejectRole)
        caixa.exec()
        return caixa.clickedButton() is criar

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
        partes = separar(v["numero"])
        numero = formatar(*partes) if partes else v["numero"].strip()
        if partes and self.repo.rrdm_em_uso(numero, base.id):
            erros.append(f"O número RRDM {numero} já é de outra devolução (veja também a "
                         "Lixeira).")
        devolucao = Devolucao(
            numero=numero, cliente=v["cliente"], operacao=v["operacao"], produto=v["produto"],
            lote=v["lote"], motivo=v["motivo"], origem=v["origem"], motivo_tipo=v["motivo_tipo"],
            descricao=v["descricao"],
            pdf=base.pdf, rnc_id=base.rnc_id, nf_cliente=v["nf"],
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
