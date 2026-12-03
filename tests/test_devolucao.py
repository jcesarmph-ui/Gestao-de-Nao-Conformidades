"""Devolução (RRDM), registro próprio desde a 1.2.0: regras e banco (dados fictícios)."""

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
    total_bruto,
)
from gestao_rnc.regras.rnc import Rnc

AGORA = datetime.datetime(2026, 11, 25, 9, 30)


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio  # sem configurar: a RRDM começa em 001


def _dev(**mudar) -> Devolucao:
    dados = dict(cliente="Cliente Alfa", recebida_em=datetime.date(2026, 11, 25))
    dados.update(mudar)
    return Devolucao(**dados)


def test_liquido_e_soma():
    linhas = [Pesagem("NF 1", "OF 1", 1000, 40), Pesagem("NF 2", "", 500)]
    assert linhas[0].liquido_kg == 960 and linhas[1].liquido_kg == 500
    assert soma_liquido(linhas) == 1460
    assert soma_liquido([Pesagem()]) is None
    assert numero_por_extenso("003/26") == "RRDM 003/26"


def test_totais_da_pesagem_e_sem_limite_de_linhas():
    pesagens = [Pesagem(bruto_kg=1000, tara_kg=40)] + [Pesagem(bruto_kg=100)] * 9
    devolucao = _dev(pesagens=pesagens)
    assert conferir(devolucao) == []           # mais de 4 linhas é permitido
    assert total_bruto(pesagens) == 1900 and soma_liquido(pesagens) == 1860


def test_pesos_impossiveis_sao_erro():
    erros = conferir(_dev(quantidade_kg=-1, pesagens=[
        Pesagem(bruto_kg=10, tara_kg=20), Pesagem(tara_kg=5), Pesagem(bruto_kg=-3)]))
    assert erros == ["Quantidade não pode ser negativa.",
                     "Linha 1 da pesagem: a tara passa do peso bruto.",
                     "Linha 2 da pesagem: falta o peso bruto.",
                     "Linha 3 da pesagem: peso negativo."]
    assert conferir(_dev(pesagens=[Pesagem(bruto_kg=1)] * 5)) == []   # sem limite de linhas


def test_pode_salvar_em_branco_e_faltando_vira_aviso():
    assert conferir(Devolucao()) == []                       # sem travas (pedido de 2026-12-02)
    assert "cliente" in avisos(Devolucao())[0] and "motivo" in avisos(Devolucao())[0]
    assert conferir(_dev(motivo_tipo="Outro")) == [
        "Tipo de motivo desconhecido (Qualidade ou Venda)."]
    assert conferir(_dev(motivo_tipo="Venda")) == []
    assert conferir(_dev(numero="15/26")) == []
    assert conferir(_dev(numero="abc")) == ["Número da RRDM: use NNN/AA (ex.: 015/26)."]


def test_gravar_numerar_e_alterar(repo):
    assert repo.proximo_rrdm(2026) == "001/26"
    devolucao = repo.salvar_devolucao(_dev(
        quantidade_kg=1460, lote="MG-20123",
        pesagens=[Pesagem("NF 1", "OF 1", 1000, 40), Pesagem(), Pesagem("NF 2", "", 500)],
        fat_estorno=True, lancado_por="ana"), AGORA)
    assert devolucao.numero == "001/26" and devolucao.id
    lida = repo.obter_devolucao(devolucao.id)
    assert [p.nf_mg for p in lida.pesagens] == ["NF 1", "NF 2"]  # linha vazia não grava
    assert lida.fat_estorno and lida.cliente == "Cliente Alfa" and lida.lote == "MG-20123"
    lida.analise = "Oxidação confirmada"
    repo.salvar_devolucao(lida)
    assert repo.obter_devolucao(devolucao.id).analise == "Oxidação confirmada"
    assert repo.salvar_devolucao(_dev(), AGORA).numero == "002/26"
    assert {d.numero for d in repo.listar_devolucoes()} == {"001/26", "002/26"}


def test_numero_inicial_pode_ser_trocado(repo):
    repo.definir_numero_inicial("010/26", "numero_inicial_rrdm")
    assert repo.proximo_rrdm(2026) == "010/26"
    assert repo.proximo_rrdm(2027) == "001/27"


def test_numero_digitado_e_numero_repetido(repo):
    repo.salvar_devolucao(_dev(numero="015/26"), AGORA, numero_digitado=True)
    assert repo.proximo_rrdm(2026) == "016/26"
    with pytest.raises(ErroDeValidacao):   # digitado e repetido: recusa
        repo.salvar_devolucao(_dev(numero="015/26"), AGORA, numero_digitado=True)
    outra = repo.salvar_devolucao(_dev(numero="015/26"), AGORA)   # sugerido e repetido: próximo
    assert outra.numero == "016/26"
    outra.numero = "015/26"   # mudar uma existente para um número já usado
    with pytest.raises(ErroDeValidacao):
        repo.salvar_devolucao(outra)


