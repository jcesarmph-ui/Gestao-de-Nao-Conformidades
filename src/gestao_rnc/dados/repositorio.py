"""Acesso ao banco: a tela e as regras nunca falam SQL direto, só com o Repositório.

Toda gravação passa por `_escrita`: é recusada no modo consulta e "banco ocupado" vira aviso.
Fase 0.1: lugar oficial do banco, data de implantação e trava de edição. Fase 0.2: as RNCs.
"""

import datetime
import functools
import shutil
import sqlite3
import uuid
from dataclasses import dataclass
from pathlib import Path

from gestao_rnc.dados.backup import fazer_backup_diario
from gestao_rnc.dados.esquema import conectar, criar_tabelas
from gestao_rnc.regras.devolucao import NUMERO_INICIAL as RRDM_INICIAL
from gestao_rnc.regras.devolucao import Devolucao, Pesagem
from gestao_rnc.regras.devolucao import conferir as conferir_devolucao
from gestao_rnc.regras.numeracao import proximo_numero, separar
from gestao_rnc.regras.padronizacao import chave, grafias_preferidas, limpo
from gestao_rnc.regras.rnc import Rnc, conferir
from gestao_rnc.regras.trava import sinal_antigo

MENSAGEM_CONSULTA = "Modo consulta: outra pessoa está editando. Nada foi salvo."
MENSAGEM_OCUPADO = ("O banco de dados está ocupado por outro computador. Nada foi salvo: "
                    "tente de novo em alguns segundos.")


class ErroDeValidacao(Exception):
    """Dados recusados; `mensagens` vão para a área de avisos da tela (em vermelho)."""

    def __init__(self, mensagens: list[str]):
        super().__init__("; ".join(mensagens))
        self.mensagens = mensagens


def _escrita(metodo):
    """Toda gravação: recusada no modo consulta; banco ocupado vira aviso na tela. Quando dá
    certo, avisa `ao_gravar` (a janela mostra "Salvo"), uma vez só mesmo que uma gravação chame
    outra."""

    @functools.wraps(metodo)
    def envolto(self, *args, **kwargs):
        if self.modo_consulta:
            raise ErroDeValidacao([MENSAGEM_CONSULTA])
        self._gravacoes_abertas += 1
        try:
            resultado = metodo(self, *args, **kwargs)
        except sqlite3.OperationalError as erro:
            if "locked" in str(erro) or "busy" in str(erro):
                raise ErroDeValidacao([MENSAGEM_OCUPADO]) from erro
            raise
        finally:
            self._gravacoes_abertas -= 1
        if self._gravacoes_abertas == 0 and self.ao_gravar is not None:
            self.ao_gravar()
        return resultado

    return envolto


@dataclass
class Trava:
    """Quem está editando agora."""

    usuario: str
    computador: str
    desde: datetime.datetime
    ultimo_sinal: datetime.datetime
    sinal: int
    pedido_usuario: str | None = None      # alguém no modo consulta pediu para editar
    pedido_computador: str | None = None
    pedido_em: datetime.datetime | None = None


