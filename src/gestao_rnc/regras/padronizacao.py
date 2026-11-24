"""Um nome só para o mesmo cliente/fornecedor (padrão do usuário, pedido de 2026-11-10).

Nomes que só mudam nas maiúsculas, nos acentos ou nos espaços são o mesmo e ficam com a grafia
que a maioria usa. Copiado do SistemaCalibracao (`regras/padronizacao.py`), só a parte comum.
"""

import collections
import unicodedata
from collections.abc import Iterable


def chave(texto: str) -> str:
    """O que decide se dois nomes são o mesmo: sem espaços repetidos, maiúsculas nem acentos."""
    sem_acento = unicodedata.normalize("NFD", " ".join(texto.split()).casefold())
    return "".join(c for c in sem_acento if not unicodedata.combining(c))


def _tem_acento(texto: str) -> bool:
    return any(unicodedata.combining(c) for c in unicodedata.normalize("NFD", texto))


def limpo(texto: str) -> str:
    return " ".join(texto.split())


def grafias_preferidas(nomes: Iterable[str]) -> dict[str, str]:
    """chave → grafia mais usada. Empate: a que começa com maiúscula, depois a com acento."""
    por_chave: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for nome in nomes:
        if nome and nome.strip():
            por_chave[chave(nome)][limpo(nome)] += 1
    return {k: min(contagem, key=lambda g: (-contagem[g], not g[:1].isupper(), not _tem_acento(g),
                                            sum(c.isupper() for c in g), g))
            for k, contagem in por_chave.items()}
