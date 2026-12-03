"""Tabelas do banco (SQLite) e a conexão segura para pasta de rede.

Fase 0.1: informações do banco (`metadados`) e a trava de edição. Fase 0.2 (versão 2): `rnc`.
Fase 0.3 (versão 3): NF e OF na RNC, `devolucao` (RQ66) e `devolucao_pesagem`.
Fase 0.4 (versão 4): ação corretiva 8D (`acao_corretiva` e tabelas ligadas).
Fase 0.5 (versão 5): lições aprendidas (`licao`).
Versão 7 (programa 1.2.0): a devolução vira registro próprio, sem precisar de RNC.
Versão 8 (programa 1.3.0): campos novos da RNC (detector, análise, orientação de retrabalho,
aprovação após retrabalho), motivo Qualidade/Venda na RRDM e códigos criados pelo usuário.
A versão do esquema fica em `metadados`.
"""

import sqlite3
from pathlib import Path

VERSAO_ESQUEMA = 9

TABELAS_INICIO = """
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

"""

TABELA_DEVOLUCAO = """
-- Devolução de material (RRDM, substitui a RQ66): registro próprio desde a versão 7, com
-- cliente, motivo e Lixeira. rnc_id só nas antigas (eram ligadas a uma RNC).
CREATE TABLE IF NOT EXISTS devolucao (
    id INTEGER PRIMARY KEY,
    rnc_id INTEGER REFERENCES rnc(id) ON DELETE SET NULL,
    numero TEXT NOT NULL UNIQUE,
    cliente TEXT NOT NULL DEFAULT '',
    operacao TEXT,
    produto TEXT,
    lote TEXT,
    motivo TEXT,
    origem TEXT,
    descricao TEXT,
    pdf TEXT,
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
    criado_em TEXT NOT NULL,
    excluida_em TEXT,
    excluida_por TEXT,
    versao INTEGER NOT NULL DEFAULT 0,
    alterado_por TEXT DEFAULT '',
    alterado_em TEXT DEFAULT ''
);
"""

