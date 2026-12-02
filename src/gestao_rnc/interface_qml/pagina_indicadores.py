"""Página Indicadores em QML (fase 0.7): mesmo conteúdo da página antiga (fase 0.6).

Período em pílulas, quatro cartões, Pareto dos defeitos (barras + linha da % acumulada e a
marca dos 80%), RNCs por mês e os três rankings. Os números vêm das mesmas regras
(`regras/indicadores.py`); o botão exporta os CSV para o Power BI (`dados/exportar.py`).
"""

import datetime
import os
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QColor
from PySide6.QtQuickWidgets import QQuickWidget
from PySide6.QtWidgets import QFileDialog

from gestao_rnc.dados.exportar import exportar_power_bi
from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.pagina_indicadores import MAX_LINHAS_RANKING, juntar_demais
from gestao_rnc.regras import indicadores as ind
from gestao_rnc.regras.acao_corretiva import numero_por_extenso as numero_ac
from gestao_rnc.regras.codigos import DEFEITOS, defeito_por_extenso
from gestao_rnc.regras.devolucao import avisos as avisos_rrdm
from gestao_rnc.regras.rnc import kg_para_tela, pendencias

PASTA_QML = Path(__file__).parent / "qml"
PERIODO_PADRAO = 2   # últimos 12 meses
MAX_REGISTROS = 60   # linhas mostradas na lista de baixo (o resto some com o filtro/período)

