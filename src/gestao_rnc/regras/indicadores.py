"""Indicadores das RNCs (fase 0.6): Pareto, escape, origem, cliente, mês.

Pareto = colocar os problemas em ordem do que mais acontece para o que menos acontece, com a
porcentagem acumulada. Em geral poucos tipos de problema explicam a maior parte dos casos
("regra 80/20"), e é neles que a ação corretiva rende mais.

Escape = RNC que o CLIENTE achou (o problema "escapou" da MG). Quanto menor, melhor: quer dizer
que a inspeção interna pega o defeito antes de o material sair.

Só regras (sem tela): recebem a lista de RNCs e devolvem números. Lixeira não conta.
"""

import datetime
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from gestao_rnc.regras.codigos import defeito_por_extenso, familia
from gestao_rnc.regras.padronizacao import chave
from gestao_rnc.regras.rnc import Rnc

SEM_INFORMACAO = "(não preenchido)"

# Períodos da tela: nome → quantos dias para trás (None = tudo).
PERIODOS = [("Últimos 30 dias", 30), ("Últimos 90 dias", 90), ("Últimos 12 meses", 365),
            ("Tudo", None)]


@dataclass
class Barra:
    """Uma linha do Pareto/ranking."""
    nome: str
    quantidade: int
    kg: float
    porcento: float           # da quantidade total
    acumulado: float          # porcentagem acumulada (o "80/20")


def do_periodo(rncs: Iterable[Rnc], dias: int | None, hoje: datetime.date) -> list[Rnc]:
    """RNCs que chegaram nos últimos `dias` (contando hoje); None = todas."""
    if dias is None:
        return list(rncs)
    inicio = hoje - datetime.timedelta(days=dias - 1)
    return [r for r in rncs if r.chegada and inicio <= r.chegada.date() <= hoje]


def ranking(rncs: Iterable[Rnc], nome_de: Callable[[Rnc], str | None]) -> list[Barra]:
    """Conta por um campo, do maior para o menor (empate: ordem alfabética).

    Nomes que só mudam em maiúsculas/acentos contam como um só (padrão do usuário), com a grafia
    que mais aparece.
    """
    rncs = list(rncs)
    contagem: Counter = Counter()
    kg: Counter = Counter()
    grafias: dict[str, Counter] = {}
    for rnc in rncs:
        nome = (nome_de(rnc) or "").strip() or SEM_INFORMACAO
        k = chave(nome)
        contagem[k] += 1
        kg[k] += rnc.quantidade_kg or 0
        grafias.setdefault(k, Counter())[nome] += 1
    total = sum(contagem.values())
    ordem = sorted(contagem, key=lambda k: (-contagem[k], grafias[k].most_common(1)[0][0]))
    barras, soma = [], 0
    for k in ordem:
        soma += contagem[k]
        barras.append(Barra(grafias[k].most_common(1)[0][0], contagem[k], kg[k],
                            100 * contagem[k] / total, 100 * soma / total))
    return barras


def pareto_defeitos(rncs: Iterable[Rnc]) -> list[Barra]:
    return ranking(rncs, lambda r: defeito_por_extenso(r.defeito))


def pareto_familias(rncs: Iterable[Rnc]) -> list[Barra]:
    return ranking(rncs, lambda r: familia(r.defeito) if r.defeito else None)


def por_origem(rncs: Iterable[Rnc]) -> list[Barra]:
    return ranking(rncs, lambda r: r.origem)


def por_cliente(rncs: Iterable[Rnc]) -> list[Barra]:
    return ranking(rncs, lambda r: r.cliente)


def poucos_que_mais_pesam(barras: list[Barra], limite: float = 80) -> list[Barra]:
    """As primeiras barras até passar de `limite`% (os "poucos vitais" do Pareto)."""
    escolhidas = []
    for barra in barras:
        escolhidas.append(barra)
        if barra.acumulado >= limite:
            break
    return escolhidas


@dataclass
class Resumo:
    total: int
    kg: float
    escape: int                 # detectadas pelo cliente
    escape_porcento: float | None   # None = nenhuma RNC com "detectado por" preenchido
    com_devolucao: int
    sem_defeito: int            # RNCs sem código de defeito (não entram direito no Pareto)


def resumo(rncs: Iterable[Rnc]) -> Resumo:
    rncs = list(rncs)
    informadas = [r for r in rncs if r.detectado_por]
    escape = sum(1 for r in informadas if r.detectado_por == "Cliente")
    return Resumo(
        total=len(rncs),
        kg=sum(r.quantidade_kg or 0 for r in rncs),
        escape=escape,
        escape_porcento=100 * escape / len(informadas) if informadas else None,
        com_devolucao=sum(1 for r in rncs if r.teve_devolucao),
        sem_defeito=sum(1 for r in rncs if not r.defeito),
    )


def por_mes(rncs: Iterable[Rnc], hoje: datetime.date, meses: int = 12) -> list[tuple[str, int]]:
    """Quantidade por mês, os últimos `meses` (inclusive os sem RNC), do mais antigo ao atual."""
    contagem = Counter((r.chegada.year, r.chegada.month) for r in rncs if r.chegada)
    ano, mes = hoje.year, hoje.month
    lista = []
    for _ in range(meses):
        lista.append(((ano, mes), contagem[(ano, mes)]))
        ano, mes = (ano, mes - 1) if mes > 1 else (ano - 1, 12)
    return [(f"{m:02d}/{a % 100:02d}", n) for (a, m), n in reversed(lista)]


def porcento_para_tela(valor: float | None) -> str:
    """34.78 → "35%"; None → "—"."""
    return "—" if valor is None else f"{valor:.0f}%"