TABELAS_FIM = """
-- Códigos criados pelo usuário (defeito/motivo e disposição), além dos de fábrica.
CREATE TABLE IF NOT EXISTS codigo_extra (
    tipo TEXT NOT NULL,          -- 'defeito' ou 'disposicao'
    codigo TEXT NOT NULL,        -- defeito: SUP-06; disposição: o próprio nome
    nome TEXT NOT NULL,
    criado_em TEXT,
    PRIMARY KEY (tipo, codigo)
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
-- Versão 9: vários PDFs e lotes novos criados por devolução (RRDM).
CREATE TABLE IF NOT EXISTS devolucao_pdf (
    devolucao_id INTEGER NOT NULL REFERENCES devolucao(id) ON DELETE CASCADE,
    ordem INTEGER NOT NULL,
    caminho TEXT NOT NULL,
    PRIMARY KEY (devolucao_id, ordem)
);
CREATE TABLE IF NOT EXISTS rnc_pdf (
    rnc_id INTEGER NOT NULL REFERENCES rnc(id) ON DELETE CASCADE,
    ordem INTEGER NOT NULL,
    caminho TEXT NOT NULL,
    PRIMARY KEY (rnc_id, ordem)
);
CREATE TABLE IF NOT EXISTS devolucao_lote (
    devolucao_id INTEGER NOT NULL REFERENCES devolucao(id) ON DELETE CASCADE,
    ordem INTEGER NOT NULL,
    lote TEXT NOT NULL,
    PRIMARY KEY (devolucao_id, ordem)
);
-- Ação corretiva no método 8D (base: RQ22). Exclusão lógica como a RNC (vai para a Lixeira).
CREATE TABLE IF NOT EXISTS acao_corretiva (
    id INTEGER PRIMARY KEY,
    numero TEXT NOT NULL UNIQUE,
    aberta_em TEXT NOT NULL,
    titulo TEXT,
    problema TEXT,
    abrangencia TEXT,
    contencao TEXT,
    contencao_feita_em TEXT,
    etapa_ocorrencia TEXT,
    etapa_deteccao TEXT,
    modo_falha TEXT,
    causa_ocorrencia TEXT,
    causa_deteccao TEXT,
    padronizar_texto TEXT,
    eficacia_texto TEXT,
    eficacia_resultado TEXT,
    encerrada_em TEXT,
    lancado_por TEXT,
    criado_em TEXT NOT NULL,
    excluida_em TEXT,
    excluida_por TEXT
);

-- Uma ação pode juntar várias RNCs (ex.: oxidações repetidas do mesmo cliente).
CREATE TABLE IF NOT EXISTS acao_rnc (
    acao_id INTEGER NOT NULL REFERENCES acao_corretiva(id) ON DELETE CASCADE,
    rnc_id INTEGER NOT NULL REFERENCES rnc(id) ON DELETE CASCADE,
    PRIMARY KEY (acao_id, rnc_id)
);

-- Listas de texto da ação: equipe, itens a padronizar, porquês e espinhas do Ishikawa
-- (grupo "ishikawa:Método" etc.).
CREATE TABLE IF NOT EXISTS acao_item (
    acao_id INTEGER NOT NULL REFERENCES acao_corretiva(id) ON DELETE CASCADE,
    grupo TEXT NOT NULL,
    ordem INTEGER NOT NULL,
    texto TEXT NOT NULL,
    PRIMARY KEY (acao_id, grupo, ordem)
);

-- Ações do D6 (o quê, tipo, responsável, prazo, custo em R$, concluída em).
CREATE TABLE IF NOT EXISTS acao_tarefa (
    acao_id INTEGER NOT NULL REFERENCES acao_corretiva(id) ON DELETE CASCADE,
    ordem INTEGER NOT NULL,
    descricao TEXT,
    tipo TEXT,
    responsavel TEXT,
    prazo TEXT,
    custo REAL,
    concluida_em TEXT,
    PRIMARY KEY (acao_id, ordem)
);

-- Lição aprendida (pode vir de uma ação corretiva). Exclusão lógica (Lixeira).
CREATE TABLE IF NOT EXISTS licao (
    id INTEGER PRIMARY KEY,
    titulo TEXT NOT NULL,
    defeito TEXT,
    acao_id INTEGER REFERENCES acao_corretiva(id) ON DELETE SET NULL,
    data TEXT,
    o_que_aconteceu TEXT,
    causa TEXT,
    aprendizado TEXT,
    o_que_mudou TEXT,
    autor TEXT,
    criado_em TEXT NOT NULL,
    excluida_em TEXT,
    excluida_por TEXT
);
"""


TABELAS = TABELAS_INICIO + TABELA_DEVOLUCAO + TABELAS_FIM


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


def _separar_devolucao(conexao: sqlite3.Connection) -> None:
    """Versão 6 → 7: a tabela `devolucao` é refeita com os campos próprios. Cada devolução
    antiga herda da RNC ligada o cliente, a operação, o produto, o lote, o motivo (defeito), a
    origem e a Lixeira; data do recebimento vazia vira a chegada da RNC."""
    colunas = {linha[1] for linha in conexao.execute("PRAGMA table_info(devolucao)")}
    if not colunas or "cliente" in colunas:
        return
    conexao.commit()
    conexao.execute("PRAGMA foreign_keys = OFF")   # senão apagar a tabela velha leva a pesagem
    # Sem o modo antigo, o RENAME reescreve a referência da `devolucao_pesagem` para
    # `devolucao_v6` (que é apagada logo depois) e nenhuma RRDM consegue mais gravar.
    conexao.execute("PRAGMA legacy_alter_table = ON")
    try:
        with conexao:
            conexao.execute("ALTER TABLE devolucao RENAME TO devolucao_v6")
            conexao.executescript(TABELA_DEVOLUCAO)
            comuns = [c for c in ("id", "rnc_id", "numero", "nf_cliente", "quantidade_kg",
                                  "autorizado_por", "motorista", "analise",
                                  "analise_responsavel", "analise_data", "disposicao_diretoria",
                                  "disposicao_responsavel", "disposicao_data", "fat_entrada_nf",
                                  "fat_novos_lotes", "fat_estorno", "fat_sefaz",
                                  "faturamento_responsavel", "faturamento_data",
                                  "comentarios_financeiro", "lancado_por", "criado_em", "versao",
                                  "alterado_por", "alterado_em") if c in colunas]
            conexao.execute(
                f"INSERT INTO devolucao ({', '.join(comuns)}, recebida_em, cliente, operacao, "
                "produto, lote, motivo, origem, excluida_em, excluida_por) "
                f"SELECT {', '.join('d.' + c for c in comuns)}, "
                "COALESCE(d.recebida_em, substr(r.chegada, 1, 10)), COALESCE(r.cliente, ''), "
                "r.operacao, r.produto, r.lote, r.defeito, r.origem, r.excluida_em, "
                "r.excluida_por FROM devolucao_v6 d LEFT JOIN rnc r ON r.id = d.rnc_id")
            conexao.execute("DROP TABLE devolucao_v6")
    finally:
        conexao.execute("PRAGMA legacy_alter_table = OFF")
        conexao.execute("PRAGMA foreign_keys = ON")