DICAS = {
    "RNCs": "Registros de não conformidade que chegaram no período",
    "Quantidade envolvida": "Soma do peso das RNCs do período (kg)",
    "Escape": "Escape = o CLIENTE achou o problema (escapou da MG). Quanto menor, melhor: "
              "a inspeção interna pegou antes",
    "Defeito que mais aparece": "O primeiro do Pareto: por onde começar",
    "RRDMs": "Devoluções de material (RRDM) recebidas no período",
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
    {"registro": "RRDMs", "pareto": "Pareto dos motivos", "vazio_pareto":
     "Nenhuma RRDM com motivo no período.", "mes": "RRDMs por mês (últimos 12 meses)",
     "vazio_mes": "Nenhuma RRDM nos últimos 12 meses.", "mais": "Motivo que mais aparece",
     "dica_mes": "Para ver se as RRDMs estão caindo (o C do PDCA: checar)."},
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
                             "contagem": "", "registros": [], "mais": ""}
        self._filtro = ""          # código do defeito/motivo escolhido no Pareto ("" = todos)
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

    @Property("QVariantList", notify=mudou)
    def registros(self) -> list[dict]:
        return self._dados["registros"]

    @Property(str, notify=mudou)
    def maisRegistros(self) -> str:  # noqa: N802
        return self._dados["mais"]

    @Property(str, notify=mudou)
    def tituloRegistros(self) -> str:  # noqa: N802
        return f"{TEXTOS[self._tipo]['registro']} do período"

    @Property(str, notify=mudou)
    def filtro(self) -> str:
        """Nome do defeito/motivo escolhido no Pareto (vazio = sem filtro)."""
        return defeito_por_extenso(self._filtro) if self._filtro else ""

    @Slot(int)
    def escolherPeriodo(self, numero: int) -> None:  # noqa: N802
        self._periodo = numero
        self.preencher()

    @Slot(int)
    def escolherTipo(self, numero: int) -> None:  # noqa: N802
        self._tipo = numero
        self._filtro = ""
        self.preencher()

    @Slot(str)
    def filtrar(self, nome: str) -> None:
        """Clique numa barra do Pareto ("SUP-01 Oxidação") ou no ✕ do filtro ("")."""
        codigo = nome.split(" ", 1)[0] if nome else ""
        self._filtro = "" if codigo == self._filtro or not self.pagina.codigo_valido(codigo) \
            else codigo
        self.preencher()

    @Slot(int)
    def abrirRegistro(self, id_registro: int) -> None:  # noqa: N802
        self.pagina.abrir_registro(self._tipo, id_registro)

    @Slot()
    def exportar(self) -> None:
        """Botão do Painel: grava os dados de agora e abre o painel do Power BI."""
        self.pagina.abrir_no_power_bi()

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
                "RRDMs": (str(resumo.total), ""),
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
        no_filtro = [r for r in rncs if not self._filtro or r.defeito == self._filtro]
        self._dados = {
            "registros": [self.pagina.linha_do_registro(r, devolucao)
                          for r in no_filtro[:MAX_REGISTROS]],
            "mais": (f"Mostrando {MAX_REGISTROS} de {len(no_filtro)}: use o período ou o Pareto "
                     "para ver os outros." if len(no_filtro) > MAX_REGISTROS else ""),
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
        self.acoes: dict = {}
        self.pasta_power_bi = ponte.pasta_dados / "powerbi"   # CSV + o painel (.pbix)
        self.abrir_arquivo = os.startfile                     # nos testes é trocado
        self.ao_abrir_rnc = None    # a janela abre a ficha como página (mesma janela)
        self.ao_abrir_rrdm = None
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
        self.acoes = {rnc_id: ", ".join(numero_ac(n) for _i, n in lista)
                      for rnc_id, lista in self.repo.acoes_da_rnc().items()}
        self.indicadores.preencher()

    @staticmethod
    def codigo_valido(codigo: str) -> bool:
        return any(c == codigo for c, _n in DEFEITOS)

    def linha_do_registro(self, r, devolucao: bool) -> dict:
        """Uma linha da lista de registros do período."""
        if devolucao:
            faltam = any(a.startswith("Falta preencher") for a in avisos_rrdm(r))
            etiqueta, cor = ("Falta preencher", "aviso") if faltam else ("Completa", "certo")
            return {"id": r.id, "numero": r.numero, "data": f"{r.chegada:%d/%m/%Y}"
                    if r.chegada else "", "cliente": r.cliente,
                    "defeito": defeito_por_extenso(r.motivo), "origem": r.motivo_tipo or "",
                    "etiqueta": etiqueta, "cor": cor}
        acao = self.acoes.get(r.id)
        if acao:
            etiqueta, cor = acao, "info"
        elif pendencias(r):
            etiqueta, cor = "Falta preencher", "aviso"
        else:
            etiqueta, cor = "Completa", "certo"
        return {"id": r.id, "numero": r.numero, "data": f"{r.chegada:%d/%m/%Y}",
                "cliente": r.cliente, "defeito": defeito_por_extenso(r.defeito),
                "origem": r.origem or "", "etiqueta": etiqueta, "cor": cor}

    def abrir_registro(self, tipo: int, id_registro: int) -> None:
        """Clique numa linha: abre a ficha da RNC (tipo 0) ou da RRDM (tipo 1)."""
        if tipo == 1:
            item = self.repo.obter_devolucao(id_registro)
            chamar = self.ao_abrir_rrdm
        else:
            item = self.repo.obter_rnc(id_registro)
            chamar = self.ao_abrir_rnc
        if item is not None and chamar is not None:
            chamar(item)

    def definir_modo(self, pode_editar: bool) -> None:
        """Exportar não muda o banco: vale também no modo consulta."""

    def painel_pbix(self) -> Path | None:
        """O painel do Power BI (.pbix) que fica na pasta `powerbi` ao lado do banco."""
        arquivos = sorted(self.pasta_power_bi.glob("*.pbix")) if self.pasta_power_bi.is_dir() \
            else []
        return arquivos[0] if arquivos else None

    def abrir_no_power_bi(self) -> bool:
        """Um clique: grava os dados de agora na pasta `powerbi` e abre o painel do Power BI.

        O Power BI Desktop não atualiza sozinho ao abrir: se os números parecerem antigos, é só
        clicar em "Atualizar" (Página Inicial). Sem o painel (.pbix) na pasta, o programa abre a
        pasta no Windows para a pessoa colocar o arquivo lá.
        """
        if not self.exportar(self.pasta_power_bi, avisar=False):
            return False
        painel = self.painel_pbix()
        info = self.indicadores.avisar_exportacao
        try:
            if painel is None:
                self.abrir_arquivo(str(self.pasta_power_bi))
                info("Dados gravados na pasta do Power BI, que foi aberta. Coloque nela o "
                     f"arquivo do painel (.pbix): da próxima vez ele abre sozinho.\n"
                     f"{self.pasta_power_bi}", False)
            else:
                self.abrir_arquivo(str(painel))
                info(f"Dados de agora gravados e {painel.name} aberto no Power BI. Se os "
                     "números parecerem antigos, clique em Atualizar (Página Inicial).", False)
        except OSError as erro:
            info(f"Os dados foram gravados, mas não deu para abrir o Power BI: {erro}. "
                 "Ele está instalado neste computador?", True)
            return False
        return True

    def exportar(self, pasta: Path | None = None, avisar: bool = True) -> bool:
        if pasta is None:
            escolhida = QFileDialog.getExistingDirectory(
                self, "Pasta para os arquivos do Power BI", str(self.pasta_exportada or ""))
            if not escolhida:
                return False
            pasta = Path(escolhida)
        try:
            exportar_power_bi(self.repo, pasta)
        except OSError as erro:
            self.indicadores.avisar_exportacao(f"Não deu para gravar em {pasta}: {erro}", True)
            return False
        self.pasta_exportada = pasta
        if not avisar:
            return True
        self.indicadores.avisar_exportacao(
            f"Exportado em {pasta}: rncs.csv, devolucoes.csv, acoes_corretivas.csv e "
            "acao_rnc.csv. No Power BI: Obter dados → Texto/CSV. Exportar de novo substitui os "
            "arquivos e o Power BI atualiza com o botão Atualizar.", False)
        return True
