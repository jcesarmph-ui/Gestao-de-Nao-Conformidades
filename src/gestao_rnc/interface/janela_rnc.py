"""Ficha da RNC: incluir, ver e alterar um registro de não conformidade (fase 0.2).

Quatro caixas em duas faixas: Identificação | Material e Problema | Decisão. Poucas travas
(pedido de 2026-11-24): só a data e o cliente/fornecedor são obrigatórios (erro em vermelho); o
que faltar do resto aparece em amarelo ("Falta preencher: …") e não impede salvar. No modo
consulta tudo fica travado e os botões de mudar somem.
"""

import datetime
import getpass
import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface.componentes import BotaoCalendario, CampoComSugestoes
from gestao_rnc.interface.estilo import estilo
from gestao_rnc.interface.janela_acao import JanelaAcao
from gestao_rnc.interface.janela_devolucao import JanelaDevolucao
from gestao_rnc.interface.janela_licao import JanelaLicoesDoDefeito
from gestao_rnc.interface.tema_icones import por_icone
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
from gestao_rnc.regras.devolucao import numero_por_extenso
from gestao_rnc.regras.prazos import prazo_avaliacao
from gestao_rnc.regras.rnc import (
    Rnc,
    conferir,
    data_hora_do_texto,
    kg_do_texto,
    kg_para_tela,
    pendencias,
)

ESCOLHA = "— escolha —"
DICAS = {
    "operacao": "Serviço: a bobina é do cliente, a MG só corta. "
                "Venda: a MG compra, corta e vende.",
    "detectado": "Quem achou o problema. Achado pelo cliente = escape (a falha passou por nós).",
    "origem": "De onde veio o problema (não é a causa raiz: essa fica na análise 8D).",
    "disposicao": "O que fazer com o material. Aceito com concessão: o cliente aceita como está.",
    "lote": "Lote MG (MG-20xxx): é ele que rastreia o material, até nas sobras SB-001/CH-001.",
    "parado": "Com o cliente parado, o prazo para avaliar o material cai de 4 h para 2 h.",
}


def _lista(opcoes: list[str]) -> QComboBox:
    caixa = QComboBox()
    caixa.addItem(ESCOLHA, None)
    for opcao in opcoes:
        caixa.addItem(opcao, opcao)
    return caixa


def _escolher(caixa: QComboBox, valor: str | None) -> None:
    indice = caixa.findData(valor)
    caixa.setCurrentIndex(max(indice, 0))


