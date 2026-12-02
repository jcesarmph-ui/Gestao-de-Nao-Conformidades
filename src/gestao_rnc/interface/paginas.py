"""Páginas do menu lateral com listas: RNCs (com pesquisa e "+ NOVA RNC"), Ações corretivas
(fase 0.4), Lições aprendidas (fase 0.5) e Lixeira (RNCs, ações e lições).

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
from gestao_rnc.interface.janela_acao import JanelaAcao
from gestao_rnc.interface.janela_licao import JanelaLicao
from gestao_rnc.interface.janela_rnc import JanelaRnc
from gestao_rnc.interface.tema_icones import lupa, por_icone
from gestao_rnc.regras.acao_corretiva import AcaoCorretiva, situacao, verificar_eficacia_em
from gestao_rnc.regras.acao_corretiva import numero_por_extenso as numero_ac
from gestao_rnc.regras.codigos import defeito_por_extenso
from gestao_rnc.regras.licao import Licao
from gestao_rnc.regras.padronizacao import chave
from gestao_rnc.regras.rnc import Rnc, kg_para_tela

COLUNAS = ["Nº", "Chegada", "Cliente / fornecedor", "Lote MG", "Quantidade (kg)", "Defeito",
           "Origem", "Detectado por", "Disposição", "Ação corretiva"]
COLUNA_KG = 4


def _linha(rnc: Rnc, acoes: str = "") -> list[str]:
    """Textos da linha da lista de RNCs."""
    return [rnc.numero, f"{rnc.chegada:%d/%m/%Y %H:%M}", rnc.cliente, rnc.lote,
            kg_para_tela(rnc.quantidade_kg), defeito_por_extenso(rnc.defeito),
            rnc.origem or "", rnc.detectado_por or "", rnc.disposicao or "", acoes]


def _texto_da_pesquisa(rnc: Rnc, acoes: str = "") -> str:
    """Tudo o que a pesquisa encontra: a linha, mais NF, OF e produto."""
    return " ".join(_linha(rnc, acoes) + [rnc.nf, rnc.of, rnc.produto])


class PaginaRncs(QWidget):
    """Lista das RNCs, da mais nova para a mais antiga."""

    mudou = Signal()  # gravou algo: o painel e a Lixeira se atualizam

    def __init__(self, repo: Repositorio, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.pode_editar = True
        self.rncs: list[Rnc] = []
        self.acoes: dict[int, str] = {}
        self.ultima_ficha: JanelaRnc | None = None
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(0, 14, 0, 0)
        topo = QHBoxLayout()
        self.pesquisa = QLineEdit(
            placeholderText="Pesquisar nº, cliente, lote, NF, OF, defeito, RRDM, AC")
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
        self.acoes = {rnc_id: ", ".join(numero_ac(n) for _i, n in lista)
                      for rnc_id, lista in self.repo.acoes_da_rnc().items()}
        self.preencher()

    def visiveis(self) -> list[Rnc]:
        procurado = chave(self.pesquisa.text())
        if not procurado:
            return self.rncs
        return [r for r in self.rncs
                if procurado in chave(_texto_da_pesquisa(r, self.acoes.get(r.id, "")))]

    def preencher(self) -> None:
        visiveis = self.visiveis()
        self.tabela.setRowCount(len(visiveis))
        for numero, rnc in enumerate(visiveis):
            for coluna, texto in enumerate(_linha(rnc, self.acoes.get(rnc.id, ""))):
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


COLUNAS_ACOES = ["Nº", "Aberta em", "Título", "RNCs", "Cliente(s)", "Situação",
                 "Verificar eficácia em"]


class PaginaAcoes(QWidget):
    """Lista das ações corretivas (8D), da mais nova para a mais antiga (fase 0.4)."""

    mudou = Signal()

    def __init__(self, repo: Repositorio, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.pode_editar = True
        self.acoes: list[AcaoCorretiva] = []
        self.rncs: dict[int, Rnc] = {}
        self.ultima_ficha: JanelaAcao | None = None
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(0, 14, 0, 0)
        topo = QHBoxLayout()
        self.pesquisa = QLineEdit(placeholderText="Pesquisar nº, título, RNC, cliente, situação")
        self.pesquisa.setMinimumWidth(420)
        lupa(self.pesquisa, CORES["dica"])
        self.pesquisa.textChanged.connect(self.preencher)
        topo.addWidget(self.pesquisa)
        self.contagem = QLabel(objectName="dica")
        topo.addWidget(self.contagem)
        topo.addStretch(1)
        self.botao_nova = QPushButton("NOVA AÇÃO CORRETIVA", objectName="principal")
        self.botao_nova.setStyleSheet("font-size: 15pt; padding: 10px 26px;")
        por_icone(self.botao_nova, "add", "#ffffff")
        self.botao_nova.clicked.connect(lambda: self.abrir(None))
        topo.addWidget(self.botao_nova)
        coluna.addLayout(topo)
        coluna.addWidget(QLabel(
            "Ação corretiva = descobrir a causa raiz de um problema e agir para ele não voltar. "
            "O normal é abrir pela própria RNC (botão \"Abrir ação corretiva\").",
            objectName="dica", wordWrap=True))
        self.tabela = tabela_somente_leitura(COLUNAS_ACOES)
        self.tabela.cellClicked.connect(lambda linha, _c: self.abrir_linha(linha))
        coluna.addWidget(self.tabela, 1)
        self.vazio = QLabel("Nenhuma ação corretiva ainda.", objectName="dica",
                            alignment=Qt.AlignCenter)
        coluna.addWidget(self.vazio)
        self.atualizar()

    @staticmethod
    def _linha(acao: AcaoCorretiva, rncs: dict[int, Rnc]) -> list[str]:
        ligadas = [rncs[i] for i in acao.rnc_ids if i in rncs]
        clientes = list(dict.fromkeys(r.cliente for r in ligadas))
        verificar = verificar_eficacia_em(acao)
        return [numero_ac(acao.numero),
                f"{acao.aberta_em:%d/%m/%Y}" if acao.aberta_em else "", acao.titulo,
                ", ".join(r.numero for r in ligadas), ", ".join(clientes), situacao(acao),
                f"{verificar:%d/%m/%Y}" if verificar and not acao.encerrada_em else ""]

    def atualizar(self) -> None:
        self.acoes = self.repo.listar_acoes()
        self.rncs = {r.id: r for r in self.repo.listar_rncs() + self.repo.listar_rncs(True)}
        self.preencher()

    def visiveis(self) -> list[AcaoCorretiva]:
        procurado = chave(self.pesquisa.text())
        if not procurado:
            return self.acoes
        return [a for a in self.acoes
                if procurado in chave(" ".join(self._linha(a, self.rncs)))]

    def preencher(self) -> None:
        visiveis = self.visiveis()
        self.tabela.setRowCount(len(visiveis))
        for numero, acao in enumerate(visiveis):
            for coluna, texto in enumerate(self._linha(acao, self.rncs)):
                self.tabela.setItem(numero, coluna, celula(texto, acao.id))
        total = len(self.acoes)
        self.contagem.setText(f"{len(visiveis)} de {total}" if len(visiveis) != total
                              else f"{total} " + ("ação" if total == 1 else "ações"))
        self.vazio.setVisible(total == 0)
        self.tabela.setVisible(total > 0)

    def definir_modo(self, pode_editar: bool) -> None:
        self.pode_editar = pode_editar
        self.botao_nova.setVisible(pode_editar)

    def abrir_linha(self, linha: int) -> None:
        item = self.tabela.item(linha, 0)
        if item is not None:
            self.abrir(self.repo.obter_acao(item.data(Qt.UserRole)))

    def abrir(self, acao: AcaoCorretiva | None) -> None:
        ficha = JanelaAcao(self.repo, acao, pode_editar=self.pode_editar, parent=self)
        self.ultima_ficha = ficha
        if ficha.exec():
            self.atualizar()
            self.mudou.emit()


COLUNAS_LICOES = ["Data", "Título", "Defeito", "O que aprendemos", "Ação corretiva"]


class PaginaLicoes(QWidget):
    """Lições aprendidas, das mais novas para as mais antigas (fase 0.5)."""

    mudou = Signal()

    def __init__(self, repo: Repositorio, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.pode_editar = True
        self.licoes: list[Licao] = []
        self.numeros_acao: dict[int, str] = {}
        self.ultima_ficha: JanelaLicao | None = None
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(0, 14, 0, 0)
        topo = QHBoxLayout()
        self.pesquisa = QLineEdit(placeholderText="Pesquisar título, defeito, texto, AC")
        self.pesquisa.setMinimumWidth(420)
        lupa(self.pesquisa, CORES["dica"])
        self.pesquisa.textChanged.connect(self.preencher)
        topo.addWidget(self.pesquisa)
        self.contagem = QLabel(objectName="dica")
        topo.addWidget(self.contagem)
        topo.addStretch(1)
        self.botao_nova = QPushButton("NOVA LIÇÃO", objectName="principal")
        self.botao_nova.setStyleSheet("font-size: 15pt; padding: 10px 26px;")
        por_icone(self.botao_nova, "add", "#ffffff")
        self.botao_nova.clicked.connect(lambda: self.abrir(None))
        topo.addWidget(self.botao_nova)
        coluna.addLayout(topo)
        coluna.addWidget(QLabel(
            "Lição aprendida = o que a empresa aprendeu com um problema, para não errar de novo. "
            "Ela aparece na RNC de quem lançar o mesmo defeito.", objectName="dica",
            wordWrap=True))
        self.tabela = tabela_somente_leitura(COLUNAS_LICOES)
        self.tabela.cellClicked.connect(lambda linha, _c: self.abrir_linha(linha))
        coluna.addWidget(self.tabela, 1)
        self.vazio = QLabel("Nenhuma lição aprendida ainda.", objectName="dica",
                            alignment=Qt.AlignCenter)
        coluna.addWidget(self.vazio)
        self.atualizar()

    def _linha(self, licao: Licao) -> list[str]:
        resumo = " ".join(licao.aprendizado.split())
        if len(resumo) > 75:
            resumo = resumo[:72] + "…"
        numero = self.numeros_acao.get(licao.acao_id)
        return [f"{licao.data:%d/%m/%Y}" if licao.data else "", licao.titulo,
                defeito_por_extenso(licao.defeito), resumo, numero_ac(numero) if numero else ""]

    def atualizar(self) -> None:
        self.licoes = self.repo.listar_licoes()
        self.numeros_acao = {a.id: a.numero for a in self.repo.listar_acoes()
                             + self.repo.listar_acoes(lixeira=True)}
        self.preencher()

    def visiveis(self) -> list[Licao]:
        procurado = chave(self.pesquisa.text())
        if not procurado:
            return self.licoes
        return [li for li in self.licoes if procurado in chave(" ".join(
            self._linha(li) + [li.aprendizado, li.o_que_aconteceu, li.causa, li.o_que_mudou]))]

    def preencher(self) -> None:
        visiveis = self.visiveis()
        self.tabela.setRowCount(len(visiveis))
        for numero, licao in enumerate(visiveis):
            for coluna, texto in enumerate(self._linha(licao)):
                self.tabela.setItem(numero, coluna, celula(texto, licao.id))
        total = len(self.licoes)
        self.contagem.setText(f"{len(visiveis)} de {total}" if len(visiveis) != total
                              else f"{total} " + ("lição" if total == 1 else "lições"))
        self.vazio.setVisible(total == 0)
        self.tabela.setVisible(total > 0)

    def definir_modo(self, pode_editar: bool) -> None:
        self.pode_editar = pode_editar
        self.botao_nova.setVisible(pode_editar)

    def abrir_linha(self, linha: int) -> None:
        item = self.tabela.item(linha, 0)
        if item is not None:
            self.abrir(self.repo.obter_licao(item.data(Qt.UserRole)))

    def abrir(self, licao: Licao | None) -> None:
        ficha = JanelaLicao(self.repo, licao, self.pode_editar, parent=self)
        self.ultima_ficha = ficha
        if ficha.exec():
            self.atualizar()
            self.mudou.emit()


class PaginaLixeira(QWidget):
    """RNCs e ações corretivas excluídas: restaurar ou apagar de vez (com confirmação)."""

    mudou = Signal()

    def __init__(self, repo: Repositorio, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(0, 14, 0, 0)
        coluna.addWidget(QLabel("O que foi excluído fica aqui. Restaurar devolve a RNC à lista; "
                                "excluir permanentemente apaga de vez.", objectName="dica"))
        self.tabela = tabela_somente_leitura(["Tipo", "Nº", "Cliente / título", "Defeito",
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
        linhas = [(("rnc", r.id), ["RNC", r.numero, r.cliente, defeito_por_extenso(r.defeito),
                                    r.excluida_em, r.excluida_por])
                  for r in self.repo.listar_rncs(lixeira=True)]
        linhas += [(("devolucao", d.id), ["Devolução (RRDM)", d.numero, d.cliente,
                                           defeito_por_extenso(d.motivo), d.excluida_em,
                                           d.excluida_por])
                   for d in self.repo.listar_devolucoes(lixeira=True)]
        linhas += [(("acao", a.id), ["Ação corretiva", numero_ac(a.numero), a.titulo, "",
                                      a.excluida_em, a.excluida_por])
                   for a in self.repo.listar_acoes(lixeira=True)]
        linhas += [(("licao", li.id), ["Lição aprendida", "", li.titulo,
                                        defeito_por_extenso(li.defeito), li.excluida_em,
                                        li.excluida_por])
                   for li in self.repo.listar_licoes(lixeira=True)]
        linhas.sort(key=lambda par: par[1][4], reverse=True)  # mais recentes primeiro
        self.tabela.setRowCount(len(linhas))
        for linha, (dado, textos) in enumerate(linhas):
            textos[4] = f"{textos[4]:%d/%m/%Y %H:%M}"
            textos[5] = textos[5] or ""
            for coluna, texto in enumerate(textos):
                self.tabela.setItem(linha, coluna, celula(texto, dado))
        self._ligar_botoes()

    def definir_modo(self, pode_editar: bool) -> None:
        self.botao_restaurar.setVisible(pode_editar)
        self.botao_apagar.setVisible(pode_editar)

    def _ligar_botoes(self) -> None:
        tem = self.tabela.rowCount() > 0
        self.botao_restaurar.setEnabled(tem)
        self.botao_apagar.setEnabled(tem)

    def _escolhida(self) -> tuple[tuple[str, int], str] | None:
        """((tipo, id), "RNC 128/26") da linha escolhida."""
        linha = self.tabela.currentRow()
        if linha < 0:
            self._mostrar_erro("Clique primeiro no item da lista.")
            return None
        item = self.tabela.item(linha, 0)
        numero = self.tabela.item(linha, 1).text()
        nomes = {"RNC": f"RNC {numero}", "Devolução (RRDM)": f"RRDM {numero}",
                 "Ação corretiva": f"ação {numero}"}
        titulo = self.tabela.item(linha, 2).text()
        return item.data(Qt.UserRole), nomes.get(item.text(), f"lição \"{titulo}\"")

    def _mostrar_erro(self, texto: str) -> None:
        self.erro.setText(f"✖ {texto}" if texto else "")
        self.erro.setVisible(bool(texto))

    def restaurar(self) -> None:
        escolhida = self._escolhida()
        if escolhida is None:
            return
        try:
            tipo, id_item = escolhida[0]
            {"rnc": self.repo.restaurar_rnc, "devolucao": self.repo.restaurar_devolucao,
             "acao": self.repo.restaurar_acao,
             "licao": self.repo.restaurar_licao}[tipo](id_item)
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
                f"Apagar de vez a {escolhida[1]}? Isto não tem volta.") != QMessageBox.Yes:
            return
        try:
            tipo, id_item = escolhida[0]
            {"rnc": self.repo.excluir_rnc_permanente,
             "devolucao": self.repo.excluir_devolucao_permanente,
             "acao": self.repo.excluir_acao_permanente,
             "licao": self.repo.excluir_licao_permanente}[tipo](id_item)
        except ErroDeValidacao as erro:
            self._mostrar_erro(" ".join(erro.mensagens))
            return
        self._mostrar_erro("")
        self.atualizar()
        self.mudou.emit()



class PaginaDevolucoesSimples(QWidget):
    """Lugar da lista de Devoluções na janela de widgets (a janela QML usa a lista própria)."""

    mudou = Signal()

    def __init__(self, repo: Repositorio, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.devolucoes: list = []
        self.atualizar()

    def atualizar(self) -> None:
        self.devolucoes = self.repo.listar_devolucoes()

    def definir_modo(self, pode_editar: bool) -> None:
        self.pode_editar = pode_editar
