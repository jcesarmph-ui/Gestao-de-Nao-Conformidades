"""Ação corretiva no método 8D (base: RQ22 rev.02) — fase 0.4.

Ação corretiva = descobrir a CAUSA RAIZ (o motivo de verdade) de um problema e agir para ele não
voltar. Uma ação pode juntar várias RNCs (ex.: 4 oxidações do mesmo cliente). Número próprio
AC NNN/AA (mesma regra da RNC). Poucas travas (pedido de 2026-11-24): nada é obrigatório além do
vínculo com pelo menos uma RNC; o que faltar vira aviso amarelo, sem impedir salvar nem encerrar.

As 8 disciplinas (D = disciplina, cada passo do método):
D1 problema e abrangência · D2 equipe · D3 contenção (24 h) · D4 onde falhou · D5 causa raiz
(Ishikawa 6M e 5 Porquês, de ocorrência e de detecção) · D6 ações · D7 padronizar · D8 eficácia.
"""

import datetime
from dataclasses import dataclass, field

from gestao_rnc.regras.padronizacao import chave

PREFIXO = "AC"
NUMERO_INICIAL = "001/26"
PRAZO_CONTENCAO = datetime.timedelta(hours=24)
DIAS_EFICACIA = 90          # RQ21: eficácia verificada em 90 dias
LOTES_EFICACIA = 3          # RQ22: mínimo 3 lotes seguintes sem o problema
QUANTOS_PORQUES = 5

# Regra para SUGERIR abrir (aceita pelo usuário em 2026-11-24): mesmo defeito 3 vezes no mesmo
# cliente em 90 dias, ou qualquer RNC detectada pelo cliente. Só sugestão (aviso amarelo).
REPETICOES_PARA_SUGERIR = 3
JANELA_REPETICAO = datetime.timedelta(days=90)

# Os 6M do Ishikawa (diagrama "espinha de peixe"): seis famílias de causa.
SEIS_M = [
    ("Método", "O jeito de fazer: procedimento, instrução, sequência, FIFO."),
    ("Máquina", "Equipamentos: máquina de corte, ponte rolante, empilhadeira."),
    ("Mão de obra", "Pessoas: treinamento, atenção, quantidade de gente."),
    ("Material", "A matéria-prima: bobina, chapa, embalagem, plástico, óleo."),
    ("Meio ambiente", "O lugar: umidade, chuva, goteira, temperatura, tempo parado."),
    ("Medição", "Como se mede/inspeciona: instrumento, critério, frequência."),
]

ETAPAS_FALHA = ["Cliente", "Trânsito", "Processo MG", "Estoque", "Fornecedor"]
TIPOS_ACAO = ["Contenção", "Corretiva", "Preventiva"]
PADRONIZAR = [
    ("procedimento", "Procedimento"),
    ("instrucao", "Instrução de trabalho (IT)"),
    ("formularios", "Formulários"),
    ("plano_controle", "Plano de controle"),
    ("pfmea", "PFMEA (análise de riscos do processo)"),
    ("treinamento", "Treinamento"),
    ("poka_yoke", "Poka-yoke (dispositivo à prova de erro)"),
]
RESULTADOS_EFICACIA = ["Eficaz", "Não eficaz"]

AJUDA = {
    "D1": "Descreva o problema como um fato: o quê, onde, quando, quanto. Abrangência: o mesmo "
          "problema pode estar em outro produto, lote ou cliente?",
    "D2": "Quem vai trabalhar na solução. Pessoas de áreas diferentes enxergam causas diferentes.",
    "D3": "Contenção = o que se faz JÁ para proteger o cliente (separar, inspecionar o estoque, "
          "trocar o material) enquanto a causa raiz não é achada. Prazo: 24 h.",
    "D4": "Em que etapa o problema nasceu e em qual deveria ter sido pego.",
    "D5": "Causa raiz = o motivo de verdade, que, se eliminado, faz o problema não voltar. "
          "Ocorrência: por que aconteceu. Detecção: por que ninguém percebeu antes de sair.",
    "D6": "Ações para eliminar a causa raiz, cada uma com responsável e prazo.",
    "D7": "Padronizar = mudar os documentos e o jeito de trabalhar para a solução ficar "
          "permanente (e valer para produtos/processos parecidos).",
    "D8": f"Eficácia: conferir se o problema não voltou — mínimo {LOTES_EFICACIA} lotes "
          f"seguintes ou {DIAS_EFICACIA} dias. Só então encerrar.",
    "porques": "5 Porquês: pergunte \"por quê?\" à resposta anterior até chegar a algo que se "
               "possa corrigir (normalmente 5 vezes).",
    "ishikawa": "Ishikawa (espinha de peixe): escreva as causas possíveis em cada família (6M). "
                "Depois, confira quais são verdade.",
}


