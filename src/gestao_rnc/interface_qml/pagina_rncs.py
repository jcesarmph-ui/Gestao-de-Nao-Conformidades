"""Páginas de lista em QML (fase 0.7): RNCs, Devoluções, Ações corretivas e Lições aprendidas.

São iguais na forma (pesquisa, contagem, botão NOVO, linhas clicáveis), então usam a
mesma tela (`qml/PaginaLista.qml`) e a mesma base (`PaginaListaQml`); cada uma diz só quais
colunas mostra, o que a pesquisa encontra e o que abrir. Mesmo comportamento das listas
antigas (`interface/paginas.py`): pesquisa sem ligar para maiúsculas/acentos; a linha inteira
é clicável e sempre abre; no modo consulta o botão NOVO some.
"""

from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QColor
from PySide6.QtQuickWidgets import QQuickWidget

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.paginas import _texto_da_pesquisa
from gestao_rnc.regras.acao_corretiva import AcaoCorretiva, situacao, verificar_eficacia_em
from gestao_rnc.regras.acao_corretiva import numero_por_extenso as numero_ac
from gestao_rnc.regras.codigos import defeito_por_extenso
from gestao_rnc.regras.devolucao import Devolucao
from gestao_rnc.regras.devolucao import numero_por_extenso as numero_rrdm
from gestao_rnc.regras.licao import AJUDA as AJUDA_LICAO
from gestao_rnc.regras.licao import Licao
from gestao_rnc.regras.padronizacao import chave
from gestao_rnc.regras.rnc import Rnc, kg_para_tela, pendencias

PASTA_QML = Path(__file__).parent / "qml"


def _coluna(titulo: str, campo: str, peso: float, **extra) -> dict:
    return {"titulo": titulo, "chave": campo, "peso": peso, **extra}


class Lista(QObject):
    """O que a tela de lista mostra (`lista` no QML)."""

    mudou = Signal()
    modoMudou = Signal()  # noqa: N815

    def __init__(self, pagina: "PaginaListaQml") -> None:
        super().__init__()
        self.pagina = pagina
        self._procurado = ""
        self._linhas: list[dict] = []
        self._pode_editar = True

    @Property("QVariantList", constant=True)
    def colunas(self) -> list[dict]:
        return self.pagina.COLUNAS

    @Property(str, constant=True)
    def textoPesquisa(self) -> str:  # noqa: N802
        return self.pagina.PESQUISA

    @Property(str, constant=True)
    def botaoNovo(self) -> str:  # noqa: N802
        return self.pagina.BOTAO_NOVO

    @Property(str, constant=True)
    def dica(self) -> str:
        return self.pagina.DICA

    @Property(str, constant=True)
    def textoVazio(self) -> str:  # noqa: N802
        return self.pagina.VAZIO

    @Property("QVariantList", notify=mudou)
    def linhas(self) -> list[dict]:
        return self._linhas

    @Property(str, notify=mudou)
    def contagem(self) -> str:
        total, vistas = len(self.pagina.itens), len(self._linhas)
        if vistas != total:
            return f"{vistas} de {total}"
        um, varios = self.pagina.NOMES
        return f"{total} " + (um if total == 1 else varios)

    @Property(bool, notify=mudou)
    def vazia(self) -> bool:
        return not self.pagina.itens

    @Property(bool, notify=modoMudou)
    def podeEditar(self) -> bool:  # noqa: N802
        return self._pode_editar

    @Slot(str)
    def pesquisar(self, texto: str) -> None:
        self._procurado = texto
        self.preencher()

    @Slot(int)
    def abrir(self, id_item: int) -> None:
        self.pagina.abrir(self.pagina.obter(id_item) if id_item else None)

    def definir_modo(self, pode_editar: bool) -> None:
        self._pode_editar = pode_editar
        self.modoMudou.emit()

    def preencher(self) -> None:
        procurado = chave(self._procurado)
        self._linhas = []
        for item in self.pagina.itens:
            linha = self.pagina.linha(item)
            if procurado and procurado not in chave(self.pagina.texto_da_pesquisa(item, linha)):
                continue
            self._linhas.append({"id": item.id, **linha})
        self.mudou.emit()


