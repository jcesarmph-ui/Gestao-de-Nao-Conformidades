"""Tabelas do banco (SQLite) e a conexão segura para pasta de rede.

Fase 0.1: informações do banco (`metadados`) e a trava de edição. Fase 0.2 (versão 2): `rnc`.
Fase 0.3 (versão 3): NF e OF na RNC, `devolucao` (RQ66) e `devolucao_pesagem`. A versão do esquema fica em `metadados`.
"""

import sqlite3
from pathlib import Path

VERSAO_ESQUEMA = 3

TABELAS = """
CREATE TABLE IF NOT EXISTS metadados (
    chave TEXT PRIMARY KEY,
    valor TEXT
);

CREATE TABLE IF NOT EXISTS trava_edicao (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    token TEXT NOT NULL,
    usuario TEXT NOT NULL,
    computador TEXT NOT NULL,
    desde TEXT NOT NULL,
    ultimo_sinal TEXT NOT NULL,
    sinal INTEGER NOT NULL,
    -- quem, no modo consulta, pediu para editar (quem edita recebe o aviso para liberar)
    pedido_usuario TEXT,
    pedido_computador TEXT,
    pedido_em TEXT
);

-- Registro de não conformidade de produto (substitui a RNCP RQ14 em papel). Quantidades em kg.
-- Exclusão lógica: excluida_em preenchida = está na Lixeira.
CREATE TABLE IF NOT EXISTS rnc (
    id INTEGER PRIMARY KEY,
    numero TEXT NOT NULL UNIQUE,
    chegada TEXT NOT NULL,
    cliente_parado INTEGER NOT NULL DEFAULT 0,
    nf TEXT,
    of TEXT,
    cliente TEXT NOT NULL,
    operacao TEXT,
    produto TEXT,
    lote TEXT,
    quantidade_kg REAL,
    detectado_por TEXT,
    origem TEXT,
    defeito TEXT,
    descricao TEXT,
    disposicao TEXT,
    aprovada_kg REAL,
    reprovada_kg REAL,
    teve_devolucao INTEGER NOT NULL DEFAULT 0,
    pdf TEXT,
    lancado_por TEXT,
    criado_em TEXT NOT NULL,
    excluida_em TEXT,
    excluida_por TEXT
);

-- Ficha da devolução (RQ66): uma por RNC; vai e volta da Lixeira junto com a RNC.
CREATE TABLE IF NOT EXISTS devolucao (
    id INTEGER PRIMARY KEY,
    rnc_id INTEGER NOT NULL UNIQUE REFERENCES rnc(id) ON DELETE CASCADE,
    numero TEXT NOT NULL UNIQUE,
    nf_cliente TEXT,
    quantidade_kg REAL,
    recebida_em TEXT,
    autorizado_por TEXT,
    motorista TEXT,
    analise TEXT,
    analise_responsavel TEXT,
    analise_data TEXT,
    disposicao_diretoria TEXT,
    disposicao_responsavel TEXT,
    disposicao_data TEXT,
    fat_entrada_nf INTEGER NOT NULL DEFAULT 0,
    fat_novos_lotes INTEGER NOT NULL DEFAULT 0,
    fat_estorno INTEGER NOT NULL DEFAULT 0,
    fat_sefaz INTEGER NOT NULL DEFAULT 0,
    faturamento_responsavel TEXT,
    faturamento_data TEXT,
    comentarios_financeiro TEXT,
    lancado_por TEXT,
    criado_em TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS devolucao_pesagem (
    devolucao_id INTEGER NOT NULL REFERENCES devolucao(id) ON DELETE CASCADE,
    ordem INTEGER NOT NULL,
    nf_mg TEXT,
    vol_of TEXT,
    bruto_kg REAL,
    tara_kg REAL,
    PRIMARY KEY (devolucao_id, ordem)
);
"""


def conectar(caminho: Path) -> sqlite3.Connection:
    """Abre o banco no modo seguro para pasta de rede (journal tradicional, nunca WAL)."""
    conexao = sqlite3.connect(caminho, timeout=10)
    conexao.row_factory = sqlite3.Row
    conexao.execute("PRAGMA journal_mode = DELETE")
    conexao.execute("PRAGMA busy_timeout = 10000")
    conexao.execute("PRAGMA foreign_keys = ON")
    return conexao


def versao(conexao: sqlite3.Connection) -> int:
    linha = conexao.execute(
        "SELECT valor FROM metadados WHERE chave = 'versao_esquema'").fetchone()
    return int(linha[0]) if linha else 0


def criar_tabelas(conexao: sqlite3.Connection) -> None:
    conexao.executescript(TABELAS)
    # Versão 2 → 3: NF e OF na RNC (a tabela já existia sem elas).
    colunas = {linha[1] for linha in conexao.execute("PRAGMA table_info(rnc)")}
    for coluna in ("nf", "of"):
        if coluna not in colunas:
            conexao.execute(f"ALTER TABLE rnc ADD COLUMN {coluna} TEXT")
    if versao(conexao) < VERSAO_ESQUEMA:
        conexao.execute("INSERT OR REPLACE INTO metadados (chave, valor) "
                        "VALUES ('versao_esquema', ?)", (str(VERSAO_ESQUEMA),))
