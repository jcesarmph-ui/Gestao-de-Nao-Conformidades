"""Número da RNC: NNN/AA, consecutivo no ano (pedido de 2026-11-24).

O programa dá o número; quem lança escreve esse número na folha antes de digitalizar. Conta
também as RNCs da Lixeira (número nunca se repete). No ano novo recomeça em 001. Para continuar a
numeração do papel, o banco guarda um `numero_inicial` (ex.: "128/26"), usado enquanto não houver
nenhuma RNC daquele ano.
"""

import re

_FORMATO = re.compile(r"^\s*(\d{1,4})\s*/\s*(\d{2})\s*$")


def separar(numero: str) -> tuple[int, int] | None:
    """"128/26" → (128, 26); formato errado → None."""
    achado = _FORMATO.match(numero or "")
    return (int(achado[1]), int(achado[2])) if achado else None


def formatar(sequencia: int, ano: int) -> str:
    return f"{sequencia:03d}/{ano % 100:02d}"


def proximo_numero(existentes: list[str], ano: int, numero_inicial: str | None = None) -> str:
    """Maior número do ano + 1; sem nenhum no ano, o `numero_inicial` (se for do ano) ou 001."""
    aa = ano % 100
    do_ano = [s for s, a in filter(None, map(separar, existentes)) if a == aa]
    if do_ano:
        return formatar(max(do_ano) + 1, ano)
    inicial = separar(numero_inicial or "")
    if inicial and inicial[1] == aa:
        return formatar(inicial[0], ano)
    return formatar(1, ano)