class PaginaListaQml(QQuickWidget):
    """Base das listas; a janela usa: mudou, atualizar, definir_modo, abrir e ao_abrir."""

    mudou = Signal()
    COLUNAS: list[dict] = []
    PESQUISA = BOTAO_NOVO = DICA = VAZIO = ""
    NOMES = ("item", "itens")

    def __init__(self, repo: Repositorio, ponte) -> None:
        super().__init__()
        self.repo = repo
        self.pode_editar = True
        self.itens: list = []
        self.ao_abrir = None   # a janela abre a ficha como página (mesma janela)
        self.lista = Lista(self)
        self.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.rootContext().setContextProperty("ponte", ponte)
        self.rootContext().setContextProperty("lista", self.lista)
        self.setClearColor(QColor(ponte.cores["fundo"]))
        self.atualizar()
        self.setSource(QUrl.fromLocalFile(str(PASTA_QML / "PaginaLista.qml")))
        if self.status() == QQuickWidget.Error:
            raise RuntimeError(f"Erro no PaginaLista.qml: {self.errors()}")
        self.setMinimumHeight(700)

    # O que cada lista diz:
    def carregar(self) -> list:
        raise NotImplementedError

    def linha(self, item) -> dict:
        raise NotImplementedError

    def texto_da_pesquisa(self, item, linha: dict) -> str:
        return " ".join(str(v) for v in linha.values())

    def obter(self, id_item: int):
        raise NotImplementedError

    # Comum:
    def atualizar(self) -> None:
        self.itens = self.carregar()
        self.lista.preencher()

    def definir_modo(self, pode_editar: bool) -> None:
        self.pode_editar = pode_editar
        self.lista.definir_modo(pode_editar)

    def abrir(self, item) -> None:
        if self.ao_abrir is not None:
            self.ao_abrir(item)


class PaginaRncsQml(PaginaListaQml):
    COLUNAS = [
        _coluna("Nº", "numero", 0.6, negrito=True),
        _coluna("Chegada", "chegada", 1.15),
        _coluna("Cliente / fornecedor", "cliente", 1.6),
        _coluna("Lote MG", "lote", 0.7),
        _coluna("Quantidade (kg)", "kg", 1.15, direita=True),
        _coluna("Defeito", "defeito", 1.75),
        _coluna("Origem", "origem", 1.2),
        _coluna("Detectado por", "detectado", 1.05),
        _coluna("Disposição", "disposicao", 1.15),
        _coluna("Ação corretiva", "acao", 0.95, etiqueta="info"),
    ]
    PESQUISA = "Pesquisar nº, cliente, lote, NF, OF, defeito, AC"
    BOTAO_NOVO = "NOVA RNC"
    VAZIO = "Nenhuma RNC ainda. Clique em NOVA RNC para lançar a primeira."
    NOMES = ("RNC", "RNCs")

    @property
    def rncs(self) -> list[Rnc]:
        """A janela antiga lê `pagina_rncs.rncs` para o painel."""
        return self.itens

    def carregar(self) -> list[Rnc]:
        self.acoes = {rnc_id: ", ".join(numero_ac(n) for _i, n in lista)
                      for rnc_id, lista in self.repo.acoes_da_rnc().items()}
        return self.repo.listar_rncs()

    def linha(self, r: Rnc) -> dict:
        return {"numero": r.numero, "chegada": f"{r.chegada:%d/%m/%Y %H:%M}",
                "cliente": r.cliente, "lote": r.lote, "kg": kg_para_tela(r.quantidade_kg),
                "defeito": defeito_por_extenso(r.defeito), "origem": r.origem or "",
                "detectado": r.detectado_por or "", "disposicao": r.disposicao or "",
                "acao": self.acoes.get(r.id, ""), "falta": bool(pendencias(r))}

    def texto_da_pesquisa(self, r: Rnc, linha: dict) -> str:
        return _texto_da_pesquisa(r, self.acoes.get(r.id, ""))

    def obter(self, id_item: int) -> Rnc | None:
        return self.repo.obter_rnc(id_item)


class PaginaAcoesQml(PaginaListaQml):
    COLUNAS = [
        _coluna("Nº", "numero", 0.8, negrito=True),
        _coluna("Aberta em", "aberta", 0.8),
        _coluna("Título", "titulo", 2.4),
        _coluna("RNCs", "rncs", 1.1),
        _coluna("Cliente(s)", "clientes", 1.6),
        _coluna("Situação", "situacao", 1.4, etiqueta="info"),
        _coluna("Verificar eficácia em", "verificar", 1.0),
    ]
    PESQUISA = "Pesquisar nº, título, RNC, cliente, situação"
    BOTAO_NOVO = "NOVA AÇÃO CORRETIVA"
    DICA = ("Ação corretiva = descobrir a causa raiz de um problema e agir para ele não voltar. "
            "O normal é abrir pela própria RNC (botão \"Abrir ação corretiva\").")
    VAZIO = "Nenhuma ação corretiva ainda."
    NOMES = ("ação", "ações")

    @property
    def acoes(self) -> list[AcaoCorretiva]:
        """A janela antiga lê `pagina_acoes.acoes` para o painel."""
        return self.itens

    def carregar(self) -> list[AcaoCorretiva]:
        self.rncs = {r.id: r for r in self.repo.listar_rncs() + self.repo.listar_rncs(True)}
        return self.repo.listar_acoes()

    def linha(self, a: AcaoCorretiva) -> dict:
        ligadas = [self.rncs[i] for i in a.rnc_ids if i in self.rncs]
        verificar = verificar_eficacia_em(a)
        return {"numero": numero_ac(a.numero),
                "aberta": f"{a.aberta_em:%d/%m/%Y}" if a.aberta_em else "", "titulo": a.titulo,
                "rncs": ", ".join(r.numero for r in ligadas),
                "clientes": ", ".join(dict.fromkeys(r.cliente for r in ligadas)),
                "situacao": situacao(a),
                "verificar": f"{verificar:%d/%m/%Y}" if verificar and not a.encerrada_em else ""}

    def obter(self, id_item: int) -> AcaoCorretiva | None:
        return self.repo.obter_acao(id_item)


