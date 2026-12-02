"""Ficha da devolução (substitui a RQ66 rev.01 "Registro de Recebimento de Devolução").

Desde a 1.2.0 (pedido de 2026-12-02) a devolução é um REGISTRO SEPARADO da RNC: quem lança
escolhe se registra uma RNCP ou uma RRDM, cada uma com a sua numeração (RRDM NNN/AA, mesma
regra da RNC: o programa sugere, a pessoa pode mudar). A devolução tem cliente, motivo (os
mesmos códigos de defeito), origem e o resto da RQ66. Obrigatório só a data do recebimento e o
cliente; os números impossíveis são erro (negativo, tara maior que o peso bruto); a soma do peso
líquido diferente da quantidade é só aviso amarelo.

`rnc_id` ficou só para as devoluções antigas, de quando eram ligadas a uma RNC.
"""

import datetime
from dataclasses import dataclass, field

from gestao_rnc.regras.codigos import DEFEITOS, MOTIVOS_RRDM, ORIGENS
from gestao_rnc.regras.numeracao import separar
from gestao_rnc.regras.rnc import kg_para_tela

PREFIXO = "RRDM"
# Sem número inicial fixo: começa em 001 e quem lança digita o número da folha (o programa
# continua dali). Pode ser trocado pelo metadado `numero_inicial_rrdm`.
NUMERO_INICIAL = None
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
    numero: str = ""
    cliente: str = ""
    operacao: str | None = None
    produto: str = ""
    lote: str = ""
    motivo: str | None = None        # código de defeito (mesma lista da RNC)
    origem: str | None = None
    motivo_tipo: str | None = None   # "Qualidade" ou "Venda" (por que o material voltou)
    descricao: str = ""
    pdf: str | None = None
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
    rnc_id: int | None = None     # só nas devoluções antigas (ligadas a uma RNC)
    excluida_em: datetime.datetime | None = None
    excluida_por: str = ""

    # Para os indicadores tratarem a devolução como a RNC (data, defeito).
    @property
    def chegada(self) -> datetime.datetime | None:
        return (datetime.datetime.combine(self.recebida_em, datetime.time())
                if self.recebida_em else None)

    @property
    def defeito(self) -> str | None:
        return self.motivo


def numero_por_extenso(numero: str) -> str:
    """"003/26" → "RRDM 003/26" (vazio fica vazio)."""
    return f"{PREFIXO} {numero}" if numero else ""


def soma_liquido(pesagens: list[Pesagem]) -> float | None:
    valores = [p.liquido_kg for p in pesagens if p.liquido_kg is not None]
    return sum(valores) if valores else None


def conferir(devolucao: Devolucao) -> list[str]:
    """Erros (vermelho): número fora do formato e números impossíveis. Pode salvar em branco
    (pedido de 2026-12-02); o que falta vira aviso amarelo em `avisos`."""
    erros = []
    if devolucao.numero.strip() and separar(devolucao.numero) is None:
        erros.append("Número da RRDM: use NNN/AA (ex.: 015/26).")
    if devolucao.motivo_tipo is not None and devolucao.motivo_tipo not in MOTIVOS_RRDM:
        erros.append("Tipo de motivo desconhecido (Qualidade ou Venda).")
    if devolucao.motivo is not None and devolucao.motivo not in dict(DEFEITOS):
        erros.append("Motivo desconhecido.")
    if devolucao.origem is not None and devolucao.origem not in ORIGENS:
        erros.append("Origem desconhecida.")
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
    lista = []
    soma = soma_liquido(devolucao.pesagens)
    if soma is not None and devolucao.quantidade_kg is not None \
            and abs(soma - devolucao.quantidade_kg) > 0.0005:
        lista.append(f"A soma do peso líquido ({kg_para_tela(soma)} kg) é diferente da "
                     f"quantidade ({kg_para_tela(devolucao.quantidade_kg)} kg).")
    faltam = [nome for nome, valor in (("cliente", devolucao.cliente.strip()),
                                       ("motivo", devolucao.motivo),
                                       ("tipo do motivo", devolucao.motivo_tipo),
                                       ("quantidade", devolucao.quantidade_kg)) if not valor]
    if faltam:
        lista.append(f"Falta preencher: {', '.join(faltam)} "
                     "(dá para salvar assim e completar depois).")
    return lista
