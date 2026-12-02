"""Exportação para o Power BI (fase 0.6): tabelas em CSV, prontas para o Power Query.

- `rncs.csv`: uma linha por RNC (fora da Lixeira), com família do defeito, mês e a ação ligada.
- `devolucoes.csv`: uma linha por devolução (RRDM, fora da Lixeira), com motivo, família e mês.
- `acoes_corretivas.csv`: uma linha por ação, com a situação e os dias até encerrar.
- `acao_rnc.csv`: a ligação entre as duas (uma ação junta várias RNCs) — no Power BI vira o
  relacionamento entre as tabelas.

Formato pensado para o Power BI em português: separador ";", vírgula nos decimais, datas
aaaa-mm-dd (não dá para confundir dia com mês) e UTF-8 com BOM (acentos certos também no Excel).
"""

import csv
import datetime
from pathlib import Path

from gestao_rnc.dados.repositorio import Repositorio
from gestao_rnc.regras.acao_corretiva import custo_total, situacao, verificar_eficacia_em
from gestao_rnc.regras.codigos import DEFEITOS, familia
from gestao_rnc.regras.devolucao import soma_liquido

ARQUIVOS = ("rncs.csv", "devolucoes.csv", "acoes_corretivas.csv", "acao_rnc.csv")


def _numero(valor: float | None) -> str:
    return "" if valor is None else f"{valor:.3f}".rstrip("0").rstrip(".").replace(".", ",")


def _data(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, datetime.datetime):
        return f"{valor:%Y-%m-%d %H:%M}"
    return f"{valor:%Y-%m-%d}"


def _gravar(caminho: Path, cabecalho: list[str], linhas: list[list[str]]) -> None:
    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(cabecalho)
        escritor.writerows(linhas)


def exportar_power_bi(repo: Repositorio, pasta: Path) -> list[Path]:
    """Grava os quatro CSV em `pasta` (substituindo os anteriores) e devolve os caminhos."""
    pasta.mkdir(parents=True, exist_ok=True)
    nomes_defeito = dict(DEFEITOS)
    acoes = repo.listar_acoes()
    numero_acao = {a.id: a.numero for a in acoes}
    ligacoes = repo.acoes_da_rnc()

    linhas_rnc = []
    for r in repo.listar_rncs():
        linhas_rnc.append([
            r.numero, _data(r.chegada), f"{r.chegada:%Y-%m}" if r.chegada else "", r.cliente,
            r.operacao or "", r.produto, r.lote, _numero(r.quantidade_kg),
            r.defeito or "", nomes_defeito.get(r.defeito, ""),
            familia(r.defeito) if r.defeito else "", r.origem or "", r.detectado_por or "",
            "Sim" if r.detectado_por == "Cliente" else "Não", r.disposicao or "",
            _numero(r.aprovada_kg), _numero(r.reprovada_kg),
            r.nf, r.of,
            " / ".join(numero for _id, numero in ligacoes.get(r.id, [])),
            r.aprov_seguida or "", r.aprov_nova_rncp or "", r.aprov_produto or "",
        ])
    linhas_devolucao = []
    for d in repo.listar_devolucoes():
        liquido = soma_liquido(d.pesagens)
        linhas_devolucao.append([
            d.numero, _data(d.recebida_em), f"{d.recebida_em:%Y-%m}" if d.recebida_em else "",
            d.cliente, d.operacao or "", d.produto, d.lote, _numero(d.quantidade_kg),
            d.motivo or "", nomes_defeito.get(d.motivo, ""),
            familia(d.motivo) if d.motivo else "", d.origem or "", d.nf_cliente,
            _numero(liquido), d.disposicao_diretoria, d.autorizado_por, d.motivo_tipo or "",
        ])
    linhas_acao = []
    for a in acoes:
        dias = ((a.encerrada_em - a.aberta_em.date()).days
                if a.encerrada_em and a.aberta_em else None)
        linhas_acao.append([
            a.numero, a.titulo, _data(a.aberta_em), situacao(a), _data(a.encerrada_em),
            "" if dias is None else str(dias), _data(verificar_eficacia_em(a)),
            a.eficacia_resultado or "", a.causa_ocorrencia, a.causa_deteccao,
            _numero(custo_total(a)), str(len(a.rnc_ids)),
        ])
    numero_rnc = {r.id: r.numero for r in repo.listar_rncs()}
    linhas_ligacao = [[numero_acao[a.id], numero_rnc[i]] for a in acoes for i in a.rnc_ids
                      if i in numero_rnc]

    caminhos = [pasta / nome for nome in ARQUIVOS]
    _gravar(caminhos[0], [
        "RNC", "Chegada", "Mês", "Cliente/fornecedor", "Operação", "Produto", "Lote MG",
        "Quantidade (kg)", "Código do defeito", "Defeito", "Família", "Origem", "Detectado por",
        "Escape (cliente achou)", "Disposição", "Aprovada (kg)", "Reprovada (kg)",
        "NF", "OF", "Ação corretiva", "Disposição seguida (retrabalho)",
        "Nova RNCP (retrabalho)", "Produto aprovado (retrabalho)"], linhas_rnc)
    _gravar(caminhos[1], [
        "RRDM", "Recebida em", "Mês", "Cliente/fornecedor", "Operação", "Produto", "Lote MG",
        "Quantidade (kg)", "Código do motivo", "Motivo", "Família", "Origem", "NF do cliente",
        "Líquido pesado (kg)", "Disposição da diretoria", "Autorizado por", "Tipo do motivo"],
        linhas_devolucao)
    _gravar(caminhos[2], [
        "AC", "Título", "Aberta em", "Situação", "Encerrada em", "Dias até encerrar",
        "Verificar eficácia em", "Resultado da eficácia", "Causa (ocorrência)",
        "Causa (detecção)", "Custo (R$)", "Quantas RNCs"], linhas_acao)
    _gravar(caminhos[3], ["AC", "RNC"], linhas_ligacao)
    return caminhos
