"""Página Indicadores (fase 0.6): cartões, Pareto dos defeitos, RNCs por mês e rankings.

Os gráficos são desenhados pelo próprio programa (QPainter), com as cores do tema — sem
biblioteca de gráficos a mais dentro do .exe. Para análises maiores, o botão exporta as tabelas
para o Power BI (`dados/exportar.py`).
"""

import datetime
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)

from gestao_rnc.dados.exportar import exportar_power_bi
from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.interface.componentes import celula
from gestao_rnc.interface.estilo import CORES
from gestao_rnc.regras import indicadores as ind
from gestao_rnc.regras.rnc import kg_para_tela

MAX_BARRAS_PARETO = 8   # o resto vira uma barra "Demais"
MAX_LINHAS_RANKING = 8


def juntar_demais(barras: list[ind.Barra], maximo: int = MAX_BARRAS_PARETO) -> list[ind.Barra]:
    """Mais de `maximo` barras: as últimas viram uma só ("Demais (N tipos)"), no fim."""
    if len(barras) <= maximo:
        return barras
    resto = barras[maximo - 1:]
    juntas = ind.Barra(f"Demais ({len(resto)} tipos)", sum(b.quantidade for b in resto),
                       sum(b.kg for b in resto), sum(b.porcento for b in resto), 100.0)
    return barras[:maximo - 1] + [juntas]


