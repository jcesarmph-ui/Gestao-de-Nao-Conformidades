"""Prazo de avaliação: 4 h úteis (2 h com o cliente parado), seg–sex 7h–12h e 13h–17h."""

from datetime import datetime as D

from gestao_rnc.regras.prazos import prazo_avaliacao

# 27/11/2026 é sexta-feira.


def test_dentro_do_mesmo_turno():
    assert prazo_avaliacao(D(2026, 11, 25, 7, 0), False) == D(2026, 11, 25, 11, 0)


def test_pula_o_almoco():
    assert prazo_avaliacao(D(2026, 11, 25, 10, 0), False) == D(2026, 11, 25, 15, 0)


def test_sexta_a_tarde_termina_na_segunda():
    assert prazo_avaliacao(D(2026, 11, 27, 16, 30), False) == D(2026, 11, 30, 10, 30)


def test_cliente_parado_sao_duas_horas():
    assert prazo_avaliacao(D(2026, 11, 25, 15, 30), True) == D(2026, 11, 26, 7, 30)


def test_chegada_fora_do_expediente_comeca_no_proximo_inicio():
    assert prazo_avaliacao(D(2026, 11, 25, 19, 0), False) == D(2026, 11, 26, 11, 0)
    assert prazo_avaliacao(D(2026, 11, 28, 9, 0), True) == D(2026, 11, 30, 9, 0)  # sábado
    assert prazo_avaliacao(D(2026, 11, 25, 12, 30), True) == D(2026, 11, 25, 15, 0)  # almoço
    assert prazo_avaliacao(D(2026, 11, 25, 5, 0), True) == D(2026, 11, 25, 9, 0)