@dataclass
class Tarefa:
    """Uma ação do D6."""

    descricao: str = ""
    tipo: str | None = None
    responsavel: str = ""
    prazo: datetime.date | None = None
    custo: float | None = None
    concluida_em: datetime.date | None = None

    def vazia(self) -> bool:
        return not (self.descricao.strip() or self.responsavel.strip() or self.prazo
                    or self.custo is not None or self.concluida_em)


@dataclass
class AcaoCorretiva:
    rnc_ids: list[int] = field(default_factory=list)
    numero: str = ""
    aberta_em: datetime.datetime | None = None
    titulo: str = ""
    # D1
    problema: str = ""
    abrangencia: str = ""
    # D2
    equipe: list[str] = field(default_factory=list)
    # D3
    contencao: str = ""
    contencao_feita_em: datetime.datetime | None = None
    # D4
    etapa_ocorrencia: str | None = None
    etapa_deteccao: str | None = None
    modo_falha: str = ""
    # D5
    ishikawa: dict[str, list[str]] = field(default_factory=dict)
    porques_ocorrencia: list[str] = field(default_factory=list)
    porques_deteccao: list[str] = field(default_factory=list)
    causa_ocorrencia: str = ""
    causa_deteccao: str = ""
    # D6
    tarefas: list[Tarefa] = field(default_factory=list)
    # D7
    padronizar: list[str] = field(default_factory=list)
    padronizar_texto: str = ""
    # D8
    eficacia_texto: str = ""
    eficacia_resultado: str | None = None
    encerrada_em: datetime.date | None = None
    lancado_por: str = ""
    criado_em: datetime.datetime | None = None
    versao: int = 0               # sobe a cada gravação (aviso de duas pessoas na mesma ficha)
    alterado_por: str = ""        # quem salvou por último ("usuário - PC")
    alterado_em: str = ""         # quando (dd/mm/aaaa hh:mm)
    id: int | None = None
    excluida_em: datetime.datetime | None = None
    excluida_por: str | None = None


def numero_por_extenso(numero: str) -> str:
    return f"{PREFIXO} {numero}" if numero else ""


def prazo_contencao(acao: AcaoCorretiva) -> datetime.datetime | None:
    return acao.aberta_em + PRAZO_CONTENCAO if acao.aberta_em else None


def verificar_eficacia_em(acao: AcaoCorretiva) -> datetime.date | None:
    """Data para conferir a eficácia: 90 dias depois da última ação do D6 concluída (sem ações
    concluídas, 90 dias depois da abertura)."""
    concluidas = [t.concluida_em for t in acao.tarefas if t.concluida_em]
    base = max(concluidas) if concluidas else (acao.aberta_em.date() if acao.aberta_em else None)
    return base + datetime.timedelta(days=DIAS_EFICACIA) if base else None


def situacao(acao: AcaoCorretiva) -> str:
    """Em que passo está (para a lista): o primeiro D sem nada, ou Encerrada."""
    if acao.encerrada_em:
        return "Encerrada"
    if not acao.contencao.strip():
        return "D3 — contenção"
    if not (acao.causa_ocorrencia.strip() or acao.causa_deteccao.strip()):
        return "D5 — causa raiz"
    if not [t for t in acao.tarefas if not t.vazia()]:
        return "D6 — ações"
    if any(not t.concluida_em for t in acao.tarefas if not t.vazia()):
        return "D6 — ações em andamento"
    return "D8 — verificar eficácia"


def conferir(acao: AcaoCorretiva) -> list[str]:
    """Erros (vermelho): só o vínculo com a RNC e valores impossíveis."""
    erros = []
    if not acao.rnc_ids:
        erros.append("A ação corretiva precisa de pelo menos uma RNC.")
    for etapa in (acao.etapa_ocorrencia, acao.etapa_deteccao):
        if etapa is not None and etapa not in ETAPAS_FALHA:
            erros.append("Etapa desconhecida no D4.")
    for nome in acao.ishikawa:
        if nome not in dict(SEIS_M):
            erros.append(f"Família do Ishikawa desconhecida: {nome}.")
    for numero, tarefa in enumerate(acao.tarefas, 1):
        if tarefa.custo is not None and tarefa.custo < 0:
            erros.append(f"Ação {numero} do D6: custo negativo.")
        if tarefa.tipo is not None and tarefa.tipo not in TIPOS_ACAO:
            erros.append(f"Ação {numero} do D6: tipo desconhecido.")
    if acao.eficacia_resultado is not None and acao.eficacia_resultado not in RESULTADOS_EFICACIA:
        erros.append("Resultado da eficácia desconhecido.")
    if max(len(acao.porques_ocorrencia), len(acao.porques_deteccao)) > QUANTOS_PORQUES:
        erros.append(f"No máximo {QUANTOS_PORQUES} porquês.")
    return erros