class JanelaRnc(QDialog):
    def __init__(self, repo: Repositorio, rnc: Rnc | None = None, pode_editar: bool = True,
                 parent: QWidget | None = None, agora: datetime.datetime | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.rnc = rnc
        self.pode_editar = pode_editar and not repo.modo_consulta
        self.pdf_escolhido: Path | None = None  # copiado para a rede só ao salvar
        self.confirmou_nome_novo = False
        agora = agora or datetime.datetime.now()
        self.numero = rnc.numero if rnc else repo.proximo_numero(agora.year)
        novo = rnc is None
        self.setWindowTitle(f"RNC {self.numero}" + (" — nova" if novo else ""))
        self.setStyleSheet(estilo())
        self.setMinimumWidth(1250)

        # --- Identificação
        self.campo_numero = QLabel(self.numero, objectName="numero_rnc")
        self.campo_numero.setToolTip("Número dado pelo programa: escreva-o na folha de papel "
                                     "antes de digitalizar.")
        self.campo_chegada = QLineEdit(placeholderText="dd/mm/aaaa hh:mm")
        self.campo_chegada.setText(agora.strftime("%d/%m/%Y %H:%M") if novo
                                   else rnc.chegada.strftime("%d/%m/%Y %H:%M"))
        self.botao_calendario = BotaoCalendario(self.campo_chegada)
        linha_chegada = QHBoxLayout()
        linha_chegada.addWidget(self.campo_chegada, 1)
        linha_chegada.addWidget(self.botao_calendario)
        self.campo_parado = QCheckBox("Sim, o cliente está parado esperando")
        self.campo_parado.setToolTip(DICAS["parado"])
        self.campo_nf = QLineEdit(placeholderText="Nota fiscal (se houver)")
        self.campo_of = QLineEdit(placeholderText="Ordem de fabricação (se houver)")
        # Só informativo (pedido de 2026-11-24): sem cronômetro, sem cor, não bloqueia nada.
        self.rotulo_prazo = QLabel(objectName="dica")
        self.rotulo_prazo.setToolTip("4 horas úteis desde a chegada (2 h com o cliente parado). "
                                     "Horário útil: segunda a sexta, 7h–12h e 13h–17h.")
        lancado = rnc.lancado_por if rnc else getpass.getuser()
        quando = f" em {rnc.criado_em:%d/%m/%Y %H:%M}" if rnc and rnc.criado_em else ""
        identificacao = self._caixa("Identificação", [
            ("Nº da RNC", self.campo_numero),
            ("Chegada / abertura", linha_chegada),
            ("Cliente parado?", self.campo_parado),
            ("Nº da NF", self.campo_nf),
            ("Nº da OF", self.campo_of),
            ("Prazo para avaliar", self.rotulo_prazo),
            ("Lançado por", QLabel(f"{lancado}{quando}", objectName="dica")),
        ])

        # --- Material
        self.campo_cliente = CampoComSugestoes()
        self.campo_cliente.setPlaceholderText("Comece a digitar: aparecem os nomes já usados")
        self.campo_cliente.definir_opcoes(repo.nomes_usados())
        self.aviso_cliente = QLabel(objectName="avisos", wordWrap=True)
        self.aviso_cliente.hide()  # só ocupa lugar quando tem texto
        self.campo_cliente.textChanged.connect(self._avisar_cliente)
        coluna_cliente = QVBoxLayout()
        coluna_cliente.setSpacing(2)
        coluna_cliente.addWidget(self.campo_cliente)
        coluna_cliente.addWidget(self.aviso_cliente)
        self.campo_operacao = _lista(OPERACOES)
        self.campo_operacao.setToolTip(DICAS["operacao"])
        self.campo_produto = QLineEdit(placeholderText="Ex.: SB-001, CH-001")
        self.campo_lote = QLineEdit(placeholderText="Ex.: MG-20123")
        self.campo_lote.setToolTip(DICAS["lote"])
        self.campo_quantidade = QLineEdit(placeholderText="Ex.: 1.500")
        material = self._caixa("Material", [
            ("Cliente / fornecedor", coluna_cliente),
            ("Tipo de operação", self.campo_operacao),
            ("Produto / código", self.campo_produto),
            ("Lote MG", self.campo_lote),
            ("Quantidade (kg)", self.campo_quantidade),
        ])

        # --- Problema
        self.campo_detectado = _lista(DETECTADO_POR)
        self.campo_detectado.setToolTip(DICAS["detectado"])
        self.campo_origem = _lista(ORIGENS)
        self.campo_origem.setToolTip(DICAS["origem"])
        self.campo_defeito = QComboBox()
        self.campo_defeito.addItem(ESCOLHA, None)
        for codigo, _nome in DEFEITOS:
            self.campo_defeito.addItem(defeito_por_extenso(codigo), codigo)
        self.campo_descricao = QPlainTextEdit()
        self.campo_descricao.setPlaceholderText("O que foi visto, em poucas palavras")
        self.campo_descricao.setFixedHeight(90)
        # Fase 0.5: lições aprendidas do defeito escolhido (só aparece quando existem)
        self.botao_licoes = QPushButton(objectName="licoes")
        self.botao_licoes.setToolTip("O que já aprendemos com este defeito em outras RNCs.")
        self.botao_licoes.clicked.connect(self.ver_licoes)
        self.botao_licoes.hide()
        problema = self._caixa("Problema", [
            ("Detectado por", self.campo_detectado),
            ("Origem", self.campo_origem),
            ("Defeito", self.campo_defeito),
            ("Descrição", self.campo_descricao),
            ("", self.botao_licoes),
        ])

        # --- Decisão
        self.campo_disposicao = _lista(DISPOSICOES)
        self.campo_disposicao.setToolTip(DICAS["disposicao"])
        self.campo_aprovada = QLineEdit(placeholderText="kg")
        self.campo_reprovada = QLineEdit(placeholderText="kg")
        self.campo_devolucao = QCheckBox("Sim")
        self.botao_devolucao = QPushButton("Abrir ficha da devolução")
        self.botao_devolucao.setToolTip("Ficha do recebimento da devolução (RQ66): pesagem, "
                                        "análise, diretoria e faturamento.")
        self.botao_devolucao.clicked.connect(self.abrir_devolucao)
        self.aviso_devolucao = QLabel(objectName="avisos", wordWrap=True)
        self.aviso_devolucao.hide()
        linha_devolucao = QHBoxLayout()
        linha_devolucao.addWidget(self.campo_devolucao)
        linha_devolucao.addWidget(self.botao_devolucao)
        linha_devolucao.addStretch(1)
        coluna_devolucao = QVBoxLayout()
        coluna_devolucao.setSpacing(2)
        coluna_devolucao.addLayout(linha_devolucao)
        coluna_devolucao.addWidget(self.aviso_devolucao)
        # Ação corretiva (fase 0.4): botão + aviso amarelo quando a regra sugere abrir.
        self.botao_acao = QPushButton("Abrir ação corretiva")
        self.botao_acao.setToolTip("Ação corretiva (8D): descobrir a causa raiz e impedir que "
                                   "o problema volte.")
        self.botao_acao.clicked.connect(self.abrir_acao)
        self.aviso_acao = QLabel(objectName="avisos", wordWrap=True)
        self.aviso_acao.hide()
        linha_acao = QHBoxLayout()
        linha_acao.addWidget(self.botao_acao)
        linha_acao.addStretch(1)
        coluna_acao = QVBoxLayout()
        coluna_acao.setSpacing(2)
        coluna_acao.addLayout(linha_acao)
        coluna_acao.addWidget(self.aviso_acao)
        self.rotulo_pdf = QLabel("Nenhum PDF anexado", objectName="dica", wordWrap=True)
        self.botao_pdf = QPushButton("Anexar PDF")
        por_icone(self.botao_pdf, "add", self._cor_titulo())
        self.botao_pdf.clicked.connect(self.escolher_pdf)
        self.botao_abrir_pdf = QPushButton("Abrir PDF")
        self.botao_abrir_pdf.clicked.connect(self.abrir_pdf)
        linha_pdf = QHBoxLayout()
        linha_pdf.addWidget(self.rotulo_pdf, 1)
        linha_pdf.addWidget(self.botao_pdf)
        linha_pdf.addWidget(self.botao_abrir_pdf)
        decisao = self._caixa("Decisão", [
            ("Disposição", self.campo_disposicao),
            ("Quantidade aprovada (kg)", self.campo_aprovada),
            ("Quantidade reprovada (kg)", self.campo_reprovada),
            ("Teve devolução?", coluna_devolucao),
            ("Ação corretiva", coluna_acao),
            ("PDF digitalizado", linha_pdf),
        ])

        # --- Faixas (caixas da mesma altura e largura em cada faixa)
        tela = QVBoxLayout(self)
        for esquerda, direita in ((identificacao, material), (problema, decisao)):
            faixa = QHBoxLayout()
            faixa.addWidget(esquerda, 1)
            faixa.addWidget(direita, 1)
            tela.addLayout(faixa)
        self.erros = QLabel(objectName="erro", wordWrap=True)
        self.pendentes = QLabel(objectName="avisos", wordWrap=True)
        for rotulo in (self.erros, self.pendentes):
            rotulo.hide()
            tela.addWidget(rotulo)
        botoes = QHBoxLayout()
        self.botao_excluir = QPushButton("Mandar para a Lixeira")
        por_icone(self.botao_excluir, "delete", self._cor_titulo())
        self.botao_excluir.clicked.connect(self.excluir)
        self.botao_excluir.setVisible(not novo)
        botoes.addWidget(self.botao_excluir)
        botoes.addStretch(1)
        self.botao_cancelar = QPushButton("Cancelar" if self.pode_editar else "Fechar")
        self.botao_cancelar.clicked.connect(self.reject)
        botoes.addWidget(self.botao_cancelar)
        self.botao_salvar = QPushButton("SALVAR", objectName="principal")
        self.botao_salvar.setMinimumWidth(240)
        self.botao_salvar.clicked.connect(self.salvar)
        botoes.addWidget(self.botao_salvar)
        tela.addLayout(botoes)

        if rnc is not None:
            self._preencher(rnc)
        self._atualizar_pdf()
        self._aplicar_modo()
        for campo in (self.campo_operacao, self.campo_detectado, self.campo_origem,
                      self.campo_defeito, self.campo_disposicao):
            campo.currentIndexChanged.connect(self._mostrar_pendencias)
        self.campo_quantidade.textChanged.connect(self._mostrar_pendencias)
        self.campo_chegada.textChanged.connect(self._mostrar_prazo)
        self.campo_parado.toggled.connect(self._mostrar_prazo)
        self._mostrar_prazo()
        self.ultima_devolucao = None
        self.campo_devolucao.toggled.connect(self._mostrar_devolucao)
        self._mostrar_devolucao()
        self.ultima_acao = None
        self.ultimas_licoes = None
        self.campo_defeito.currentIndexChanged.connect(self._mostrar_licoes)
        self._mostrar_licoes()
        for campo in (self.campo_detectado, self.campo_defeito):
            campo.currentIndexChanged.connect(self._mostrar_acao)
        self.campo_cliente.textChanged.connect(self._mostrar_acao)
        self._mostrar_acao()

    @staticmethod
    def _cor_titulo() -> str:
        from gestao_rnc.interface.estilo import CORES
        return CORES["titulo"]

    @staticmethod
    def _caixa(titulo: str, linhas: list) -> QGroupBox:
        caixa = QGroupBox(titulo)
        formulario = QFormLayout(caixa)
        formulario.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        formulario.setVerticalSpacing(10)
        for rotulo, campo in linhas:
            formulario.addRow(rotulo, campo)
        return caixa

    # --- Preencher e ler -------------------------------------------------------------------

    def _preencher(self, rnc: Rnc) -> None:
        self.campo_parado.setChecked(rnc.cliente_parado)
        self.campo_cliente.setText(rnc.cliente)
        _escolher(self.campo_operacao, rnc.operacao)
        self.campo_produto.setText(rnc.produto)
        self.campo_lote.setText(rnc.lote)
        self.campo_quantidade.setText(kg_para_tela(rnc.quantidade_kg))
        _escolher(self.campo_detectado, rnc.detectado_por)
        _escolher(self.campo_origem, rnc.origem)
        _escolher(self.campo_defeito, rnc.defeito)
        self.campo_descricao.setPlainText(rnc.descricao)
        _escolher(self.campo_disposicao, rnc.disposicao)
        self.campo_aprovada.setText(kg_para_tela(rnc.aprovada_kg))
        self.campo_reprovada.setText(kg_para_tela(rnc.reprovada_kg))
        self.campo_devolucao.setChecked(rnc.teve_devolucao)
        self.campo_nf.setText(rnc.nf)
        self.campo_of.setText(rnc.of)
        self.aviso_cliente.hide()

    def ler(self) -> tuple[Rnc, list[str]]:
        """A RNC como está na tela + erros de digitação (número que não é número etc.)."""
        erros = []
        quantidades = {}
        for nome, campo in (("Quantidade", self.campo_quantidade),
                            ("Quantidade aprovada", self.campo_aprovada),
                            ("Quantidade reprovada", self.campo_reprovada)):
            try:
                quantidades[nome] = kg_do_texto(campo.text())
            except ValueError:
                quantidades[nome] = None
                erros.append(f"{nome}: digite só números (ex.: 1.500 ou 1.500,5).")
        chegada = data_hora_do_texto(self.campo_chegada.text())
        if chegada is None and self.campo_chegada.text().strip():
            erros.append("Data da chegada inválida: use dd/mm/aaaa hh:mm.")
        base = self.rnc
        rnc = Rnc(
            numero=self.numero, chegada=chegada, cliente=self.campo_cliente.text(),
            defeito=self.campo_defeito.currentData(), origem=self.campo_origem.currentData(),
            detectado_por=self.campo_detectado.currentData(),
            cliente_parado=self.campo_parado.isChecked(),
            operacao=self.campo_operacao.currentData(), produto=self.campo_produto.text(),
            lote=self.campo_lote.text(), quantidade_kg=quantidades["Quantidade"],
            descricao=self.campo_descricao.toPlainText(),
            disposicao=self.campo_disposicao.currentData(),
            aprovada_kg=quantidades["Quantidade aprovada"],
            reprovada_kg=quantidades["Quantidade reprovada"],
            teve_devolucao=self.campo_devolucao.isChecked(),
            nf=self.campo_nf.text(), of=self.campo_of.text(),
            pdf=base.pdf if base else None,
            lancado_por=base.lancado_por if base else getpass.getuser(),
            criado_em=base.criado_em if base else None, id=base.id if base else None,
            versao=base.versao if base else 0)
        return rnc, erros

    # --- Avisos ----------------------------------------------------------------------------

    def _avisar_cliente(self) -> None:
        texto = self.campo_cliente.aviso()
        self.aviso_cliente.setText(texto)
        self.aviso_cliente.setVisible(bool(texto))
        self.confirmou_nome_novo = False

    def _mostrar_prazo(self) -> None:
        chegada = data_hora_do_texto(self.campo_chegada.text())
        if chegada is None:
            self.rotulo_prazo.setText("— (falta a data da chegada)")
            return
        prazo = prazo_avaliacao(chegada, self.campo_parado.isChecked())
        self.rotulo_prazo.setText(f"até {prazo:%d/%m %H:%M}")  # o rótulo diz "Prazo para avaliar"

    def _mostrar_pendencias(self) -> None:
        rnc, _ = self.ler()
        faltam = pendencias(rnc)
        texto = (f"⚠ Falta preencher: {', '.join(faltam)} (dá para salvar assim e completar "
                 "depois).") if faltam else ""
        self.pendentes.setText(texto)
        self.pendentes.setVisible(bool(texto) and self.pode_editar)

    def mostrar_erros(self, erros: list[str]) -> None:
        self.erros.setText("\n".join(f"✖ {erro}" for erro in erros))
        self.erros.setVisible(bool(erros))

    # --- PDF -------------------------------------------------------------------------------

    def _atualizar_pdf(self) -> None:
        if self.pdf_escolhido is not None:
            self.rotulo_pdf.setText(f"{self.pdf_escolhido.name} (vai para a rede ao salvar)")
        elif self.rnc and self.rnc.pdf:
            self.rotulo_pdf.setText(self.rnc.pdf)
        else:
            self.rotulo_pdf.setText("Nenhum PDF anexado")
        self.botao_abrir_pdf.setVisible(bool(self.pdf_escolhido or (self.rnc and self.rnc.pdf)))

    def escolher_pdf(self) -> None:
        if not self.repo.pasta_pdfs():
            pasta = QFileDialog.getExistingDirectory(
                self, "Pasta da rede onde ficam os PDFs das RNCs (escolha só uma vez)")
            if not pasta:
                return
            try:
                self.repo.definir_pasta_pdfs(pasta)
            except ErroDeValidacao as erro:
                self.mostrar_erros(erro.mensagens)
                return
        arquivo, _ = QFileDialog.getOpenFileName(self, "PDF digitalizado da RNC", "",
                                                 "PDF (*.pdf)")
        if arquivo:
            self.pdf_escolhido = Path(arquivo)
            self._atualizar_pdf()

    def abrir_pdf(self) -> None:
        caminho = self.pdf_escolhido or (Path(self.rnc.pdf) if self.rnc and self.rnc.pdf
                                         else None)
        if caminho is None or not caminho.is_file():
            self.mostrar_erros([f"PDF não encontrado: {caminho}"])
            return
        os.startfile(str(caminho))  # noqa: S606 — abre no leitor de PDF do Windows

    # --- Modo e gravação -------------------------------------------------------------------

    def _aplicar_modo(self) -> None:
        """Modo consulta: campos travados (nem dá para começar a digitar) e botões escondidos."""
        pode = self.pode_editar
        for campo in (self.campo_chegada, self.campo_nf, self.campo_of,
                      self.campo_cliente, self.campo_produto,
                      self.campo_lote, self.campo_quantidade, self.campo_aprovada,
                      self.campo_reprovada):
            campo.setReadOnly(not pode)
        self.campo_descricao.setReadOnly(not pode)
        for campo in (self.campo_operacao, self.campo_detectado, self.campo_origem,
                      self.campo_defeito, self.campo_disposicao, self.campo_parado,
                      self.campo_devolucao):
            campo.setEnabled(pode)
        for botao in (self.botao_salvar, self.botao_pdf, self.botao_calendario):
            botao.setVisible(pode)
        self.botao_excluir.setVisible(pode and self.rnc is not None)
        if not pode:
            self.setWindowTitle(f"{self.windowTitle()} — SOMENTE CONSULTA")
        self._mostrar_pendencias()

    def pergunta_nome_novo(self, nome: str) -> bool:
        """Nome que nenhuma RNC usa: "Criar novo" ou "Voltar e escolher da lista"."""
        parecidos = self.campo_cliente.parecidos()
        texto = f"\"{nome}\" ainda não foi usado em nenhuma RNC."
        if parecidos:
            texto += f"\n\nParecidos: {', '.join(parecidos)}"
        caixa = QMessageBox(QMessageBox.Question, "Cliente / fornecedor novo", texto,
                            parent=self)
        criar = caixa.addButton("Criar novo", QMessageBox.AcceptRole)
        caixa.addButton("Voltar e escolher da lista", QMessageBox.RejectRole)
        caixa.exec()
        return caixa.clickedButton() is criar

    # --- Devolução ------------------------------------------------------------------------

    def _devolucao_gravada(self):
        return self.repo.obter_devolucao(self.rnc.id) if self.rnc and self.rnc.id else None

    def _mostrar_devolucao(self) -> None:
        """Botão só com "Teve devolução?" marcado; desmarcar com ficha gravada só avisa."""
        gravada = self._devolucao_gravada()
        marcado = self.campo_devolucao.isChecked()
        self.botao_devolucao.setVisible(marcado and (self.pode_editar or gravada is not None))
        self.botao_devolucao.setText(
            f"Abrir ficha da devolução ({numero_por_extenso(gravada.numero)})" if gravada
            else "Abrir ficha da devolução")
        texto = (f"⚠ Esta RNC já tem a ficha da devolução {numero_por_extenso(gravada.numero)}"
                 ": ela não é apagada ao desmarcar." if gravada and not marcado else "")
        self.aviso_devolucao.setText(texto)
        self.aviso_devolucao.setVisible(bool(texto))

    def abrir_devolucao(self) -> None:
        """Abre (ou cria) a ficha da devolução. RNC nova é gravada antes, para ter o vínculo."""
        if self.rnc is None or self.rnc.id is None or self.pode_editar:
            if self.pode_editar and not self._gravar():
                return
        ficha = JanelaDevolucao(self.repo, self.rnc, self.pode_editar, parent=self)
        self.ultima_devolucao = ficha
        ficha.exec()
        self._mostrar_devolucao()

    # --- Lições aprendidas (fase 0.5) -------------------------------------------------------

    def _mostrar_licoes(self, *_args) -> None:
        defeito = self.campo_defeito.currentData()
        quantas = len(self.repo.listar_licoes(defeito=defeito)) if defeito else 0
        self.botao_licoes.setText(
            f"📘 {quantas} lição aprendida sobre este defeito — ver" if quantas == 1
            else f"📘 {quantas} lições aprendidas sobre este defeito — ver")
        self.botao_licoes.setVisible(quantas > 0)

    def ver_licoes(self) -> None:
        defeito = self.campo_defeito.currentData()
        if not defeito:
            return
        janela = JanelaLicoesDoDefeito(self.repo.listar_licoes(defeito=defeito), defeito,
                                       parent=self)
        self.ultimas_licoes = janela
        janela.exec()

    # --- Ação corretiva (fase 0.4) ----------------------------------------------------------

    def _acoes_ligadas(self) -> list[tuple[int, str]]:
        if self.rnc is None or self.rnc.id is None:
            return []
        return self.repo.acoes_da_rnc().get(self.rnc.id, [])

    def _mostrar_acao(self, *_args) -> None:
        """Botão "Abrir ação corretiva" (ou "Abrir AC 001/26") e a sugestão em amarelo."""
        ligadas = self._acoes_ligadas()
        self.botao_acao.setText(f"Abrir {numero_ac(ligadas[0][1])}" if ligadas
                                else "Abrir ação corretiva")
        self.botao_acao.setVisible(self.pode_editar or bool(ligadas))
        rnc, _ = self.ler()
        motivos = motivos_para_abrir(rnc, self.repo.listar_rncs(), bool(ligadas))
        texto = (f"⚠ Sugestão: abrir ação corretiva — {'; '.join(motivos)}." if motivos else "")
        self.aviso_acao.setText(texto)
        self.aviso_acao.setVisible(bool(texto))

    def abrir_acao(self) -> None:
        """Abre a ação ligada ou cria uma nova já ligada a esta RNC (RNC nova é gravada antes)."""
        if self.pode_editar and not self._gravar():
            return
        ligadas = self._acoes_ligadas()
        acao = self.repo.obter_acao(ligadas[0][0]) if ligadas else None
        ficha = JanelaAcao(self.repo, acao, rnc=self.rnc, pode_editar=self.pode_editar,
                           parent=self)
        self.ultima_acao = ficha
        ficha.exec()
        self._mostrar_acao()

    def salvar(self) -> bool:
        if not self._gravar():
            return False
        self.accept()
        return True

    def _gravar(self) -> bool:
        """Grava sem fechar a ficha (Salvar fecha; abrir a devolução continua nela)."""
        if not self.pode_editar:
            return False
        rnc, erros = self.ler()
        data_digitada = bool(self.campo_chegada.text().strip())
        erros += [e for e in conferir(rnc)  # data errada já foi avisada acima
                  if not (data_digitada and e.startswith("Falta a data"))]
        if erros:
            self.mostrar_erros(erros)
            return False
        if self.campo_cliente.nome_novo() and not self.confirmou_nome_novo:
            if not self.pergunta_nome_novo(self.campo_cliente.text().strip()):
                self.campo_cliente.setFocus()
                self.campo_cliente.mostrar_sugestoes()
                return False
            self.confirmou_nome_novo = True
        try:
            if rnc.id is None:
                rnc = self.repo.incluir_rnc(rnc)
            else:
                self.repo.alterar_rnc(rnc)
            if self.pdf_escolhido is not None:
                rnc.pdf = self.repo.copiar_pdf(self.pdf_escolhido, rnc.numero)
                self.repo.alterar_rnc(rnc)
        except ErroDeValidacao as erro:
            self.mostrar_erros(erro.mensagens)
            return False
        self.rnc = rnc
        self.pdf_escolhido = None
        self.numero = rnc.numero  # outro computador pode ter usado o número antes
        self.campo_numero.setText(rnc.numero)
        self.botao_excluir.setVisible(True)
        self._atualizar_pdf()
        self.mostrar_erros([])
        return True

    def excluir(self) -> None:
        if self.rnc is None or not self.pode_editar:
            return
        resposta = QMessageBox.question(
            self, "Mandar para a Lixeira",
            f"Mandar a RNC {self.rnc.numero} para a Lixeira?\n\nDá para restaurar depois.")
        if resposta != QMessageBox.Yes:
            return
        try:
            self.repo.excluir_rnc(self.rnc.id, getpass.getuser())
        except ErroDeValidacao as erro:
            self.mostrar_erros(erro.mensagens)
            return
        self.accept()
