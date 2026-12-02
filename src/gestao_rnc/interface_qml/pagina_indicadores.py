"""Página Indicadores em QML (fase 0.7): mesmo conteúdo da página antiga (fase 0.6).

Período em pílulas, quatro cartões, Pareto dos defeitos (barras + linha da % acumulada e a
marca dos 80%), RNCs por mês e os três rankings. Os números vêm das mesmas regras
(`regras/indicadores.py`); o botão exporta os CSV para o Power BI (`dados/exportar.py`).
"""

import datetime
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QColor
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QFileDialog

from gestao_rnc.dados.exportar import exportar_power_bi
from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.pagina_indicadores import MAX_LINHAS_RANKING, juntar_demais
from gestao_rnc.regras import indicadores as ind
from gestao_rnc.regras.rnc import kg_para_tela

PASTA_QML = Path(__file__).parent / "qml"
PERIODO_PADRAO = 2   # últimos 12 meses

DICAS = {
    "RNCs": "Registros de não conformidade que chegaram no período",
    "Quantidade envolvida": "Soma do peso das RNCs do período (kg)",
    "Escape": "Escape = o CLIENTE achou o problema (escapou da MG). Quanto menor, melhor: "
              "a inspeção interna pegou antes",
    "Defeito que mais aparece": "O primeiro do Pareto: por onde começar",
    "Devoluções": "Devoluções de material (RRDM) recebidas no período",
    "Quantidade devolvida": "Soma do peso devolvido no período (kg)",
    "Clientes": "Quantos clientes / fornecedores diferentes devolveram material",
    "Motivo que mais aparece": "O primeiro do Pareto: por onde começar",
}


TIPOS = ("RNCP", "RRDM")
# O que muda no texto conforme o registro escolhido (RNC de produto × devolução).
TEXTOS = (
    {"registro": "RNCs", "pareto": "Pareto dos defeitos", "vazio_pareto":
     "Nenhuma RNC com defeito no período.", "mes": "RNCs por mês (últimos 12 meses)",
     "vazio_mes": "Nenhuma RNC nos últimos 12 meses.", "mais": "Defeito que mais aparece",
     "dica_mes": "Para ver se as RNCs estão caindo depois das ações (o C do PDCA: checar)."},
    {"registro": "devoluções", "pareto": "Pareto dos motivos", "vazio_pareto":
     "Nenhuma devolução com motivo no período.", "mes": "Devoluções por mês (últimos 12 meses)",
     "vazio_mes": "Nenhuma devolução nos últimos 12 meses.", "mais": "Motivo que mais aparece",
     "dica_mes": "Para ver se as devoluções estão caindo (o C do PDCA: checar)."},
)


def _barras_para_qml(barras: list[ind.Barra], destacar: int) -> list[dict]:
    maior = max((b.quantidade for b in barras), default=0) or 1
    return [{"nome": b.nome, "quantidade": b.quantidade, "fracao": b.quantidade / maior,
             "acumulado": b.acumulado, "destaque": i < destacar}
            for i, b in enumerate(barras)]


