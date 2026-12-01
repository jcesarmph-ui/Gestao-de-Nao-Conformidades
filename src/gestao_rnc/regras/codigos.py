"""Listas fechadas da RNC: em vez de texto livre, códigos (assim dá para fazer Pareto).

DEFEITO = o quê (o que está errado no material). A CAUSA (por quê, 6M) fica no módulo de ação
corretiva. Rascunho de 2026-11-24; OUT-99 usado 3 vezes pede um código novo.
"""

DEFEITOS = [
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

# Família pelo começo do código (para o Pareto por grupo).
FAMILIAS = {"SUP": "Superfície", "DIM": "Dimensional", "FOR": "Forma", "MEC": "Mecânica",
            "IDE": "Identificação", "LOG": "Logística", "COM": "Comercial", "OUT": "Outros"}

ORIGENS = ["Material do cliente", "Fornecedor", "Processo MG", "Transporte", "Comercial"]
DETECTADO_POR = ["Cliente", "Inspeção interna", "Recebimento do fornecedor"]
# Serviço: a bobina é do cliente, a MG só corta. Venda: a MG compra, corta e vende.
OPERACOES = ["Serviço", "Venda"]
DISPOSICOES = ["Voltar ao estoque", "Retrabalho", "Sucata", "Devolver ao fornecedor",
               "Aceito com concessão"]


def defeito_por_extenso(codigo: str | None) -> str:
    """"SUP-01" → "SUP-01 Oxidação" (código desconhecido aparece como está)."""
    nomes = dict(DEFEITOS)
    return f"{codigo} {nomes[codigo]}" if codigo in nomes else (codigo or "")


def familia(codigo: str | None) -> str:
    return FAMILIAS.get((codigo or "")[:3], "Outros")
