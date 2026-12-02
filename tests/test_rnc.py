"""Fase 0.2: numeração, conferência e gravação das RNCs (dados fictícios)."""

import datetime

import pytest

from gestao_rnc.dados.repositorio import ErroDeValidacao, Repositorio
from gestao_rnc.regras.codigos import defeito_por_extenso, familia
from gestao_rnc.regras.numeracao import proximo_numero
from gestao_rnc.regras.padronizacao import grafias_preferidas
from gestao_rnc.regras.rnc import (
    Rnc,
    conferir,
    data_hora_do_texto,
    kg_do_texto,
    kg_para_tela,
    pendencias,
)

CHEGADA = datetime.datetime(2026, 11, 25, 9, 30)


def rnc(**mudar) -> Rnc:
    dados = dict(numero="", chegada=CHEGADA, cliente="Cliente Alfa", defeito="SUP-01",
                 origem="Processo MG", detectado_por="Cliente", operacao="Venda",
                 quantidade_kg=1500.0, disposicao="Retrabalho")
    dados.update(mudar)
    return Rnc(**dados)


@pytest.fixture
def repo(tmp_path):
    with Repositorio.abrir(tmp_path / "gestao_rnc.db") as repositorio:
        yield repositorio


# ---------------------------------------------------------------- numeração

def test_numero_continua_o_papel_e_recomeca_no_ano_novo():
    assert proximo_numero([], 2026, "128/26") == "128/26"
    assert proximo_numero(["128/26", "129/26"], 2026, "128/26") == "130/26"
    assert proximo_numero(["130/26"], 2027, "128/26") == "001/27"
    assert proximo_numero([], 2026) == "001/26"
    assert proximo_numero(["texto errado"], 2026) == "001/26"


# ---------------------------------------------------------------- conferência

def test_nada_e_obrigatorio():
    assert conferir(rnc(defeito=None, origem=None, detectado_por=None, operacao=None,
                        quantidade_kg=None, disposicao=None)) == []
    assert conferir(rnc(cliente="  ", chegada=None)) == []   # só vira aviso amarelo
    assert pendencias(rnc(cliente="  ")) == ["cliente / fornecedor"]


def test_aprovacao_aceita_so_as_respostas_certas():
    assert conferir(rnc(aprov_seguida="sim", aprov_nova_rncp="nao", aprov_produto="na")) == []
    assert conferir(rnc(aprov_produto="talvez")) == ["Produto aprovado?: resposta desconhecida."]
    assert conferir(rnc(aprov_nova_rncp="na")) == ["Nova RNCP?: resposta desconhecida."]


def test_falta_preencher_vira_so_aviso():
    assert pendencias(rnc()) == []
    assert pendencias(rnc(defeito=None, origem=None)) == ["defeito", "origem"]


def test_numeros_impossiveis_sao_erro():
    assert "Quantidade não pode ser negativa." in conferir(rnc(quantidade_kg=-1))
    assert ("Aprovada + reprovada passa da quantidade total."
            in conferir(rnc(quantidade_kg=100, aprovada_kg=60, reprovada_kg=50)))
    assert conferir(rnc(quantidade_kg=100, aprovada_kg=60, reprovada_kg=40)) == []


def test_textos_de_kg_data_e_codigos():
    assert kg_para_tela(13360) == "13.360"
    assert kg_para_tela(1792.5) == "1.792,5"
    assert kg_do_texto("13.360") == 13360
    assert kg_do_texto("1.792,5") == 1792.5
    assert kg_do_texto("") is None
    with pytest.raises(ValueError):
        kg_do_texto("abc")
    assert data_hora_do_texto("25/11/2026 09:30") == CHEGADA
    assert data_hora_do_texto("31/02/2026") is None
    assert defeito_por_extenso("SUP-01") == "SUP-01 Oxidação"
    assert familia("DIM-02") == "Dimensional"


def test_nome_com_a_grafia_da_maioria():
    assert grafias_preferidas(["Cliente Alfa", "cliente alfa", "Cliente  Alfa"]) == {
        "cliente alfa": "Cliente Alfa"}


# ---------------------------------------------------------------- banco

def test_incluir_alterar_e_listar(repo):
    repo.definir_numero_inicial("128/26")
    assert repo.proximo_numero(2026) == "128/26"
    primeira = repo.incluir_rnc(rnc(numero="128/26"))
    assert primeira.numero == "128/26"
    # Outro computador já usou o número: pega o próximo livre.
    segunda = repo.incluir_rnc(rnc(numero="128/26", cliente="Fornecedor Gama"))
    assert segunda.numero == "129/26"
    segunda.descricao = "Risco na face superior"
    repo.alterar_rnc(segunda)
    assert repo.obter_rnc(segunda.id).descricao == "Risco na face superior"
    assert [r.numero for r in repo.listar_rncs()] == ["129/26", "128/26"]
    assert repo.nomes_usados() == ["Cliente Alfa", "Fornecedor Gama"]


def test_gravar_com_erro_e_recusado(repo):
    with pytest.raises(ErroDeValidacao):
        repo.incluir_rnc(rnc(numero="abc"))
    repo.modo_consulta = True
    with pytest.raises(ErroDeValidacao):
        repo.incluir_rnc(rnc())


def test_lixeira_restaura_e_numero_nao_se_repete(repo):
    feita = repo.incluir_rnc(rnc())
    repo.excluir_rnc(feita.id, "ana")
    assert repo.listar_rncs() == []
    assert repo.listar_rncs(lixeira=True)[0].excluida_por == "ana"
    assert repo.proximo_numero(2026) == "002/26"  # a da Lixeira também conta
    repo.restaurar_rnc(feita.id)
    assert len(repo.listar_rncs()) == 1
    repo.excluir_rnc_permanente(feita.id)  # fora da Lixeira: não apaga
    assert len(repo.listar_rncs()) == 1
    repo.excluir_rnc(feita.id, "ana")
    repo.excluir_rnc_permanente(feita.id)
    assert repo.listar_rncs(lixeira=True) == []


def test_pdf_copiado_para_a_pasta_da_rede(repo, tmp_path):
    with pytest.raises(ErroDeValidacao):
        repo.copiar_pdf(tmp_path / "x.pdf", "128/26")
    repo.definir_pasta_pdfs(str(tmp_path / "rede"))
    escaneado = tmp_path / "scan001.pdf"
    escaneado.write_bytes(b"%PDF-1.4 ficticio")
    destino = repo.copiar_pdf(escaneado, "128/26")
    assert destino.endswith("2026\\RNC_128-26.pdf") or destino.endswith("2026/RNC_128-26.pdf")
    assert (tmp_path / "rede" / "2026" / "RNC_128-26.pdf").read_bytes() == b"%PDF-1.4 ficticio"