class PaginaLicoesQml(PaginaListaQml):
    COLUNAS = [
        _coluna("Data", "data", 0.7),
        _coluna("Título", "titulo", 2.2, negrito=True),
        _coluna("Defeito", "defeito", 1.4),
        _coluna("O que aprendemos", "aprendizado", 3.2),
        _coluna("Ação corretiva", "acao", 0.9, etiqueta="info"),
    ]
    PESQUISA = "Pesquisar título, defeito, texto, AC"
    BOTAO_NOVO = "NOVA LIÇÃO"
    DICA = AJUDA_LICAO
    VAZIO = "Nenhuma lição aprendida ainda."
    NOMES = ("lição", "lições")

    @property
    def licoes(self) -> list[Licao]:
        return self.itens

    def carregar(self) -> list[Licao]:
        self.numeros_acao = {a.id: a.numero for a in self.repo.listar_acoes()
                             + self.repo.listar_acoes(lixeira=True)}
        return self.repo.listar_licoes()

    def linha(self, li: Licao) -> dict:
        numero = self.numeros_acao.get(li.acao_id)
        return {"data": f"{li.data:%d/%m/%Y}" if li.data else "", "titulo": li.titulo,
                "defeito": defeito_por_extenso(li.defeito),
                "aprendizado": " ".join(li.aprendizado.split()),
                "acao": numero_ac(numero) if numero else ""}

    def texto_da_pesquisa(self, li: Licao, linha: dict) -> str:
        return " ".join([*linha.values(), li.o_que_aconteceu, li.causa, li.o_que_mudou])

    def obter(self, id_item: int) -> Licao | None:
        return self.repo.obter_licao(id_item)


class PaginaDevolucoesQml(PaginaListaQml):
    COLUNAS = [
        _coluna("Nº", "numero", 0.8, negrito=True),
        _coluna("Recebida em", "recebida", 0.9),
        _coluna("Cliente / fornecedor", "cliente", 1.8),
        _coluna("Lote MG", "lote", 0.8),
        _coluna("Quantidade (kg)", "kg", 1.1, direita=True),
        _coluna("Motivo", "motivo", 2.0),
        _coluna("Origem", "origem", 1.2),
        _coluna("Disposição da diretoria", "diretoria", 1.6),
    ]
    PESQUISA = "Pesquisar nº, cliente, lote, NF, produto, motivo"
    BOTAO_NOVO = "NOVA RRDM"
    DICA = ("RRDM = Registro de Recebimento de Devolução de Materiais. É um registro à parte da "
            "RNC (RNCP), com numeração própria.")
    VAZIO = "Nenhuma devolução ainda. Clique em NOVA RRDM para lançar a primeira."
    NOMES = ("devolução", "devoluções")

    @property
    def devolucoes(self) -> list[Devolucao]:
        return self.itens

    def carregar(self) -> list[Devolucao]:
        return self.repo.listar_devolucoes()

    def linha(self, d: Devolucao) -> dict:
        return {"numero": numero_rrdm(d.numero),
                "recebida": f"{d.recebida_em:%d/%m/%Y}" if d.recebida_em else "",
                "cliente": d.cliente, "lote": d.lote, "kg": kg_para_tela(d.quantidade_kg),
                "motivo": defeito_por_extenso(d.motivo), "origem": d.origem or "",
                "diretoria": " ".join(d.disposicao_diretoria.split())}

    def texto_da_pesquisa(self, d: Devolucao, linha: dict) -> str:
        return " ".join([*linha.values(), d.nf_cliente, d.produto, d.descricao])

    def obter(self, id_item: int) -> Devolucao | None:
        return self.repo.obter_devolucao(id_item)