class Repositorio:
    def __init__(self, conexao: sqlite3.Connection):
        self._conexao = conexao
        self.token = uuid.uuid4().hex  # identifica esta janela aberta na trava de edição
        # Sem trava (testes, fotos), pode editar; a janela liga o modo consulta se precisar.
        self.modo_consulta = False
        self.ao_gravar = None  # chamado depois de cada gravação que deu certo
        self._gravacoes_abertas = 0
        self.pasta_dados: Path | None = None

    @classmethod
    def abrir(cls, caminho: Path, hoje: datetime.date | None = None) -> "Repositorio":
        """Abre (ou cria) o banco. O backup do dia é feito antes de qualquer atualização."""
        if caminho.exists():
            fazer_backup_diario(caminho, hoje or datetime.date.today())
        conexao = conectar(caminho)
        with conexao:
            criar_tabelas(conexao)
        repositorio = cls(conexao)
        repositorio.pasta_dados = Path(caminho).parent
        return repositorio

    def fechar(self) -> None:
        self._conexao.close()

    def __enter__(self) -> "Repositorio":
        return self

    def __exit__(self, *_) -> None:
        self.fechar()

    # ---------------------------------------------------------------- informações do banco

    def _metadado(self, chave: str) -> str | None:
        linha = self._conexao.execute(
            "SELECT valor FROM metadados WHERE chave = ?", (chave,)).fetchone()
        return linha[0] if linha else None

    def pasta_oficial(self) -> str | None:
        """Caminho do banco no lugar oficial (ver `gestao_rnc.dados.local_banco`)."""
        return self._metadado("pasta_oficial")

    def marcar_pasta_oficial(self, caminho: str) -> None:
        """Grava o lugar oficial. Vale até no modo consulta: é justamente a cópia (que só
        consulta) que pode virar oficial quando a pasta mudou de lugar."""
        with self._conexao:
            self._conexao.execute(
                "INSERT OR REPLACE INTO metadados (chave, valor) VALUES ('pasta_oficial', ?)",
                (caminho,))

    def data_implantacao(self) -> datetime.date | None:
        """Dia em que o banco foi aberto pela 1ª vez no lugar oficial."""
        valor = self._metadado("implantado_em")
        return datetime.date.fromisoformat(valor) if valor else None

    def marcar_implantacao(self, dia: datetime.date) -> None:
        """Grava o dia da implantação só da primeira vez (depois nunca muda)."""
        with self._conexao:
            self._conexao.execute(
                "INSERT OR IGNORE INTO metadados (chave, valor) VALUES ('implantado_em', ?)",
                (dia.isoformat(),))

    def banco_de_teste(self) -> bool:
        """True se este banco é o do programa de TESTE (a janela mostra a faixa amarela)."""
        return self._metadado("banco_de_teste") == "sim"

    @_escrita
    def marcar_banco_de_teste(self) -> None:
        with self._conexao:
            self._conexao.execute(
                "INSERT OR REPLACE INTO metadados (chave, valor) VALUES ('banco_de_teste', 'sim')")

    # ---------------------------------------------------------------- trava de edição

    def obter_trava(self) -> Trava | None:
        linha = self._conexao.execute("SELECT * FROM trava_edicao WHERE id = 1").fetchone()
        if linha is None:
            return None
        return Trava(linha["usuario"], linha["computador"],
                     datetime.datetime.fromisoformat(linha["desde"]),
                     datetime.datetime.fromisoformat(linha["ultimo_sinal"]), linha["sinal"],
                     linha["pedido_usuario"], linha["pedido_computador"],
                     datetime.datetime.fromisoformat(linha["pedido_em"])
                     if linha["pedido_em"] else None)

    def pedir_edicao(self, usuario: str, computador: str, agora: datetime.datetime) -> bool:
        """Modo consulta: pede para quem edita liberar. False se ninguém estiver editando."""
        try:
            with self._conexao:
                return bool(self._conexao.execute(
                    "UPDATE trava_edicao SET pedido_usuario = ?, pedido_computador = ?, "
                    "pedido_em = ? WHERE id = 1",
                    (usuario, computador, agora.isoformat(timespec="seconds")),
                ).rowcount)
        except sqlite3.OperationalError as erro:
            raise ErroDeValidacao([MENSAGEM_OCUPADO]) from erro

    def recusar_pedido(self) -> None:
        """Quem edita escolheu continuar editando: apaga o pedido."""
        try:
            with self._conexao:
                self._conexao.execute(
                    "UPDATE trava_edicao SET pedido_usuario = NULL, pedido_computador = NULL, "
                    "pedido_em = NULL WHERE token = ?", (self.token,))
        except sqlite3.OperationalError:
            pass  # o pedido continua lá; quem pediu só não recebe a resposta agora

    def tentar_editar(self, usuario: str, computador: str, agora: datetime.datetime,
                      assumir_sinal: int | None = None) -> Trava | None:
        """Pega a trava se estiver livre (ou vencida). Devolve None se pegou; senão, quem tem.

        `assumir_sinal`: o sinal que este computador viu parado por 2 minutos — só toma a trava
        se ela ainda estiver com esse mesmo sinal (ninguém voltou a dar sinal nem pegou antes).
        """
        try:
            with self._conexao:
                self._conexao.execute("BEGIN IMMEDIATE")  # duas pessoas não pegam ao mesmo tempo
                linha = self._conexao.execute(
                    "SELECT * FROM trava_edicao WHERE id = 1").fetchone()
                livre = (
                    linha is None
                    or linha["token"] == self.token
                    # mesma pessoa no mesmo computador: o programa anterior fechou sem liberar
                    or (linha["usuario"], linha["computador"]) == (usuario, computador)
                    or sinal_antigo(datetime.datetime.fromisoformat(linha["ultimo_sinal"]),
                                    agora)
                    or (assumir_sinal is not None and linha["sinal"] == assumir_sinal)
                )
                if livre:
                    self._conexao.execute(
                        """INSERT OR REPLACE INTO trava_edicao
                           (id, token, usuario, computador, desde, ultimo_sinal, sinal)
                           VALUES (1, ?, ?, ?, ?, ?, ?)""",
                        (self.token, usuario, computador,
                         agora.isoformat(timespec="seconds"),
                         agora.isoformat(timespec="seconds"),
                         (linha["sinal"] + 1) if linha else 1),
                    )
        except sqlite3.OperationalError as erro:
            raise ErroDeValidacao([MENSAGEM_OCUPADO]) from erro
        self.modo_consulta = not livre
        return None if livre else self.obter_trava()

    def dar_sinal(self, agora: datetime.datetime) -> bool:
        """Avisa que esta janela continua editando. False = perdeu a trava (vira consulta)."""
        try:
            with self._conexao:
                atualizadas = self._conexao.execute(
                    "UPDATE trava_edicao SET sinal = sinal + 1, ultimo_sinal = ? "
                    "WHERE id = 1 AND token = ?",
                    (agora.isoformat(timespec="seconds"), self.token),
                ).rowcount
        except sqlite3.OperationalError:
            return True  # banco ocupado neste instante: tenta de novo no próximo sinal
        if not atualizadas:
            self.modo_consulta = True
        return bool(atualizadas)

    def liberar_trava(self) -> None:
        """Ao fechar o programa: libera para outra pessoa editar."""
        try:
            with self._conexao:
                self._conexao.execute("DELETE FROM trava_edicao WHERE token = ?", (self.token,))
        except sqlite3.OperationalError:
            pass  # se não der agora, a trava vence sozinha (sinal parado)

    # ---------------------------------------------------------------- RNCs (fase 0.2)

    _CAMPOS = ("numero", "chegada", "cliente_parado", "nf", "of", "cliente", "operacao", "produto", "lote",
               "quantidade_kg", "detectado_por", "origem", "defeito", "descricao", "disposicao",
               "aprovada_kg", "reprovada_kg", "teve_devolucao", "pdf", "lancado_por")

    @staticmethod
    def _valores(rnc: Rnc) -> tuple:
        return (rnc.numero, rnc.chegada.isoformat(timespec="minutes"), int(rnc.cliente_parado),
                rnc.nf.strip(), rnc.of.strip(), limpo(rnc.cliente), rnc.operacao, rnc.produto.strip(), rnc.lote.strip(),
                rnc.quantidade_kg, rnc.detectado_por, rnc.origem, rnc.defeito,
                rnc.descricao.strip(), rnc.disposicao, rnc.aprovada_kg, rnc.reprovada_kg,
                int(rnc.teve_devolucao), rnc.pdf, rnc.lancado_por)

    @staticmethod
    def _rnc(linha: sqlite3.Row) -> Rnc:
        data = datetime.datetime.fromisoformat
        return Rnc(
            numero=linha["numero"], chegada=data(linha["chegada"]), cliente=linha["cliente"],
            defeito=linha["defeito"], origem=linha["origem"],
            detectado_por=linha["detectado_por"], cliente_parado=bool(linha["cliente_parado"]),
            nf=linha["nf"] or "", of=linha["of"] or "",
            operacao=linha["operacao"], produto=linha["produto"] or "", lote=linha["lote"] or "",
            quantidade_kg=linha["quantidade_kg"], descricao=linha["descricao"] or "",
            disposicao=linha["disposicao"], aprovada_kg=linha["aprovada_kg"],
            reprovada_kg=linha["reprovada_kg"], teve_devolucao=bool(linha["teve_devolucao"]),
            pdf=linha["pdf"], lancado_por=linha["lancado_por"] or "",
            criado_em=data(linha["criado_em"]), id=linha["id"],
            excluida_em=data(linha["excluida_em"]) if linha["excluida_em"] else None,
            excluida_por=linha["excluida_por"])

    @staticmethod
    def _conferir(rnc: Rnc) -> None:
        erros = conferir(rnc)
        if erros:
            raise ErroDeValidacao(erros)

    def numero_inicial(self) -> str | None:
        return self._metadado("numero_inicial")

    @_escrita
    def definir_numero_inicial(self, numero: str, chave_numero: str = "numero_inicial") -> None:
        """Continua a numeração do papel (ex.: "128/26"; da devolução: `numero_inicial_rrdm`)."""
        if separar(numero) is None:
            raise ErroDeValidacao(["Número inicial no formato NNN/AA (ex.: 128/26)."])
        with self._conexao:
            self._conexao.execute(
                "INSERT OR REPLACE INTO metadados (chave, valor) VALUES (?, ?)",
                (chave_numero, numero.strip()))

    def proximo_numero(self, ano: int) -> str:
        """Conta todas as RNCs, inclusive as da Lixeira (número nunca se repete)."""
        numeros = [n for (n,) in self._conexao.execute("SELECT numero FROM rnc")]
        return proximo_numero(numeros, ano, self.numero_inicial())

    @_escrita
    def incluir_rnc(self, rnc: Rnc, agora: datetime.datetime | None = None) -> Rnc:
        """Grava uma RNC nova. Se o número já foi usado (outro computador gravou antes), pega o
        próximo livre."""
        self._conferir(rnc)
        agora = agora or datetime.datetime.now()
        with self._conexao:
            self._conexao.execute("BEGIN IMMEDIATE")
            usados = [n for (n,) in self._conexao.execute("SELECT numero FROM rnc")]
            if not rnc.numero or rnc.numero in usados:
                rnc.numero = proximo_numero(usados, rnc.chegada.year, self.numero_inicial())
            colunas = ", ".join(self._CAMPOS + ("criado_em",))
            marcas = ", ".join("?" * (len(self._CAMPOS) + 1))
            cursor = self._conexao.execute(
                f"INSERT INTO rnc ({colunas}) VALUES ({marcas})",
                self._valores(rnc) + (agora.isoformat(timespec="seconds"),))
        rnc.id, rnc.criado_em = cursor.lastrowid, agora
        return rnc

    @_escrita
    def alterar_rnc(self, rnc: Rnc) -> None:
        self._conferir(rnc)
        campos = ", ".join(f"{c} = ?" for c in self._CAMPOS)
        with self._conexao:
            self._conexao.execute(f"UPDATE rnc SET {campos} WHERE id = ?",
                                  self._valores(rnc) + (rnc.id,))

    def obter_rnc(self, id_rnc: int) -> Rnc | None:
        linha = self._conexao.execute("SELECT * FROM rnc WHERE id = ?", (id_rnc,)).fetchone()
        return self._rnc(linha) if linha else None

    def listar_rncs(self, lixeira: bool = False) -> list[Rnc]:
        """Mais novas primeiro. `lixeira=True` lista só as excluídas."""
        filtro = "IS NOT NULL" if lixeira else "IS NULL"
        linhas = self._conexao.execute(
            f"SELECT * FROM rnc WHERE excluida_em {filtro} ORDER BY chegada DESC, id DESC")
        return [self._rnc(linha) for linha in linhas]

    def nomes_usados(self) -> list[str]:
        """Clientes/fornecedores já usados, cada um com a grafia da maioria, em ordem."""
        nomes = [n for (n,) in self._conexao.execute("SELECT cliente FROM rnc")]
        return sorted(grafias_preferidas(nomes).values(), key=chave)

    @_escrita
    def excluir_rnc(self, id_rnc: int, usuario: str,
                    agora: datetime.datetime | None = None) -> None:
        """Manda para a Lixeira (de onde se restaura)."""
        agora = agora or datetime.datetime.now()
        with self._conexao:
            self._conexao.execute(
                "UPDATE rnc SET excluida_em = ?, excluida_por = ? WHERE id = ?",
                (agora.isoformat(timespec="seconds"), usuario, id_rnc))

    @_escrita
    def restaurar_rnc(self, id_rnc: int) -> None:
        with self._conexao:
            self._conexao.execute(
                "UPDATE rnc SET excluida_em = NULL, excluida_por = NULL WHERE id = ?", (id_rnc,))

    @_escrita
    def excluir_rnc_permanente(self, id_rnc: int) -> None:
        """Apaga de vez (só o que já está na Lixeira; a tela pede confirmação)."""
        with self._conexao:
            self._conexao.execute(
                "DELETE FROM rnc WHERE id = ? AND excluida_em IS NOT NULL", (id_rnc,))

    # ---------------------------------------------------------------- devolução (fase 0.3)

    _CAMPOS_DEV = ("nf_cliente", "quantidade_kg", "recebida_em", "autorizado_por", "motorista",
                   "analise", "analise_responsavel", "analise_data", "disposicao_diretoria",
                   "disposicao_responsavel", "disposicao_data", "fat_entrada_nf",
                   "fat_novos_lotes", "fat_estorno", "fat_sefaz", "faturamento_responsavel",
                   "faturamento_data", "comentarios_financeiro")

    @staticmethod
    def _valores_dev(d: Devolucao) -> tuple:
        def dia(valor):
            return valor.isoformat() if valor else None
        return (d.nf_cliente.strip(), d.quantidade_kg, dia(d.recebida_em),
                d.autorizado_por.strip(), d.motorista.strip(), d.analise.strip(),
                d.analise_responsavel.strip(), dia(d.analise_data),
                d.disposicao_diretoria.strip(), d.disposicao_responsavel.strip(),
                dia(d.disposicao_data), int(d.fat_entrada_nf), int(d.fat_novos_lotes),
                int(d.fat_estorno), int(d.fat_sefaz), d.faturamento_responsavel.strip(),
                dia(d.faturamento_data), d.comentarios_financeiro.strip())

    def proximo_rrdm(self, ano: int) -> str:
        numeros = [n for (n,) in self._conexao.execute("SELECT numero FROM devolucao")]
        return proximo_numero(numeros, ano, (self._metadado("numero_inicial_rrdm") or RRDM_INICIAL))

    def obter_devolucao(self, rnc_id: int) -> Devolucao | None:
        linha = self._conexao.execute(
            "SELECT * FROM devolucao WHERE rnc_id = ?", (rnc_id,)).fetchone()
        if linha is None:
            return None

        def dia(valor):
            return datetime.date.fromisoformat(valor) if valor else None
        pesagens = [Pesagem(p["nf_mg"] or "", p["vol_of"] or "", p["bruto_kg"], p["tara_kg"])
                    for p in self._conexao.execute(
                        "SELECT * FROM devolucao_pesagem WHERE devolucao_id = ? ORDER BY ordem",
                        (linha["id"],))]
        return Devolucao(
            rnc_id=rnc_id, numero=linha["numero"], nf_cliente=linha["nf_cliente"] or "",
            quantidade_kg=linha["quantidade_kg"], recebida_em=dia(linha["recebida_em"]),
            autorizado_por=linha["autorizado_por"] or "", motorista=linha["motorista"] or "",
            pesagens=pesagens, analise=linha["analise"] or "",
            analise_responsavel=linha["analise_responsavel"] or "",
            analise_data=dia(linha["analise_data"]),
            disposicao_diretoria=linha["disposicao_diretoria"] or "",
            disposicao_responsavel=linha["disposicao_responsavel"] or "",
            disposicao_data=dia(linha["disposicao_data"]),
            fat_entrada_nf=bool(linha["fat_entrada_nf"]),
            fat_novos_lotes=bool(linha["fat_novos_lotes"]),
            fat_estorno=bool(linha["fat_estorno"]), fat_sefaz=bool(linha["fat_sefaz"]),
            faturamento_responsavel=linha["faturamento_responsavel"] or "",
            faturamento_data=dia(linha["faturamento_data"]),
            comentarios_financeiro=linha["comentarios_financeiro"] or "",
            lancado_por=linha["lancado_por"] or "",
            criado_em=datetime.datetime.fromisoformat(linha["criado_em"]), id=linha["id"])

    def numeros_rrdm(self) -> dict[int, str]:
        """rnc_id → número da devolução (para a lista de RNCs)."""
        return dict(self._conexao.execute("SELECT rnc_id, numero FROM devolucao").fetchall())

    @_escrita
    def salvar_devolucao(self, devolucao: Devolucao,
                         agora: datetime.datetime | None = None) -> Devolucao:
        """Inclui (com o próximo RRDM livre) ou altera; as linhas de pesagem são regravadas."""
        erros = conferir_devolucao(devolucao)
        if self.obter_rnc(devolucao.rnc_id) is None:
            erros.insert(0, "A devolução precisa estar ligada a uma RNC gravada.")
        if erros:
            raise ErroDeValidacao(erros)
        agora = agora or datetime.datetime.now()
        with self._conexao:
            self._conexao.execute("BEGIN IMMEDIATE")
            if devolucao.id is None:
                usados = [n for (n,) in self._conexao.execute("SELECT numero FROM devolucao")]
                if not devolucao.numero or devolucao.numero in usados:
                    devolucao.numero = proximo_numero(
                        usados, agora.year, (self._metadado("numero_inicial_rrdm") or RRDM_INICIAL))
                colunas = ", ".join(("rnc_id", "numero") + self._CAMPOS_DEV
                                    + ("lancado_por", "criado_em"))
                marcas = ", ".join("?" * (len(self._CAMPOS_DEV) + 4))
                cursor = self._conexao.execute(
                    f"INSERT INTO devolucao ({colunas}) VALUES ({marcas})",
                    (devolucao.rnc_id, devolucao.numero) + self._valores_dev(devolucao)
                    + (devolucao.lancado_por, agora.isoformat(timespec="seconds")))
                devolucao.id, devolucao.criado_em = cursor.lastrowid, agora
            else:
                campos = ", ".join(f"{c} = ?" for c in self._CAMPOS_DEV)
                self._conexao.execute(f"UPDATE devolucao SET {campos} WHERE id = ?",
                                      self._valores_dev(devolucao) + (devolucao.id,))
            self._conexao.execute("DELETE FROM devolucao_pesagem WHERE devolucao_id = ?",
                                  (devolucao.id,))
            for ordem, linha in enumerate(p for p in devolucao.pesagens if not p.vazia()):
                self._conexao.execute(
                    "INSERT INTO devolucao_pesagem VALUES (?, ?, ?, ?, ?, ?)",
                    (devolucao.id, ordem, linha.nf_mg.strip(), linha.vol_of.strip(),
                     linha.bruto_kg, linha.tara_kg))
        return devolucao

    # ---------------------------------------------------------------- PDF digitalizado

    def pasta_pdfs(self) -> str | None:
        return self._metadado("pasta_pdfs")

    @_escrita
    def definir_pasta_pdfs(self, pasta: str) -> None:
        with self._conexao:
            self._conexao.execute(
                "INSERT OR REPLACE INTO metadados (chave, valor) VALUES ('pasta_pdfs', ?)",
                (pasta,))

    def copiar_pdf(self, origem: Path, numero: str) -> str:
        """Copia o PDF para `<pasta_pdfs>/<ano>/RNC_NNN-AA.pdf` e devolve o caminho novo (a RNC
        guarda o caminho ao salvar). Sem pasta configurada ou arquivo que não existe = erro."""
        pasta = self.pasta_pdfs()
        if not pasta:
            raise ErroDeValidacao(["Escolha primeiro a pasta da rede onde ficam os PDFs."])
        origem = Path(origem)
        if not origem.is_file():
            raise ErroDeValidacao([f"Arquivo não encontrado: {origem}"])
        partes = separar(numero)
        ano = f"20{partes[1]:02d}" if partes else "sem_ano"
        destino = Path(pasta) / ano / f"RNC_{numero.replace('/', '-')}.pdf"
        destino.parent.mkdir(parents=True, exist_ok=True)
        if origem.resolve() != destino.resolve():
            shutil.copy2(origem, destino)
        return str(destino)
