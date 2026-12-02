"""Listas fechadas da RNC: em vez de texto livre, códigos (assim dá para fazer Pareto).

DEFEITO = o quê (o que está errado no material). A CAUSA (por quê, 6M) fica no módulo de ação
corretiva. Rascunho de 2026-11-24; OUT-99 usado 3 vezes pede um código novo.
"""

BASE_DEFEITOS = [
    ("SUP-01", "Oxidação"), ("SUP-02", "Risco"), ("SUP-03", "Mancha"),
    ("SUP-04", "Amassado/marca"), ("SUP-05", "Esfoliação"),
    ("DIM-01", "Espessura"), ("DIM-02", "Largura"), ("DIM-03", "Comprimento"),
    ("DIM-04", "Esquadro"),
    ("FOR-01", "Empeno"), ("FOR-02", "Abaulamento"), ("FOR-03", "Flecha"),
    ("FOR-04", "Ondulação"),
    ("MEC-01", "Dureza"),
    ("IDE-01", "Etiqueta errada"), ("IDE-02", "Sem identificação"), ("IDE-03", "Misturado"),
    ("LOG-01", "Embalagem"), ("LOG-02", "Molhado"), ("LOG-03", "Quantidade"),
    ("COM-01", "Não atende ao pedido"), ("COM-02", "Sem programa"),
    ("OUT-99", "Outros"),
]

DEFEITOS: list[tuple[str, str]] = list(BASE_DEFEITOS)   # base + os códigos criados pelo usuário

# Família pelo começo do código (para o Pareto por grupo).
FAMILIAS = {"SUP": "Superfície", "DIM": "Dimensional", "FOR": "Forma", "MEC": "Mecânica",
            "IDE": "Identificação", "LOG": "Logística", "COM": "Comercial", "OUT": "Outros"}

ORIGENS = ["Material do cliente", "Fornecedor", "Processo MG", "Transporte", "Comercial"]
DETECTADO_POR = ["Cliente", "Inspeção interna", "Recebimento do fornecedor"]
# Serviço: a bobina é do cliente, a MG só corta. Venda: a MG compra, corta e vende.
OPERACOES = ["Serviço", "Venda"]
BASE_DISPOSICOES = ["Voltar ao estoque", "Retrabalho", "Sucata", "Devolver ao fornecedor",
                    "Aceito com concessão"]
DISPOSICOES: list[str] = list(BASE_DISPOSICOES)   # base + as criadas pelo usuário
MOTIVOS_RRDM = ["Qualidade", "Venda"]             # por que o material voltou (devolução)

# Palavras que sugerem a família de um defeito novo ("risco na superfície" → Superfície).
PALAVRAS_DA_FAMILIA = {
    "SUP": ("superficie", "oxid", "risco", "mancha", "amassad", "marca", "esfolia", "ferrugem",
            "riscad", "arranh"),
    "DIM": ("espessura", "largura", "comprimento", "esquadro", "medida", "dimens", "tolerancia"),
    "FOR": ("empeno", "abaul", "flecha", "ondula", "forma", "curv", "torto"),
    "MEC": ("dureza", "mecanic", "resistencia", "tracao"),
    "IDE": ("etiqueta", "identifica", "misturad", "lote", "rotulo"),
    "LOG": ("embalagem", "molhad", "transporte", "carga", "quantidade", "avaria"),
    "COM": ("pedido", "comercial", "programa", "preco", "prazo"),
}


def definir_extras(defeitos: list[tuple[str, str]], disposicoes: list[str]) -> None:
    """Põe os códigos criados pelo usuário (guardados no banco) junto com os de fábrica.

    As listas são alteradas no lugar (os outros módulos importaram os mesmos objetos).
    """
    DEFEITOS[:] = BASE_DEFEITOS + [d for d in defeitos if d[0] not in dict(BASE_DEFEITOS)]
    DISPOSICOES[:] = BASE_DISPOSICOES + [d for d in disposicoes if d not in BASE_DISPOSICOES]


def proximo_codigo(sigla: str) -> str:
    """Próximo código livre da família: "SUP" → "SUP-06" (OUT-99 não conta)."""
    numeros = [int(c.split("-")[1]) for c, _n in DEFEITOS
               if c.startswith(sigla + "-") and c.split("-")[1].isdigit() and c != "OUT-99"]
    return f"{sigla}-{max(numeros, default=0) + 1:02d}"


def sugerir_familia(nome: str) -> str | None:
    """Sigla da família que combina com o nome digitado (ou None se nenhuma)."""
    from gestao_rnc.regras.padronizacao import chave

    texto = chave(nome)
    if not texto:
        return None
    for sigla, nome_familia in FAMILIAS.items():
        if chave(nome_familia) in texto:
            return sigla
    for sigla, palavras in PALAVRAS_DA_FAMILIA.items():
        if any(p in texto for p in palavras):
            return sigla
    return None


def defeito_por_extenso(codigo: str | None) -> str:
    """"SUP-01" → "SUP-01 Oxidação" (código desconhecido aparece como está)."""
    nomes = dict(DEFEITOS)
    return f"{codigo} {nomes[codigo]}" if codigo in nomes else (codigo or "")


def familia(codigo: str | None) -> str:
    return FAMILIAS.get((codigo or "")[:3], "Outros")