def pendencias(acao: AcaoCorretiva) -> list[str]:
    """Avisos (amarelo) do que falta. Nunca impedem salvar nem encerrar."""
    faltas = []
    if not acao.problema.strip():
        faltas.append("D1: falta descrever o problema.")
    if not acao.equipe:
        faltas.append("D2: nenhuma pessoa na equipe.")
    if not acao.contencao.strip():
        faltas.append("D3: falta a contenção (prazo de 24 h).")
    if not (acao.causa_ocorrencia.strip() or acao.causa_deteccao.strip()):
        faltas.append("D5: falta a causa raiz.")
    tarefas = [t for t in acao.tarefas if not t.vazia()]
    if not tarefas:
        faltas.append("D6: nenhuma ação cadastrada.")
    for numero, tarefa in enumerate(tarefas, 1):
        if not tarefa.responsavel.strip() or tarefa.prazo is None:
            faltas.append(f"D6: a ação {numero} está sem responsável ou prazo.")
    if acao.encerrada_em and acao.eficacia_resultado is None:
        faltas.append("D8: encerrada sem dizer se a ação foi eficaz.")
    if acao.encerrada_em and acao.eficacia_resultado == "Não eficaz":
        faltas.append("D8: ação não eficaz — o normal é voltar ao D5 (abrir outra ação).")
    return faltas


def motivos_para_abrir(rnc, todas: list, ja_tem_acao: bool) -> list[str]:
    """Por que sugerir abrir uma ação corretiva para esta RNC (vazio = não sugerir).

    `todas` são as RNCs fora da Lixeira; conta o mesmo defeito no mesmo cliente (sem ligar
    para maiúsculas/acentos) com chegada até 90 dias antes ou depois desta.
    """
    if ja_tem_acao:
        return []
    motivos = []
    if rnc.detectado_por == "Cliente":
        motivos.append("o problema foi detectado pelo cliente (reclamação)")
    if rnc.defeito and rnc.chegada and rnc.cliente.strip():
        iguais = [r for r in todas
                  if r.defeito == rnc.defeito and chave(r.cliente) == chave(rnc.cliente)
                  and r.chegada and abs(r.chegada - rnc.chegada) <= JANELA_REPETICAO]
        if rnc.id is None:
            iguais.append(rnc)
        if len(iguais) >= REPETICOES_PARA_SUGERIR:
            motivos.append(f"o mesmo defeito apareceu {len(iguais)} vezes neste cliente em "
                           f"{JANELA_REPETICAO.days} dias")
    return motivos


def reincidencias_sem_acao(todas: list, com_acao: set) -> int:
    """Quantos problemas repetidos (mesmo cliente + mesmo defeito, 3× em 90 dias) estão sem ação.

    Conta o PROBLEMA, não cada RNC (pedido de 2026-11-30): 17 oxidações da mesma cliente
    contam como 1 reincidência, senão o número fica enorme e não ajuda a decidir.
    """
    return len({(chave(r.cliente), r.defeito) for r in todas
                if any("vezes" in m for m in motivos_para_abrir(r, todas, r.id in com_acao))})


def reais_para_tela(valor: float | None, com_rs: bool = False) -> str:
    """1350 → "1.350,00" (dinheiro sempre com centavos; padrão do usuário); None → ""."""
    if valor is None:
        return ""
    texto = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}" if com_rs else texto


def reais_do_texto(texto: str) -> float | None:
    """"R$ 1.350,00" ou "350" → número; vazio → None; inválido → ValueError."""
    texto = (texto or "").replace("R$", "").strip().replace(" ", "")
    if not texto:
        return None
    return float(texto.replace(".", "").replace(",", "."))


def custo_total(acao: AcaoCorretiva) -> float | None:
    valores = [t.custo for t in acao.tarefas if t.custo is not None]
    return sum(valores) if valores else None
