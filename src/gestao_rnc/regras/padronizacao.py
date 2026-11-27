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


# --- Campo com sugestões (estilo Google): a regra, sem tela. Usada pelas duas interfaces. ------

def filtrar(texto: str, opcoes: Iterable[str]) -> list[str]:
    """Nomes que têm o texto em qualquer parte, sem ligar para maiúsculas nem acentos."""
    procurado = chave(texto)
    return [opcao for opcao in opcoes if procurado in chave(opcao)]


def nome_novo(texto: str, opcoes: Iterable[str]) -> bool:
    """True se o nome digitado ainda não foi usado."""
    texto = texto.strip()
    return bool(texto) and chave(texto) not in {chave(o) for o in opcoes}


def parecidos(texto: str, opcoes: Iterable[str]) -> list[str]:
    """Nomes já usados parecidos com o digitado ("Cliente Alfa Ltda" → "Cliente Alfa")."""
    import difflib

    k = chave(texto)
    compacto = k.replace(" ", "").replace("-", "").replace(".", "")
    achados = []
    for opcao in opcoes:
        ko = chave(opcao)
        ko_compacto = ko.replace(" ", "").replace("-", "").replace(".", "")
        if k and (k in ko or ko in k or difflib.SequenceMatcher(
                None, compacto, ko_compacto).ratio() >= 0.75):
            achados.append(opcao)
    return achados[:4]


def aviso_nome_novo(texto: str, opcoes: list[str]) -> str:
    """Aviso amarelo de nome novo (vazio se não há, ou se ainda é pedaço de um da lista)."""
    if not nome_novo(texto, opcoes):
        return ""
    if any(chave(texto) in chave(opcao) for opcao in opcoes):
        return ""
    lista = parecidos(texto, opcoes)
    parece = (f" Parece com: {', '.join(lista)} — se for o mesmo, escolha na lista."
              if lista else "")
    return f"⚠ \"{texto.strip()}\" é um nome novo (nenhuma RNC usa).{parece}"
