"""Páginas do menu lateral com listas: RNCs (com pesquisa e "+ NOVA RNC") e Lixeira (fase 0.2).

Lista no padrão do usuário: a linha inteira é clicável e sempre abre o item (usa o clique, não
a mudança de seleção). No modo consulta os botões de mudar somem.
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.interface.componentes import celula, tabela_somente_leitura
from gestao_rnc.interface.estilo import CORES
from gestao_rnc.interface.janela_rnc import JanelaRnc
from gestao_rnc.interface.tema_icones import lupa, por_icone
from gestao_rnc.regras.codigos import defeito_por_extenso
from gestao_rnc.regras.devolucao import numero_por_extenso
from gestao_rnc.regras.padronizacao import chave
from gestao_rnc.regras.rnc import Rnc, kg_para_tela

COLUNAS = ["Nº", "Chegada", "Cliente / fornecedor", "Lote MG", "Quantidade (kg)", "Defeito",
           "Origem", "Detectado por", "Disposição", "Devolução"]
COLUNA_KG = 4


def _linha(rnc: Rnc, rrdm: str | None = None) -> list[str]:
    """Textos da linha. A devolução mostra o nº RRDM (ou "Sim" se marcada sem ficha ainda)."""
    devolucao = numero_por_extenso(rrdm) if rrdm else ("Sim" if rnc.teve_devolucao else "")
    return [rnc.numero, f"{rnc.chegada:%d/%m/%Y %H:%M}", rnc.cliente, rnc.lote,
            kg_para_tela(rnc.quantidade_kg), defeito_por_extenso(rnc.defeito),
            rnc.origem or "", rnc.detectado_por or "", rnc.disposicao or "", devolucao]


def _texto_da_pesquisa(rnc: Rnc, rrdm: str | None) -> str:
    """Tudo o que a pesquisa encontra: a linha, mais NF, OF e produto."""
    return " ".join(_linha(rnc, rrdm) + [rnc.nf, rnc.of, rnc.produto])


class PaginaRncs(QWidget):
    """Lista das RNCs, da mais nova para a mais antiga."""

    mudou = Signal()  # gravou algo: o painel e a Lixeira se atualizam

    def __init__(self, repo: Repositorio, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.pode_editar = True
        self.rncs: list[Rnc] = []
        self.rrdm: dict[int, str] = {}
        self.ultima_ficha: JanelaRnc | None = None
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(0, 14, 0, 0)
        topo = QHBoxLayout()
        self.pesquisa = QLineEdit(
            placeholderText="Pesquisar nº, cliente, lote, NF, OF, defeito, RRDM")
        self.pesquisa.setMinimumWidth(420)
        lupa(self.pesquisa, CORES["dica"])
        self.pesquisa.textChanged.connect(self.preencher)
        topo.addWidget(self.pesquisa)
        self.contagem = QLabel(objectName="dica")
        topo.addWidget(self.contagem)
        topo.addStretch(1)
        self.botao_nova = QPushButton("NOVA RNC", objectName="principal")
        self.botao_nova.setStyleSheet("font-size: 15pt; padding: 10px 26px;")
        por_icone(self.botao_nova, "add", "#ffffff")
        self.botao_nova.clicked.connect(lambda: self.abrir(None))
        topo.addWidget(self.botao_nova)
        coluna.addLayout(topo)
        self.tabela = tabela_somente_leitura(COLUNAS)
        self.tabela.cellClicked.connect(lambda linha, _c: self.abrir_linha(linha))
        coluna.addWidget(self.tabela, 1)
        self.vazio = QLabel("Nenhuma RNC ainda. Clique em NOVA RNC para lançar a primeira.",
                            objectName="dica", alignment=Qt.AlignCenter)
        coluna.addWidget(self.vazio)
        self.atualizar()

    def atualizar(self) -> None:
        self.rncs = self.repo.listar_rncs()
        self.rrdm = self.repo.numeros_rrdm()
        self.preencher()

    def visiveis(self) -> list[Rnc]:
        procurado = chave(self.pesquisa.text())
        if not procurado:
            return self.rncs
        return [r for r in self.rncs
                if procurado in chave(_texto_da_pesquisa(r, self.rrdm.get(r.id)))]

    def preencher(self) -> None:
        visiveis = self.visiveis()
        self.tabela.setRowCount(len(visiveis))
        for numero, rnc in enumerate(visiveis):
            for coluna, texto in enumerate(_linha(rnc, self.rrdm.get(rnc.id))):
                item = celula(texto, rnc.id)
                if coluna == COLUNA_KG:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.tabela.setItem(numero, coluna, item)
        total = len(self.rncs)
        self.contagem.setText(f"{len(visiveis)} de {total}" if len(visiveis) != total
                              else f"{total} RNC" + ("s" if total != 1 else ""))
        self.vazio.setVisible(total == 0)
        self.tabela.setVisible(total > 0)

    def definir_modo(self, pode_editar: bool) -> None:
        self.pode_editar = pode_editar
        self.botao_nova.setVisible(pode_editar)

    def abrir_linha(self, linha: int) -> None:
        item = self.tabela.item(linha, 0)
        if item is not None:
            self.abrir(self.repo.obter_rnc(item.data(Qt.UserRole)))

    def abrir(self, rnc: Rnc | None) -> None:
        ficha = JanelaRnc(self.repo, rnc, self.pode_editar, parent=self)
        self.ultima_ficha = ficha
        if ficha.exec():
            self.atualizar()
            self.mudou.emit()


class PaginaLixeira(QWidget):
    """RNCs excluídas: restaurar ou apagar de vez (com confirmação)."""

    mudou = Signal()

    def __init__(self, repo: Repositorio, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(0, 14, 0, 0)
        coluna.addWidget(QLabel("O que foi excluído fica aqui. Restaurar devolve a RNC à lista; "
                                "excluir permanentemente apaga de vez.", objectName="dica"))
        self.tabela = tabela_somente_leitura(["Nº", "Cliente / fornecedor", "Defeito",
                                              "Excluída em", "Excluída por"])
        coluna.addWidget(self.tabela, 1)
        botoes = QHBoxLayout()
        self.botao_restaurar = QPushButton("Restaurar")
        por_icone(self.botao_restaurar, "restore_from_trash", CORES["titulo"])
        self.botao_restaurar.clicked.connect(self.restaurar)
        self.botao_apagar = QPushButton("Excluir permanentemente")
        por_icone(self.botao_apagar, "delete", CORES["titulo"])
        self.botao_apagar.clicked.connect(self.apagar)
        botoes.addWidget(self.botao_restaurar)
        botoes.addWidget(self.botao_apagar)
        botoes.addStretch(1)
        coluna.addLayout(botoes)
        self.erro = QLabel(objectName="erro")
        self.erro.hide()
        coluna.addWidget(self.erro)
        self.atualizar()

    def atualizar(self) -> None:
        excluidas = self.repo.listar_rncs(lixeira=True)
        self.tabela.setRowCount(len(excluidas))
        for linha, rnc in enumerate(excluidas):
            textos = [rnc.numero, rnc.cliente, defeito_por_extenso(rnc.defeito),
                      f"{rnc.excluida_em:%d/%m/%Y %H:%M}", rnc.excluida_por or ""]
            for coluna, texto in enumerate(textos):
                self.tabela.setItem(linha, coluna, celula(texto, rnc.id))
        self._ligar_botoes()

    def definir_modo(self, pode_editar: bool) -> None:
        self.botao_restaurar.setVisible(pode_editar)
        self.botao_apagar.setVisible(pode_editar)

    def _ligar_botoes(self) -> None:
        tem = self.tabela.rowCount() > 0
        self.botao_restaurar.setEnabled(tem)
        self.botao_apagar.setEnabled(tem)

    def _escolhida(self) -> tuple[int, str] | None:
        linha = self.tabela.currentRow()
        if linha < 0:
            self._mostrar_erro("Clique primeiro na RNC da lista.")
            return None
        item = self.tabela.item(linha, 0)
        return item.data(Qt.UserRole), item.text()

    def _mostrar_erro(self, texto: str) -> None:
        self.erro.setText(f"✖ {texto}" if texto else "")
        self.erro.setVisible(bool(texto))

    def restaurar(self) -> None:
        escolhida = self._escolhida()
        if escolhida is None:
            return
        try:
            self.repo.restaurar_rnc(escolhida[0])
        except ErroDeValidacao as erro:
            self._mostrar_erro(" ".join(erro.mensagens))
            return
        self._mostrar_erro("")
        self.atualizar()
        self.mudou.emit()

    def apagar(self, confirmar: bool = True) -> None:
        escolhida = self._escolhida()
        if escolhida is None:
            return
        if confirmar and QMessageBox.question(
                self, "Excluir permanentemente",
                f"Apagar de vez a RNC {escolhida[1]}? Isto não tem volta.") != QMessageBox.Yes:
            return
        try:
            self.repo.excluir_rnc_permanente(escolhida[0])
        except ErroDeValidacao as erro:
            self._mostrar_erro(" ".join(erro.mensagens))
            return
        self._mostrar_erro("")
        self.atualizar()
        self.mudou.emit()

