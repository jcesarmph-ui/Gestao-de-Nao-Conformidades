"""A RNC (registro de não conformidade de produto) e a conferência antes de salvar.

O prazo de avaliação (4 h úteis, 2 h com o cliente parado) está em `regras/prazos.py` e é só
informativo (só mostra até quando, não bloqueia nada).
"""

import datetime
from dataclasses import dataclass

from gestao_rnc.regras.codigos import DEFEITOS, DETECTADO_POR, DISPOSICOES, OPERACOES, ORIGENS
from gestao_rnc.regras.numeracao import separar


@dataclass
class Rnc:
    numero: str
    chegada: datetime.datetime | None
    cliente: str
    defeito: str | None = None
    origem: str | None = None
    detectado_por: str | None = None
    cliente_parado: bool = False
    nf: str = ""  # nº da NF
    of: str = ""  # nº da OF (ordem de fabricação)
    operacao: str | None = None
    produto: str = ""
    lote: str = ""
    quantidade_kg: float | None = None
    descricao: str = ""
    disposicao: str | None = None
    aprovada_kg: float | None = None
    reprovada_kg: float | None = None
    teve_devolucao: bool = False
    pdf: str | None = None
    lancado_por: str = ""
    criado_em: datetime.datetime | None = None
    versao: int = 0               # sobe a cada gravação (aviso de duas pessoas na mesma ficha)
    alterado_por: str = ""        # quem salvou por último ("usuário - PC")
    alterado_em: str = ""         # quando (dd/mm/aaaa hh:mm)
    id: int | None = None
    excluida_em: datetime.datetime | None = None
    excluida_por: str | None = None


def conferir(rnc: Rnc) -> list[str]:
    """Mensagens de erro (vazia = pode salvar). Aparecem em vermelho na área de avisos.

    Poucas travas (pedido de 2026-11-24): só a data e o cliente/fornecedor são obrigatórios, e os
    números não podem ser impossíveis. O resto que faltar vira só aviso amarelo (`pendencias`).
    """
    erros = []
    if rnc.numero.strip() and separar(rnc.numero) is None:   # vazio: o programa numera
        erros.append("Número da RNC: use NNN/AA (ex.: 130/26).")
    if not rnc.cliente.strip():
        erros.append("Falta o cliente / fornecedor.")
    if rnc.chegada is None:
        erros.append("Falta a data e hora da chegada (dd/mm/aaaa hh:mm).")
    if rnc.defeito is not None and rnc.defeito not in dict(DEFEITOS):
        erros.append("Defeito desconhecido.")
    if rnc.origem is not None and rnc.origem not in ORIGENS:
        erros.append("Origem desconhecida.")
    if rnc.detectado_por is not None and rnc.detectado_por not in DETECTADO_POR:
        erros.append("\"Detectado por\" desconhecido.")
    if rnc.operacao is not None and rnc.operacao not in OPERACOES:
        erros.append("Tipo de operação desconhecido.")
    if rnc.disposicao is not None and rnc.disposicao not in DISPOSICOES:
        erros.append("Disposição desconhecida.")
    for nome, valor in (("Quantidade", rnc.quantidade_kg),
                        ("Quantidade aprovada", rnc.aprovada_kg),
                        ("Quantidade reprovada", rnc.reprovada_kg)):
        if valor is not None and valor < 0:
            erros.append(f"{nome} não pode ser negativa.")
    partes = (rnc.aprovada_kg or 0) + (rnc.reprovada_kg or 0)
    if rnc.quantidade_kg is not None and partes > rnc.quantidade_kg + 1e-9:
        erros.append("Aprovada + reprovada passa da quantidade total.")
    return erros


def pendencias(rnc: Rnc) -> list[str]:
    """O que é bom preencher mas não impede salvar (aviso amarelo "Falta preencher: ...")."""
    faltam = []
    for nome, valor in (("defeito", rnc.defeito), ("origem", rnc.origem),
                        ("detectado por", rnc.detectado_por), ("tipo de operação", rnc.operacao),
                        ("quantidade", rnc.quantidade_kg), ("disposição", rnc.disposicao)):
        if valor is None or valor == "":
            faltam.append(nome)
    return faltam


def kg_para_tela(valor: float | None) -> str:
    """1792 → "1.792"; 1792.5 → "1.792,5"; None → ""."""
    if valor is None:
        return ""
    texto = f"{valor:,.3f}".rstrip("0").rstrip(".")
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def kg_do_texto(texto: str) -> float | None:
    """"1.792,5" → 1792.5; vazio → None; inválido → ValueError."""
    texto = (texto or "").strip().replace(" ", "")
    if not texto:
        return None
    return float(texto.replace(".", "").replace(",", "."))


def data_hora_do_texto(texto: str) -> datetime.datetime | None:
    """"24/11/2026 14:30" (ou só a data, vale 00:00) → datetime; inválido → None."""
    texto = " ".join((texto or "").split())
    for formato in ("%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.datetime.strptime(texto, formato)
        except ValueError:
            pass
    return None