def _consertar_referencias(conexao: sqlite3.Connection) -> None:
    """Conserto (2026-12-03): bancos convertidos da versão 6 ficaram com a `devolucao_pesagem`
    apontando para a tabela `devolucao_v6`, que não existe mais; toda gravação de RRDM dava
    "no such table: main.devolucao_v6". Refaz só a ESTRUTURA da tabela, apontando para
    `devolucao`; as linhas são copiadas iguais. Banco sem o defeito: não faz nada."""
    quebradas = conexao.execute(
        "SELECT name, sql FROM sqlite_master WHERE type = 'table' "
        "AND sql LIKE '%devolucao_v6%' AND name <> 'devolucao_v6'").fetchall()
    if not quebradas:
        return
    conexao.commit()
    conexao.execute("PRAGMA foreign_keys = OFF")
    try:
        with conexao:
            for nome, sql in quebradas:
                certo = sql.replace('"devolucao_v6"', "devolucao").replace("devolucao_v6",
                                                                            "devolucao")
                inicio = certo.index("(")
                conexao.execute(f"CREATE TABLE {nome}_conserto " + certo[inicio:])
                conexao.execute(f"INSERT INTO {nome}_conserto SELECT * FROM {nome}")
                conexao.execute(f"DROP TABLE {nome}")
                conexao.execute(f"ALTER TABLE {nome}_conserto RENAME TO {nome}")
    finally:
        conexao.execute("PRAGMA foreign_keys = ON")


def criar_tabelas(conexao: sqlite3.Connection) -> None:
    _separar_devolucao(conexao)
    _consertar_referencias(conexao)
    conexao.executescript(TABELAS)
    # Versão 2 → 3: NF e OF na RNC (a tabela já existia sem elas).
    colunas = {linha[1] for linha in conexao.execute("PRAGMA table_info(rnc)")}
    for coluna in ("nf", "of"):
        if coluna not in colunas:
            conexao.execute(f"ALTER TABLE rnc ADD COLUMN {coluna} TEXT")
    # Versão 5 → 6: sem trava do programa inteiro; cada ficha guarda a versão e quem salvou.
    for tabela in ("rnc", "devolucao", "acao_corretiva", "licao"):
        existentes = {linha[1] for linha in conexao.execute(f"PRAGMA table_info({tabela})")}
        for coluna, tipo in (("versao", "INTEGER NOT NULL DEFAULT 0"),
                             ("alterado_por", "TEXT DEFAULT ''"),
                             ("alterado_em", "TEXT DEFAULT ''")):
            if coluna not in existentes:
                conexao.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo}")
    # Versão 7 → 8: campos novos (todos opcionais).
    novas = {
        "rnc": ("detectado_nome", "detectado_data", "info_visuais", "analise_responsavel",
                "analise_data", "disposicao_descricao", "orientacao_retrabalho",
                "orientacao_responsavel", "orientacao_data", "aprov_seguida",
                "aprov_nova_rncp", "aprov_produto", "aprov_responsavel", "aprov_data"),
        "devolucao": ("motivo_tipo", "acoes_obs"),
    }
    for tabela, colunas_novas in novas.items():
        existentes = {linha[1] for linha in conexao.execute(f"PRAGMA table_info({tabela})")}
        for coluna in colunas_novas:
            if coluna not in existentes:
                conexao.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} TEXT")
    if versao(conexao) < VERSAO_ESQUEMA:
        conexao.execute("INSERT OR REPLACE INTO metadados (chave, valor) "
                        "VALUES ('versao_esquema', ?)", (str(VERSAO_ESQUEMA),))
