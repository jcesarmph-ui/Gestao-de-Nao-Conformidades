"""Prazo para avaliar o material (medir/inspecionar) — decidido em 2026-11-24.

4 horas úteis desde a chegada; 2 horas se o cliente estiver parado. Horário útil: segunda a
sexta, das 7h às 12h e das 13h às 17h (sábado, domingo e almoço não contam; feriados ainda não).
Chegada fora do expediente começa a contar no próximo início. É só informativo: não bloqueia nada.
"""

import datetime

TURNOS = ((datetime.time(7), datetime.time(12)), (datetime.time(13), datetime.time(17)))
HORAS_NORMAL = 4
HORAS_CLIENTE_PARADO = 2


def somar_horas_uteis(inicio: datetime.datetime, horas: float) -> datetime.datetime:
    """`inicio` + `horas` contando só o horário útil."""
    falta = datetime.timedelta(hours=horas)
    dia = inicio.date()
    momento = inicio
    while True:
        if dia.weekday() < 5:  # segunda (0) a sexta (4)
            for comeco, fim in TURNOS:
                de = max(momento, datetime.datetime.combine(dia, comeco))
                ate = datetime.datetime.combine(dia, fim)
                if de >= ate:
                    continue
                if de + falta <= ate:
                    return de + falta
                falta -= ate - de
        dia += datetime.timedelta(days=1)
        momento = datetime.datetime.combine(dia, datetime.time(0))


def prazo_avaliacao(chegada: datetime.datetime, cliente_parado: bool) -> datetime.datetime:
    """Até quando o material deve ser avaliado."""
    return somar_horas_uteis(chegada, HORAS_CLIENTE_PARADO if cliente_parado else HORAS_NORMAL)
