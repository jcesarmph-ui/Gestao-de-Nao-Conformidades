"""Lição aprendida — fase 0.5.

Lição aprendida = o que a empresa aprendeu com um problema, escrito de um jeito que qualquer
pessoa entenda, para não errar de novo (IATF 16949 10.3.1 — melhoria contínua). Pode nascer de
uma ação corretiva (botão no D8, já preenchida) ou ser lançada sozinha. Ao lançar uma RNC com o
mesmo defeito, a ficha mostra as lições daquele defeito. Só o título é obrigatório.
"""

import datetime
from dataclasses import dataclass

from gestao_rnc.regras.acao_corretiva import AcaoCorretiva
from gestao_rnc.regras.codigos import DEFEITOS

AJUDA = ("Lição aprendida: escreva o que aconteceu, por quê e o que mudou, em palavras simples. "
         "Ela aparece para quem lançar uma RNC com o mesmo defeito.")


@dataclass
class Licao:
    titulo: str = ""
    defeito: str | None = None
    acao_id: int | None = None
    data: datetime.date | None = None
    o_que_aconteceu: str = ""
    causa: str = ""
    aprendizado: str = ""
    o_que_mudou: str = ""
    autor: str = ""
    criado_em: datetime.datetime | None = None
    versao: int = 0               # sobe a cada gravação (aviso de duas pessoas na mesma ficha)
    alterado_por: str = ""        # quem salvou por último ("usuário - PC")
    alterado_em: str = ""         # quando (dd/mm/aaaa hh:mm)
    id: int | None = None
    excluida_em: datetime.datetime | None = None
    excluida_por: str | None = None


def conferir(licao: Licao) -> list[str]:
    erros = []
    if not licao.titulo.strip():
        erros.append("Falta o título da lição.")
    if licao.defeito is not None and licao.defeito not in dict(DEFEITOS):
        erros.append("Defeito desconhecido.")
    return erros


def pendencias(licao: Licao) -> list[str]:
    faltas = []
    if not licao.aprendizado.strip():
        faltas.append("o que aprendemos")
    if not licao.defeito:
        faltas.append("defeito (sem ele a lição não aparece nas RNCs)")
    return faltas


def da_acao(acao: AcaoCorretiva, defeito: str | None, autor: str,
            hoje: datetime.date) -> Licao:
    """Lição nova já preenchida com o que a ação corretiva tem."""
    causas = [c for c in (acao.causa_ocorrencia.strip(), acao.causa_deteccao.strip()) if c]
    mudou = [t.descricao.strip() for t in acao.tarefas if t.descricao.strip()]
    if acao.padronizar_texto.strip():
        mudou.append(acao.padronizar_texto.strip())
    return Licao(titulo=acao.titulo.strip(), defeito=defeito, acao_id=acao.id, data=hoje,
                 o_que_aconteceu=acao.problema.strip(), causa="\n".join(causas),
                 o_que_mudou="\n".join(f"• {m}" for m in mudou), autor=autor)
