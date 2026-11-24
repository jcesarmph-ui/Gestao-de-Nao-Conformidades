"""Fase 0.3: ficha da devolução (RQ66) — regras e banco (dados fictícios)."""

import datetime
import sqlite3

import pytest

from gestao_rnc.dados.esquema import conectar, criar_tabelas, versao
from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.regras.devolucao import (
    Devolucao,
    Pesagem,
    avisos,
    conferir,
    numero_por_extenso,
    soma_liquido,
)
from gestao_rnc.regras.rnc import Rnc

AGORA = datetime.datetime(2026, 11, 25, 9, 30)


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio  # sem configurar: começa no padrão 003/26


def _rnc(repo, **mudar):
    dados = dict(numero="", chegada=AGORA, cliente="Cliente Alfa", teve_devolucao=True)
    dados.update(mudar)
    return repo.incluir_rnc(Rnc(**dados))


def test_liquido_e_soma():
    linhas = [Pesagem("NF 1", "OF 1", 1000, 40), Pesagem("NF 2", "", 500)]
    assert linhas[0].liquido_kg == 960 and linhas[1].liquido_kg == 500
    assert soma_liquido(linhas) == 1460
    assert soma_liquido([Pesagem()]) is None
    assert numero_por_extenso("003/26") == "RRDM 003/26"


def test_soma_diferente_e_so_aviso():
    devolucao = Devolucao(rnc_id=1, quantidade_kg=1500,
                          pesagens=[Pesagem(bruto_kg=1000, tara_kg=40)])
    assert conferir(devolucao) == []
    assert "960" in avisos(devolucao)[0] and "1.500" in avisos(devolucao)[0]
    devolucao.quantidade_kg = 960
    assert avisos(devolucao) == []


def test_pesos_impossiveis_sao_erro():
    erros = conferir(Devolucao(rnc_id=1, quantidade_kg=-1, pesagens=[
        Pesagem(bruto_kg=10, tara_kg=20), Pesagem(tara_kg=5), Pesagem(bruto_kg=-3)]))
    assert erros == ["Quantidade não pode ser negativa.",
                     "Linha 1 da pesagem: a tara passa do peso bruto.",
                     "Linha 2 da pesagem: falta o peso bruto.",
                     "Linha 3 da pesagem: peso negativo."]
    cheia = Devolucao(rnc_id=1, pesagens=[Pesagem(bruto_kg=1)] * 5)
    assert "No máximo 4 linhas de notas e pesagem." in conferir(cheia)


def test_gravar_numerar_e_alterar(repo):
    rnc = _rnc(repo, nf="12345", of="OF-900")
    assert repo.obter_rnc(rnc.id).nf == "12345" and repo.obter_rnc(rnc.id).of == "OF-900"
    assert repo.proximo_rrdm(2026) == "003/26"
    devolucao = repo.salvar_devolucao(Devolucao(
        rnc_id=rnc.id, quantidade_kg=1460, recebida_em=datetime.date(2026, 11, 25),
        pesagens=[Pesagem("NF 1", "OF 1", 1000, 40), Pesagem(), Pesagem("NF 2", "", 500)],
        fat_estorno=True, lancado_por="ana"))
    assert devolucao.numero == "003/26"
    lida = repo.obter_devolucao(rnc.id)
    assert [p.nf_mg for p in lida.pesagens] == ["NF 1", "NF 2"]  # linha vazia não grava
    assert lida.fat_estorno and lida.recebida_em == datetime.date(2026, 11, 25)
    lida.analise = "Oxidação confirmada"
    repo.salvar_devolucao(lida)
    assert repo.obter_devolucao(rnc.id).analise == "Oxidação confirmada"
    assert repo.numeros_rrdm() == {rnc.id: "003/26"}
    segunda = repo.salvar_devolucao(Devolucao(rnc_id=_rnc(repo).id))
    assert segunda.numero == "004/26"


def test_numero_inicial_pode_ser_trocado(repo):
    repo.definir_numero_inicial("010/26", "numero_inicial_rrdm")
    assert repo.proximo_rrdm(2026) == "010/26"
    assert repo.proximo_rrdm(2027) == "001/27"


def test_uma_devolucao_por_rnc_e_precisa_de_rnc(repo):
    rnc = _rnc(repo)
    repo.salvar_devolucao(Devolucao(rnc_id=rnc.id))
    with pytest.raises(sqlite3.IntegrityError):
        repo.salvar_devolucao(Devolucao(rnc_id=rnc.id))
    with pytest.raises(ErroDeValidacao):
        repo.salvar_devolucao(Devolucao(rnc_id=999))


def test_lixeira_leva_e_traz_a_devolucao(repo):
    rnc = _rnc(repo)
    repo.salvar_devolucao(Devolucao(rnc_id=rnc.id, pesagens=[Pesagem(bruto_kg=10)]))
    repo.excluir_rnc(rnc.id, "ana")
    repo.restaurar_rnc(rnc.id)
    assert repo.obter_devolucao(rnc.id) is not None
    repo.excluir_rnc(rnc.id, "ana")
    repo.excluir_rnc_permanente(rnc.id)
    assert repo.obter_devolucao(rnc.id) is None
    assert repo.numeros_rrdm() == {}


def test_banco_da_versao_2_ganha_nf_e_of(tmp_path):
    caminho = tmp_path / "velho.db"
    conexao = conectar(caminho)
    conexao.executescript("""
        CREATE TABLE metadados (chave TEXT PRIMARY KEY, valor TEXT);
        INSERT INTO metadados VALUES ('versao_esquema', '2');
        CREATE TABLE rnc (id INTEGER PRIMARY KEY, numero TEXT NOT NULL UNIQUE,
            chegada TEXT NOT NULL, cliente_parado INTEGER NOT NULL DEFAULT 0,
            cliente TEXT NOT NULL, operacao TEXT, produto TEXT, lote TEXT, quantidade_kg REAL,
            detectado_por TEXT, origem TEXT, defeito TEXT, descricao TEXT, disposicao TEXT,
            aprovada_kg REAL, reprovada_kg REAL, teve_devolucao INTEGER NOT NULL DEFAULT 0,
            pdf TEXT, lancado_por TEXT, criado_em TEXT NOT NULL, excluida_em TEXT,
            excluida_por TEXT);
        INSERT INTO rnc (numero, chegada, cliente, criado_em)
            VALUES ('128/26', '2026-11-25T09:30', 'Cliente Alfa', '2026-11-25T09:31:00');
    """)
    with conexao:
        criar_tabelas(conexao)
    assert versao(conexao) == 3
    conexao.close()
    with Repositorio.abrir(caminho) as repo:
        assert repo.listar_rncs()[0].nf == ""