class Indicadores(QObject):
    """O que a tela mostra (`indicadores` no QML)."""

    mudou = Signal()

    def __init__(self, pagina: "PaginaIndicadoresQml") -> None:
        super().__init__()
        self.pagina = pagina
        self._periodo = PERIODO_PADRAO
        self._tipo = 0   # 0 = RNCP, 1 = RRDM
        self._dados: dict = {"cartoes": [], "pareto": [], "meses": [], "rankings": [],
                             "contagem": ""}
        self._exportado = ""
        self._exportado_erro = False

    @Property("QVariantList", constant=True)
    def periodos(self) -> list[str]:
        return [nome for nome, _dias in ind.PERIODOS]

    @Property(int, notify=mudou)
    def periodo(self) -> int:
        return self._periodo

    @Property("QVariantList", constant=True)
    def tipos(self) -> list[str]:
        return list(TIPOS)

    @Property(int, notify=mudou)
    def tipo(self) -> int:
        return self._tipo

    @Property("QVariantMap", notify=mudou)
    def textos(self) -> dict:
        return TEXTOS[self._tipo]

    @Property("QVariantList", notify=mudou)
    def cartoes(self) -> list[dict]:
        return self._dados["cartoes"]

    @Property("QVariantList", notify=mudou)
    def pareto(self) -> list[dict]:
        return self._dados["pareto"]

    @Property("QVariantList", notify=mudou)
    def meses(self) -> list[dict]:
        return self._dados["meses"]

    @Property("QVariantList", notify=mudou)
    def rankings(self) -> list[dict]:
        return self._dados["rankings"]

    @Property(str, notify=mudou)
    def contagem(self) -> str:
        return self._dados["contagem"]

    @Property(str, notify=mudou)
    def exportado(self) -> str:
        return self._exportado

    @Property(bool, notify=mudou)
    def exportadoErro(self) -> bool:  # noqa: N802
        return self._exportado_erro

    @Slot(int)
    def escolherPeriodo(self, numero: int) -> None:  # noqa: N802
        self._periodo = numero
        self.preencher()

    @Slot(int)
    def escolherTipo(self, numero: int) -> None:  # noqa: N802
        self._tipo = numero
        self.preencher()

    @Slot()
    def exportar(self) -> None:
        self.pagina.exportar()

    def avisar_exportacao(self, texto: str, erro: bool) -> None:
        self._exportado, self._exportado_erro = texto, erro
        self.mudou.emit()

    def preencher(self) -> None:
        devolucao = self._tipo == 1
        textos = TEXTOS[self._tipo]
        todas = self.pagina.todas_devolucoes if devolucao else self.pagina.todas
        hoje = self.pagina.hoje or datetime.date.today()
        rncs = ind.do_periodo(todas, ind.PERIODOS[self._periodo][1], hoje)
        resumo = ind.resumo(rncs)
        com_defeito = [r for r in rncs if r.defeito]
        pareto = ind.pareto_defeitos(com_defeito)
        if pareto:
            primeiro = pareto[0]
            defeito = (f"{primeiro.porcento:.0f}%",
                       f"{primeiro.nome} ({primeiro.quantidade} {textos['registro']})")
        else:
            defeito = ("—", "")
        if resumo.sem_defeito:
            defeito = (defeito[0], (defeito[1] + " — " if defeito[1] else "")
                       + f"{resumo.sem_defeito} sem {'motivo' if devolucao else 'defeito'} "
                       "escolhido")
        if devolucao:
            clientes = len({r.cliente for r in rncs if r.cliente})
            valores = {
                "Devoluções": (str(resumo.total), ""),
                "Quantidade devolvida": (kg_para_tela(resumo.kg) or "0", "kg"),
                "Clientes": (str(clientes), "diferentes" if resumo.total else ""),
                "Motivo que mais aparece": defeito,
            }
        else:
            valores = {
                "RNCs": (str(resumo.total), ""),
                "Quantidade envolvida": (kg_para_tela(resumo.kg) or "0", "kg"),
                "Escape": (ind.porcento_para_tela(resumo.escape_porcento),
                           f"{resumo.escape} achadas pelo cliente" if resumo.total else ""),
                "Defeito que mais aparece": defeito,
            }
        barras = juntar_demais(pareto)
        vitais = min(len(ind.poucos_que_mais_pesam(pareto)), len(barras))
        meses = ind.por_mes(todas, hoje)
        maior_mes = max((n for _m, n in meses), default=0) or 1
        rankings = []
        for titulo, primeira, lista in (
                ("Por origem", "Origem", ind.por_origem(rncs)),
                ("Por família de " + ("motivo" if devolucao else "defeito"), "Família",
             ind.pareto_familias(com_defeito)),
                ("Por cliente / fornecedor", "Cliente / fornecedor", ind.por_cliente(rncs))):
            rankings.append({"titulo": titulo, "primeira": primeira, "linhas": [
                {"nome": b.nome, "quantidade": str(b.quantidade),
                 "porcento": f"{b.porcento:.0f}%", "kg": kg_para_tela(b.kg)}
                for b in lista[:MAX_LINHAS_RANKING]]})
        self._dados = {
            "cartoes": [{"nome": nome, "valor": v, "detalhe": d, "dica": DICAS[nome]}
                        for nome, (v, d) in valores.items()],
            "pareto": _barras_para_qml(barras, vitais),
            "meses": [{"nome": m, "quantidade": n, "fracao": n / maior_mes, "destaque": True,
                       "acumulado": 0} for m, n in meses],
            "rankings": rankings,
            "contagem": f"{resumo.total} de {len(todas)} {textos['registro']}",
        }
        self.mudou.emit()


class PaginaIndicadoresQml(QQuickWidget):
    """A janela usa: mudou, atualizar e definir_modo (igual à página antiga)."""

    mudou = Signal()   # não grava nada; existe para seguir o jeito das outras páginas

    def __init__(self, repo: Repositorio, ponte, hoje: datetime.date | None = None) -> None:
        super().__init__()
        self.repo = repo
        self.hoje = hoje
        self.todas: list = []
        self.todas_devolucoes: list = []
        self.pasta_exportada: Path | None = None
        self.indicadores = Indicadores(self)
        self.setResizeMode(QQuickWidget.SizeRootObjectToView)
        self.rootContext().setContextProperty("ponte", ponte)
        self.rootContext().setContextProperty("indicadores", self.indicadores)
        self.setClearColor(QColor(ponte.cores["fundo"]))
        self.atualizar()
        self.setSource(QUrl.fromLocalFile(str(PASTA_QML / "PaginaIndicadores.qml")))
        if self.status() == QQuickWidget.Error:
            raise RuntimeError(f"Erro no PaginaIndicadores.qml: {self.errors()}")
        self.setMinimumHeight(760)

    def atualizar(self) -> None:
        self.todas = self.repo.listar_rncs()
        self.todas_devolucoes = self.repo.listar_devolucoes()
        self.indicadores.preencher()

    def definir_modo(self, pode_editar: bool) -> None:
        """Exportar não muda o banco: vale também no modo consulta."""

    def exportar(self, pasta: Path | None = None) -> None:
        if pasta is None:
            escolhida = QFileDialog.getExistingDirectory(
                self, "Pasta para os arquivos do Power BI", str(self.pasta_exportada or ""))
            if not escolhida:
                return
            pasta = Path(escolhida)
        try:
            exportar_power_bi(self.repo, pasta)
        except OSError as erro:
            self.indicadores.avisar_exportacao(f"Não deu para gravar em {pasta}: {erro}", True)
            return
        self.pasta_exportada = pasta
        self.indicadores.avisar_exportacao(
            f"Exportado em {pasta}: rncs.csv, devolucoes.csv, acoes_corretivas.csv e "
            "acao_rnc.csv. No Power BI: Obter dados → Texto/CSV. Exportar de novo substitui os "
            "arquivos e o Power BI atualiza com o botão Atualizar.", False)