class Grafico(QWidget):
    """Gráfico de barras; com `acumulado`, vira Pareto (linha da % acumulada e a marca de 80%)."""

    def __init__(self, vazio: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.vazio = vazio
        self.rotulos: list[str] = []
        self.valores: list[int] = []
        self.acumulado: list[float] | None = None
        self.destacar = 0          # quantas primeiras barras em destaque (os "poucos vitais")
        self.setMinimumHeight(300)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def mostrar(self, rotulos: list[str], valores: list[int],
                acumulado: list[float] | None = None, destacar: int | None = None) -> None:
        self.rotulos, self.valores, self.acumulado = rotulos, valores, acumulado
        self.destacar = len(valores) if destacar is None else destacar
        self.setToolTip("\n".join(f"{r}: {v}" for r, v in zip(rotulos, valores, strict=False)))
        self.update()

    def paintEvent(self, _evento) -> None:  # noqa: N802 — nome exigido pelo Qt
        pintor = QPainter(self)
        pintor.setRenderHint(QPainter.Antialiasing)
        fonte = QFont(self.font())
        fonte.setPointSize(9)
        pintor.setFont(fonte)
        texto, dica = QColor(CORES["texto"]), QColor(CORES["dica"])
        if not self.valores or max(self.valores) == 0:
            pintor.setPen(dica)
            pintor.drawText(self.rect(), Qt.AlignCenter, self.vazio)
            return
        direita = 44 if self.acumulado else 12
        area = QRectF(36, 22, self.width() - 36 - direita, self.height() - 22 - 58)
        # Escala em números inteiros redondos: 4 faixas iguais (ex.: 9 → 0, 3, 6, 9, 12).
        passo = max(1, -(-max(self.valores) // 4))
        maior = passo * 4
        # Linhas de referência e números do eixo da esquerda (quantidade).
        pintor.setPen(QPen(QColor(CORES["campo_borda"]), 1))
        for parte in range(5):
            y = area.bottom() - area.height() * parte / 4
            pintor.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            pintor.setPen(dica)
            pintor.drawText(QRectF(0, y - 8, 30, 16), Qt.AlignRight | Qt.AlignVCenter,
                            str(passo * parte))
            pintor.setPen(QPen(QColor(CORES["campo_borda"]), 1))
        largura = area.width() / len(self.valores)
        centros = []
        for i, (rotulo, valor) in enumerate(zip(self.rotulos, self.valores, strict=False)):
            altura = area.height() * valor / maior
            x = area.left() + i * largura
            barra = QRectF(x + largura * 0.15, area.bottom() - altura, largura * 0.7, altura)
            cor = CORES["destaque"] if i < self.destacar else CORES["borda"]
            pintor.fillRect(barra, QColor(cor))
            pintor.setPen(texto)
            pintor.drawText(QRectF(x, barra.top() - 18, largura, 16), Qt.AlignCenter, str(valor))
            pintor.drawText(QRectF(x + 2, area.bottom() + 4, largura - 4, 54),
                            Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, rotulo)
            centros.append(x + largura / 2)
        if self.acumulado:
            # Eixo da direita (0–100%), marca dos 80% tracejada e a linha acumulada.
            def y_de(porcento: float) -> float:
                return area.bottom() - area.height() * porcento / 100
            pintor.setPen(QPen(QColor(CORES["dica"]), 1, Qt.DashLine))
            pintor.drawLine(QPointF(area.left(), y_de(80)), QPointF(area.right(), y_de(80)))
            pintor.setPen(dica)
            for porcento in (0, 50, 80, 100):
                pintor.drawText(QRectF(area.right() + 4, y_de(porcento) - 8, 40, 16),
                                Qt.AlignLeft | Qt.AlignVCenter, f"{porcento}%")
            linha = QColor(CORES["titulo"])
            pintor.setPen(QPen(linha, 2))
            pontos = [QPointF(x, y_de(p)) for x, p in zip(centros, self.acumulado, strict=False)]
            for a, b in zip(pontos, pontos[1:], strict=False):
                pintor.drawLine(a, b)
            pintor.setBrush(linha)
            for ponto in pontos:
                pintor.drawEllipse(ponto, 3.5, 3.5)


def _tabela(colunas: list[str]) -> QTableWidget:
    """Ranking só para ler (não abre nada ao clicar)."""
    tabela = QTableWidget(0, len(colunas))
    tabela.setHorizontalHeaderLabels(colunas)
    tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
    tabela.setSelectionMode(QAbstractItemView.NoSelection)
    tabela.setFocusPolicy(Qt.NoFocus)
    tabela.verticalHeader().setVisible(False)
    tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
    tabela.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
    tabela.setMinimumHeight(250)
    return tabela


class PaginaIndicadores(QWidget):
    mudou = Signal()  # não grava nada; existe para seguir o mesmo jeito das outras páginas

    def __init__(self, repo: Repositorio, parent: QWidget | None = None,
                 hoje: datetime.date | None = None) -> None:
        super().__init__(parent)
        self.repo = repo
        self.hoje = hoje
        self.todas = []
        self.pasta_exportada: Path | None = None
        coluna = QVBoxLayout(self)
        coluna.setContentsMargins(0, 14, 0, 0)

        topo = QHBoxLayout()
        topo.addWidget(QLabel("Período:"))
        self.campo_periodo = QComboBox()
        for nome, dias in ind.PERIODOS:
            self.campo_periodo.addItem(nome, dias)
        self.campo_periodo.setCurrentIndex(2)  # últimos 12 meses
        self.campo_periodo.currentIndexChanged.connect(self.preencher)
        topo.addWidget(self.campo_periodo)
        self.contagem = QLabel(objectName="dica")
        topo.addWidget(self.contagem)
        topo.addStretch(1)
        self.botao_exportar = QPushButton("Exportar para o Power BI")
        self.botao_exportar.setToolTip(
            "Grava as tabelas de RNCs e ações corretivas (CSV) numa pasta, para abrir no "
            "Power BI (Obter dados → Texto/CSV) ou no Excel.")
        self.botao_exportar.clicked.connect(self.exportar)
        topo.addWidget(self.botao_exportar)
        coluna.addLayout(topo)
        self.aviso_exportado = QLabel(objectName="dica", wordWrap=True)
        self.aviso_exportado.hide()
        coluna.addWidget(self.aviso_exportado)

        # Faixa 1: cartões.
        faixa = QHBoxLayout()
        self.cartoes: dict[str, tuple[QLabel, QLabel]] = {}
        for nome, dica in (
                ("RNCs", "Registros de não conformidade que chegaram no período"),
                ("Quantidade envolvida", "Soma do peso das RNCs do período (kg)"),
                ("Escape", "Escape = o CLIENTE achou o problema (escapou da MG). Quanto menor, "
                           "melhor: a inspeção interna pegou antes"),
                ("Defeito que mais aparece", "O primeiro do Pareto: por onde começar")):
            cartao = QFrame(objectName="cartao")
            cartao.setToolTip(dica)
            dentro = QVBoxLayout(cartao)
            valor = QLabel("—", objectName="indicador")
            detalhe = QLabel("", objectName="dica", wordWrap=True)
            dentro.addWidget(valor)
            dentro.addWidget(QLabel(nome, objectName="nome_cartao"))
            dentro.addWidget(detalhe)
            self.cartoes[nome] = (valor, detalhe)
            faixa.addWidget(cartao, 1)
        coluna.addLayout(faixa)

        # Faixa 2: Pareto e RNCs por mês, mesma altura e largura.
        faixa = QHBoxLayout()
        caixa_pareto = QGroupBox("Pareto dos defeitos")
        dentro = QVBoxLayout(caixa_pareto)
        dentro.addWidget(QLabel(
            "Pareto: os defeitos do que mais acontece para o que menos acontece. A linha "
            "mostra a % acumulada; as barras em destaque somam até 80% — é por elas que vale "
            "começar a ação corretiva.", objectName="dica", wordWrap=True))
        self.grafico_pareto = Grafico("Nenhuma RNC com defeito no período.")
        dentro.addWidget(self.grafico_pareto, 1)
        faixa.addWidget(caixa_pareto, 1)
        caixa_mes = QGroupBox("RNCs por mês (últimos 12 meses)")
        dentro = QVBoxLayout(caixa_mes)
        dentro.addWidget(QLabel("Para ver se as RNCs estão caindo depois das ações (o C do "
                                "PDCA: checar).", objectName="dica", wordWrap=True))
        self.grafico_mes = Grafico("Nenhuma RNC nos últimos 12 meses.")
        dentro.addWidget(self.grafico_mes, 1)
        faixa.addWidget(caixa_mes, 1)
        coluna.addLayout(faixa, 1)

        # Faixa 3: rankings.
        faixa = QHBoxLayout()
        self.tabelas: dict[str, QTableWidget] = {}
        for titulo, primeira in (("Por origem", "Origem"),
                                 ("Por família de defeito", "Família"),
                                 ("Por cliente / fornecedor", "Cliente / fornecedor")):
            caixa = QGroupBox(titulo)
            dentro = QVBoxLayout(caixa)
            tabela = _tabela([primeira, "RNCs", "%", "kg"])
            self.tabelas[titulo] = tabela
            dentro.addWidget(tabela)
            faixa.addWidget(caixa, 1)
        coluna.addLayout(faixa)
        self.atualizar()

    def _hoje(self) -> datetime.date:
        return self.hoje or datetime.date.today()

    def atualizar(self) -> None:
        self.todas = self.repo.listar_rncs()
        self.preencher()

    def do_periodo(self) -> list:
        return ind.do_periodo(self.todas, self.campo_periodo.currentData(), self._hoje())

    def preencher(self) -> None:
        rncs = self.do_periodo()
        resumo = ind.resumo(rncs)
        self.contagem.setText(f"{resumo.total} de {len(self.todas)} RNCs")
        self._cartao("RNCs", str(resumo.total),
                     f"{resumo.com_devolucao} com devolução" if resumo.total else "")
        self._cartao("Quantidade envolvida", kg_para_tela(resumo.kg) or "0", "kg")
        self._cartao("Escape", ind.porcento_para_tela(resumo.escape_porcento),
                     f"{resumo.escape} achadas pelo cliente" if resumo.total else "")
        com_defeito = [r for r in rncs if r.defeito]
        pareto = ind.pareto_defeitos(com_defeito)
        if pareto:
            primeiro = pareto[0]
            self._cartao("Defeito que mais aparece", f"{primeiro.porcento:.0f}%",
                         f"{primeiro.nome} ({primeiro.quantidade} RNCs)")
        else:
            self._cartao("Defeito que mais aparece", "—", "")
        if resumo.sem_defeito:
            self.cartoes["Defeito que mais aparece"][1].setText(
                self.cartoes["Defeito que mais aparece"][1].text()
                + f" — {resumo.sem_defeito} sem defeito escolhido")

        barras = juntar_demais(pareto)
        vitais = len(ind.poucos_que_mais_pesam(pareto))
        self.grafico_pareto.mostrar([b.nome for b in barras], [b.quantidade for b in barras],
                                    [b.acumulado for b in barras], min(vitais, len(barras)))
        meses = ind.por_mes(self.todas, self._hoje())
        self.grafico_mes.mostrar([m for m, _n in meses], [n for _m, n in meses])

        for titulo, barras in (("Por origem", ind.por_origem(rncs)),
                               ("Por família de defeito", ind.pareto_familias(com_defeito)),
                               ("Por cliente / fornecedor", ind.por_cliente(rncs))):
            tabela = self.tabelas[titulo]
            barras = barras[:MAX_LINHAS_RANKING]
            tabela.setRowCount(len(barras))
            for linha, barra in enumerate(barras):
                textos = [barra.nome, str(barra.quantidade), f"{barra.porcento:.0f}%",
                          kg_para_tela(barra.kg)]
                for col, texto in enumerate(textos):
                    item = celula(texto)
                    if col:
                        item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                    tabela.setItem(linha, col, item)

    def _cartao(self, nome: str, valor: str, detalhe: str) -> None:
        rotulo_valor, rotulo_detalhe = self.cartoes[nome]
        rotulo_valor.setText(valor)
        rotulo_detalhe.setText(detalhe)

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
            self.aviso_exportado.setObjectName("erro")
            self.aviso_exportado.setText(f"Não deu para gravar em {pasta}: {erro}")
        else:
            self.pasta_exportada = pasta
            self.aviso_exportado.setObjectName("dica")
            self.aviso_exportado.setText(
                f"Exportado em {pasta}: rncs.csv, acoes_corretivas.csv e acao_rnc.csv. No "
                "Power BI: Obter dados → Texto/CSV. Exportar de novo substitui os arquivos e o "
                "Power BI atualiza com o botão Atualizar.")
        self.aviso_exportado.setStyleSheet(self.aviso_exportado.styleSheet())  # reaplica cor
        self.aviso_exportado.style().polish(self.aviso_exportado)
        self.aviso_exportado.show()
