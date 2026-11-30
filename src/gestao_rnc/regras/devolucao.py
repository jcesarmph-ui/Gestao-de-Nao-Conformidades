"""Ficha da devolução (substitui a RQ66 rev.01 "Registro de Recebimento de Devolução").

Uma devolução por RNC, com número próprio RRDM NNN/AA (mesma regra da RNC). Tudo é opcional
menos o vínculo com a RNC; o motivo é o defeito da própria RNC. Poucas travas: só número
impossível é erro (negativo, tara maior que o peso bruto); a soma do peso líquido diferente da
quantidade é só aviso amarelo.
"""

import datetime
from dataclasses import dataclass, field

from gestao_rnc.regras.rnc import kg_para_tela

PREFIXO = "RRDM"
# Continua a numeração do papel: a última RQ66 rev.01 vista foi a 002/26. Pode ser trocado
# pelo metadado `numero_inicial_rrdm`.
NUMERO_INICIAL = "003/26"
LINHAS_PESAGEM = 4
FATURAMENTO = [
    ("fat_entrada_nf", "Lançamento da entrada da NF no sistema"),
    ("fat_novos_lotes", "Lançamento dos novos lotes no sistema"),
    ("fat_estorno", "Estorno do material para o estoque"),
    ("fat_sefaz", "Regularização no SEFAZ"),
]


@dataclass
class Pesagem:
    """Uma linha de "Notas e pesagem"."""

    nf_mg: str = ""
    vol_of: str = ""
    bruto_kg: float | None = None
    tara_kg: float | None = None

    @property
    def liquido_kg(self) -> float | None:
        """Bruto − tara (sem tara, o líquido é o bruto)."""
        if self.bruto_kg is None:
            return None
        return self.bruto_kg - (self.tara_kg or 0)

    def vazia(self) -> bool:
        return not (self.nf_mg.strip() or self.vol_of.strip() or self.bruto_kg is not None
                    or self.tara_kg is not None)


@dataclass
class Devolucao:
    rnc_id: int
    numero: str = ""
    nf_cliente: str = ""
    quantidade_kg: float | None = None
    recebida_em: datetime.date | None = None
    autorizado_por: str = ""
    motorista: str = ""
    pesagens: list[Pesagem] = field(default_factory=list)
    analise: str = ""
    analise_responsavel: str = ""
    analise_data: datetime.date | None = None
    disposicao_diretoria: str = ""
    disposicao_responsavel: str = ""
    disposicao_data: datetime.date | None = None
    fat_entrada_nf: bool = False
    fat_novos_lotes: bool = False
    fat_estorno: bool = False
    fat_sefaz: bool = False
    faturamento_responsavel: str = ""
    faturamento_data: datetime.date | None = None
    comentarios_financeiro: str = ""
    lancado_por: str = ""
    criado_em: datetime.datetime | None = None
    versao: int = 0               # sobe a cada gravação (aviso de duas pessoas na mesma ficha)
    alterado_por: str = ""        # quem salvou por último ("usuário - PC")
    alterado_em: str = ""         # quando (dd/mm/aaaa hh:mm)
    id: int | None = None


def numero_por_extenso(numero: str) -> str:
    """"003/26" → "RRDM 003/26" (vazio fica vazio)."""
    return f"{PREFIXO} {numero}" if numero else ""


def soma_liquido(pesagens: list[Pesagem]) -> float | None:
    valores = [p.liquido_kg for p in pesagens if p.liquido_kg is not None]
    return sum(valores) if valores else None


def conferir(devolucao: Devolucao) -> list[str]:
    """Erros (vermelho): só os números impossíveis."""
    erros = []
    if devolucao.quantidade_kg is not None and devolucao.quantidade_kg < 0:
        erros.append("Quantidade não pode ser negativa.")
    if len(devolucao.pesagens) > LINHAS_PESAGEM:
        erros.append(f"No máximo {LINHAS_PESAGEM} linhas de notas e pesagem.")
    for numero, linha in enumerate(devolucao.pesagens, 1):
        if (linha.bruto_kg or 0) < 0 or (linha.tara_kg or 0) < 0:
            erros.append(f"Linha {numero} da pesagem: peso negativo.")
        elif linha.tara_kg is not None and linha.bruto_kg is not None \
                and linha.tara_kg > linha.bruto_kg:
            erros.append(f"Linha {numero} da pesagem: a tara passa do peso bruto.")
        elif linha.tara_kg is not None and linha.bruto_kg is None:
            erros.append(f"Linha {numero} da pesagem: falta o peso bruto.")
    return erros


def avisos(devolucao: Devolucao) -> list[str]:
    """Avisos (amarelo): não impedem salvar."""
    soma = soma_liquido(devolucao.pesagens)
    if soma is not None and devolucao.quantidade_kg is not None \
            and abs(soma - devolucao.quantidade_kg) > 0.0005:
        return [f"A soma do peso líquido ({kg_para_tela(soma)} kg) é diferente da quantidade "
                f"({kg_para_tela(devolucao.quantidade_kg)} kg)."]
    return []