def test_lixeira_da_devolucao(repo):
    d = repo.salvar_devolucao(_dev(pesagens=[Pesagem(bruto_kg=10)]), AGORA)
    repo.excluir_devolucao(d.id, "ana", AGORA)
    assert repo.listar_devolucoes() == []
    assert [x.excluida_por for x in repo.listar_devolucoes(lixeira=True)] == ["ana"]
    assert repo.proximo_rrdm(2026) == "002/26"   # o número da Lixeira não volta
    repo.restaurar_devolucao(d.id)
    assert repo.obter_devolucao(d.id).excluida_em is None
    repo.excluir_devolucao_permanente(d.id)   # fora da Lixeira: não apaga
    assert repo.obter_devolucao(d.id) is not None
    repo.excluir_devolucao(d.id, "ana", AGORA)
    repo.excluir_devolucao_permanente(d.id)
    assert repo.obter_devolucao(d.id) is None


def test_clientes_da_devolucao_entram_nas_sugestoes(repo):
    repo.salvar_devolucao(_dev(cliente="Cliente Zeta"), AGORA)
    assert "Cliente Zeta" in repo.nomes_usados()


def test_banco_da_versao_6_converte_a_devolucao(tmp_path):
    caminho = tmp_path / "v6.db"
    with Repositorio.abrir(caminho) as repo:
        rnc = repo.incluir_rnc(Rnc(numero="", chegada=AGORA, cliente="Cliente Beta",
                                   lote="MG-20001"))
    # volta o banco para o desenho da versão 6 (devolução ligada à RNC)
    conexao = conectar(caminho)
    conexao.executescript("""
        DROP TABLE devolucao_pesagem; DROP TABLE devolucao;
        CREATE TABLE devolucao (id INTEGER PRIMARY KEY,
            rnc_id INTEGER NOT NULL UNIQUE REFERENCES rnc(id), numero TEXT NOT NULL UNIQUE,
            nf_cliente TEXT, quantidade_kg REAL, recebida_em TEXT, autorizado_por TEXT,
            motorista TEXT, analise TEXT, analise_responsavel TEXT, analise_data TEXT,
            disposicao_diretoria TEXT, disposicao_responsavel TEXT, disposicao_data TEXT,
            fat_entrada_nf INTEGER NOT NULL DEFAULT 0, fat_novos_lotes INTEGER NOT NULL DEFAULT 0,
            fat_estorno INTEGER NOT NULL DEFAULT 0, fat_sefaz INTEGER NOT NULL DEFAULT 0,
            faturamento_responsavel TEXT, faturamento_data TEXT, comentarios_financeiro TEXT,
            lancado_por TEXT, criado_em TEXT NOT NULL, versao INTEGER NOT NULL DEFAULT 0,
            alterado_por TEXT DEFAULT '', alterado_em TEXT DEFAULT '');
        CREATE TABLE devolucao_pesagem (
            devolucao_id INTEGER NOT NULL REFERENCES devolucao(id) ON DELETE CASCADE,
            ordem INTEGER NOT NULL, nf_mg TEXT, vol_of TEXT, bruto_kg REAL, tara_kg REAL,
            PRIMARY KEY (devolucao_id, ordem));
        UPDATE metadados SET valor = '6' WHERE chave = 'versao_esquema';
    """)
    conexao.execute(
        "INSERT INTO devolucao (id, rnc_id, numero, quantidade_kg, criado_em) "
        "VALUES (7, ?, '003/26', 960, '2026-11-25T09:40:00')", (rnc.id,))
    conexao.execute("INSERT INTO devolucao_pesagem VALUES (7, 0, 'NF 1', '', 1000, 40)")
    conexao.commit()
    conexao.close()
    with Repositorio.abrir(caminho) as repo:
        d = repo.obter_devolucao(7)
        assert d.numero == "003/26" and d.cliente == "Cliente Beta" and d.lote == "MG-20001"
        assert d.recebida_em == AGORA.date() and d.rnc_id == rnc.id
        assert [p.nf_mg for p in d.pesagens] == ["NF 1"]
        assert repo.proximo_rrdm(2026) == "004/26"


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
    assert versao(conexao) >= 3
    conexao.close()
    with Repositorio.abrir(caminho) as repo:
        assert repo.listar_rncs()[0].nf == ""


def test_banco_com_pesagem_apontando_para_devolucao_v6_e_consertado(tmp_path):
    """Defeito real (2026-12-03): a conversão 6 → 7 deixou a `devolucao_pesagem` apontando
    para `devolucao_v6` (apagada) e nenhuma RRDM gravava."""
    caminho = tmp_path / "quebrado.db"
    with Repositorio.abrir(caminho):
        pass
    conexao = sqlite3.connect(caminho)
    conexao.executescript("""
        PRAGMA foreign_keys = OFF;
        DROP TABLE devolucao_pesagem;
        CREATE TABLE devolucao_pesagem (
            devolucao_id INTEGER NOT NULL REFERENCES "devolucao_v6"(id) ON DELETE CASCADE,
            ordem INTEGER NOT NULL, nf_mg TEXT, vol_of TEXT, bruto_kg REAL, tara_kg REAL,
            PRIMARY KEY (devolucao_id, ordem));
    """)
    conexao.close()
    with Repositorio.abrir(caminho) as repo:
        devolucao = repo.salvar_devolucao(Devolucao(
            numero="", cliente="Cliente Alfa", pesagens=[Pesagem(bruto_kg=100, tara_kg=10)]))
        assert repo.obter_devolucao(devolucao.id).pesagens[0].liquido_kg == 90
        assert not repo._conexao.execute(
            "SELECT 1 FROM sqlite_master WHERE sql LIKE '%devolucao_v6%'").fetchall()
