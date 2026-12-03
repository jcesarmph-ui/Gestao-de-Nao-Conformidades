"""Acesso ao banco: a tela e as regras nunca falam SQL direto, só com o Repositório.

Toda gravação passa por `_escrita`: é recusada no modo consulta e "banco ocupado" vira aviso.
Fase 0.1: lugar oficial do banco, data de implantação e trava de edição. Fase 0.2: as RNCs.
Fase 0.3: devolução (RQ66; registro próprio desde a 1.2.0). Fase 0.4: ação corretiva (8D).
Fase 0.5: lições aprendidas.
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
from gestao_rnc.regras.acao_corretiva import NUMERO_INICIAL as AC_INICIAL
from gestao_rnc.regras.acao_corretiva import SEIS_M, AcaoCorretiva, Tarefa
from gestao_rnc.regras.acao_corretiva import conferir as conferir_acao
from gestao_rnc.regras.codigos import (
    DEFEITOS,
    DISPOSICOES,
    FAMILIAS,
    definir_extras,
    proximo_codigo,
)
from gestao_rnc.regras.devolucao import NUMERO_INICIAL as RRDM_INICIAL
from gestao_rnc.regras.devolucao import Devolucao, Pesagem
from gestao_rnc.regras.devolucao import conferir as conferir_devolucao
from gestao_rnc.regras.licao import Licao
from gestao_rnc.regras.licao import conferir as conferir_licao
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


class ConflitoDeEdicao(Exception):
    """Outra pessoa salvou esta ficha depois que ela foi aberta aqui (ninguém trava o programa:
    o aviso só aparece quando duas pessoas mexem na MESMA ficha — ADR 0003)."""

    def __init__(self, alterado_por: str, alterado_em: str) -> None:
        super().__init__(f"{alterado_por or 'Outra pessoa'} salvou esta ficha em {alterado_em}")
        self.alterado_por = alterado_por
        self.alterado_em = alterado_em


def _versao_da_linha(objeto, linha: sqlite3.Row):
    """Copia versão/quem/quando da linha do banco para o objeto lido."""
    objeto.versao = linha["versao"] or 0
    objeto.alterado_por = linha["alterado_por"] or ""
    objeto.alterado_em = linha["alterado_em"] or ""
    return objeto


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
        self.usuario = ""   # "usuário - PC" de quem salva (a janela preenche)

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
        repositorio.carregar_codigos()
        return repositorio

    # -------------------------------------------------------- códigos criados pelo usuário

    def carregar_codigos(self) -> None:
        """Junta os códigos de defeito e as disposições criados no programa com os de fábrica."""
        linhas = self._conexao.execute(
            "SELECT tipo, codigo, nome FROM codigo_extra ORDER BY criado_em, codigo").fetchall()
        definir_extras([(c, n) for t, c, n in linhas if t == "defeito"],
                       [c for t, c, _n in linhas if t == "disposicao"])

    @_escrita
    def criar_defeito(self, sigla: str, nome: str,
                      agora: datetime.datetime | None = None) -> str:
        """Cria o próximo código da família (ex.: "SUP" → SUP-06). Nome repetido: recusa."""
        nome = limpo(nome)
        if not nome:
            raise ErroDeValidacao(["Escreva o nome do novo código."])
        if sigla not in FAMILIAS:
            raise ErroDeValidacao(["Escolha a família do código."])
        self.carregar_codigos()     # outro computador pode ter criado um agora há pouco
        if any(chave(n) == chave(nome) for _c, n in DEFEITOS):
            raise ErroDeValidacao([f"Já existe um código chamado \"{nome}\"."])
        with self._conexao:
            self._conexao.execute("BEGIN IMMEDIATE")
            codigo = proximo_codigo(sigla)
            self._conexao.execute(
                "INSERT INTO codigo_extra (tipo, codigo, nome, criado_em) VALUES "
                "('defeito', ?, ?, ?)",
                (codigo, nome, (agora or datetime.datetime.now()).isoformat()))
        self.carregar_codigos()
        return codigo

    @_escrita
    def criar_disposicao(self, nome: str, agora: datetime.datetime | None = None) -> str:
        nome = limpo(nome)
        if not nome:
            raise ErroDeValidacao(["Escreva o nome da nova disposição."])
        self.carregar_codigos()
        if any(chave(n) == chave(nome) for n in DISPOSICOES):
            raise ErroDeValidacao([f"Já existe a disposição \"{nome}\"."])
        with self._conexao:
            self._conexao.execute(
                "INSERT INTO codigo_extra (tipo, codigo, nome, criado_em) VALUES "
                "('disposicao', ?, ?, ?)",
                (nome, nome, (agora or datetime.datetime.now()).isoformat()))
        self.carregar_codigos()
        return nome

    def _marcar_versao(self, tabela: str, objeto, forcar: bool,
                       agora: datetime.datetime) -> None:
        """Dentro da transação: recusa se outra pessoa salvou depois de a ficha ser aberta (a não
        ser com `forcar`), e sobe a versão com quem salvou e quando."""
        linha = self._conexao.execute(
            f"SELECT versao, alterado_por, alterado_em FROM {tabela} WHERE id = ?",
            (objeto.id,)).fetchone()
        if linha is None:
            raise ErroDeValidacao(["Esta ficha foi apagada por outra pessoa. Nada foi salvo."])
        if (linha["versao"] or 0) != objeto.versao and not forcar:
            raise ConflitoDeEdicao(linha["alterado_por"] or "", linha["alterado_em"] or "")
        objeto.versao = (linha["versao"] or 0) + 1
        objeto.alterado_por, objeto.alterado_em = self.usuario, f"{agora:%d/%m/%Y %H:%M}"
        self._conexao.execute(
            f"UPDATE {tabela} SET versao = ?, alterado_por = ?, alterado_em = ? WHERE id = ?",
            (objeto.versao, objeto.alterado_por, objeto.alterado_em, objeto.id))

    def _nova_versao(self, tabela: str, objeto, agora: datetime.datetime) -> None:
        """Ficha nova: versão 1, com quem criou."""
        objeto.versao, objeto.alterado_por = 1, self.usuario
        objeto.alterado_em = f"{agora:%d/%m/%Y %H:%M}"
        self._conexao.execute(
            f"UPDATE {tabela} SET versao = 1, alterado_por = ?, alterado_em = ? WHERE id = ?",
            (objeto.alterado_por, objeto.alterado_em, objeto.id))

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

    _CAMPOS = ("numero", "chegada", "cliente_parado", "nf", "of", "cliente", "operacao",
               "produto", "lote",
               "quantidade_kg", "detectado_por", "origem", "defeito", "descricao", "disposicao",
               "aprovada_kg", "reprovada_kg", "teve_devolucao", "pdf", "lancado_por",
               "detectado_nome", "detectado_data", "info_visuais", "analise_responsavel",
               "analise_data", "disposicao_descricao", "orientacao_retrabalho",
               "orientacao_responsavel", "orientacao_data", "aprov_seguida", "aprov_nova_rncp",
               "aprov_produto", "aprov_responsavel", "aprov_data")

    @staticmethod
    def _valores(rnc: Rnc) -> tuple:
        def dia(valor):
            return valor.isoformat() if valor else None
        return (rnc.numero, rnc.chegada.isoformat(timespec="minutes"), int(rnc.cliente_parado),
                rnc.nf.strip(), rnc.of.strip(), limpo(rnc.cliente), rnc.operacao,
                rnc.produto.strip(), rnc.lote.strip(),
                rnc.quantidade_kg, rnc.detectado_por, rnc.origem, rnc.defeito,
                rnc.descricao.strip(), rnc.disposicao, rnc.aprovada_kg, rnc.reprovada_kg,
                int(rnc.teve_devolucao), rnc.pdf, rnc.lancado_por,
                rnc.detectado_nome.strip(), dia(rnc.detectado_data), rnc.info_visuais.strip(),
                rnc.analise_responsavel.strip(), dia(rnc.analise_data),
                rnc.disposicao_descricao.strip(), rnc.orientacao_retrabalho.strip(),
                rnc.orientacao_responsavel.strip(), dia(rnc.orientacao_data),
                rnc.aprov_seguida, rnc.aprov_nova_rncp, rnc.aprov_produto,
                rnc.aprov_responsavel.strip(), dia(rnc.aprov_data))

    @staticmethod
    def _rnc(linha: sqlite3.Row) -> Rnc:
        data = datetime.datetime.fromisoformat

        def dia(valor):
            return datetime.date.fromisoformat(valor[:10]) if valor else None
        return _versao_da_linha(Rnc(
            numero=linha["numero"], chegada=data(linha["chegada"]), cliente=linha["cliente"],
            defeito=linha["defeito"], origem=linha["origem"],
            detectado_por=linha["detectado_por"], cliente_parado=bool(linha["cliente_parado"]),
            nf=linha["nf"] or "", of=linha["of"] or "",
            operacao=linha["operacao"], produto=linha["produto"] or "", lote=linha["lote"] or "",
            quantidade_kg=linha["quantidade_kg"], descricao=linha["descricao"] or "",
            disposicao=linha["disposicao"], aprovada_kg=linha["aprovada_kg"],
            reprovada_kg=linha["reprovada_kg"], teve_devolucao=bool(linha["teve_devolucao"]),
            pdf=linha["pdf"], lancado_por=linha["lancado_por"] or "",
            detectado_nome=linha["detectado_nome"] or "",
            detectado_data=dia(linha["detectado_data"]),
            info_visuais=linha["info_visuais"] or "",
            analise_responsavel=linha["analise_responsavel"] or "",
            analise_data=dia(linha["analise_data"]),
            disposicao_descricao=linha["disposicao_descricao"] or "",
            orientacao_retrabalho=linha["orientacao_retrabalho"] or "",
            orientacao_responsavel=linha["orientacao_responsavel"] or "",
            orientacao_data=dia(linha["orientacao_data"]),
            aprov_seguida=linha["aprov_seguida"], aprov_nova_rncp=linha["aprov_nova_rncp"],
            aprov_produto=linha["aprov_produto"],
            aprov_responsavel=linha["aprov_responsavel"] or "",
            aprov_data=dia(linha["aprov_data"]),
            criado_em=data(linha["criado_em"]), id=linha["id"],
            excluida_em=data(linha["excluida_em"]) if linha["excluida_em"] else None,
            excluida_por=linha["excluida_por"]), linha)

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

    def numero_em_uso(self, numero: str, menos_id: int | None = None) -> bool:
        """Outra RNC (inclusive na Lixeira) já tem este número?"""
        linha = self._conexao.execute(
            "SELECT 1 FROM rnc WHERE numero = ? AND id IS NOT ?", (numero.strip(), menos_id))
        return linha.fetchone() is not None

    @_escrita
    def incluir_rnc(self, rnc: Rnc, agora: datetime.datetime | None = None,
                    numero_digitado: bool = False) -> Rnc:
        """Grava uma RNC nova. Número sugerido pelo programa e já usado (outro computador gravou
        antes): pega o próximo livre. Número digitado pela pessoa e já usado: recusa."""
        agora = agora or datetime.datetime.now()
        rnc.chegada = rnc.chegada or agora   # data em branco = agora
        self._conferir(rnc)
        with self._conexao:
            self._conexao.execute("BEGIN IMMEDIATE")
            usados = [n for (n,) in self._conexao.execute("SELECT numero FROM rnc")]
            if rnc.numero in usados and numero_digitado:
                raise ErroDeValidacao([f"O número {rnc.numero} já é de outra RNC."])
            if not rnc.numero or rnc.numero in usados:
                rnc.numero = proximo_numero(usados, rnc.chegada.year, self.numero_inicial())
            colunas = ", ".join(self._CAMPOS + ("criado_em",))
            marcas = ", ".join("?" * (len(self._CAMPOS) + 1))
            cursor = self._conexao.execute(
                f"INSERT INTO rnc ({colunas}) VALUES ({marcas})",
                self._valores(rnc) + (agora.isoformat(timespec="seconds"),))
            rnc.id, rnc.criado_em = cursor.lastrowid, agora
            self._nova_versao("rnc", rnc, agora)
        return rnc

    @_escrita
    def alterar_rnc(self, rnc: Rnc, forcar: bool = False,
                    agora: datetime.datetime | None = None) -> None:
        """Grava as mudanças. Se outra pessoa salvou esta RNC depois que ela foi aberta aqui,
        levanta ConflitoDeEdicao — a não ser com `forcar` (a pessoa escolheu salvar por cima)."""
        rnc.chegada = rnc.chegada or (agora or datetime.datetime.now())
        self._conferir(rnc)
        campos = ", ".join(f"{c} = ?" for c in self._CAMPOS)
        with self._conexao:
            self._conexao.execute("BEGIN IMMEDIATE")
            if self.numero_em_uso(rnc.numero, rnc.id):
                raise ErroDeValidacao([f"O número {rnc.numero} já é de outra RNC."])
            self._marcar_versao("rnc", rnc, forcar, agora or datetime.datetime.now())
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
        nomes = [n for (n,) in self._conexao.execute(
            "SELECT cliente FROM rnc UNION ALL SELECT cliente FROM devolucao WHERE cliente != ''")]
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

    # ---------------------------------------------------------------- devolução (RRDM)
    # Desde a 1.2.0 é um registro próprio (sem precisar de RNC), com Lixeira e número editável.

    _CAMPOS_DEV = ("numero", "cliente", "operacao", "produto", "lote", "motivo", "origem",
                   "motivo_tipo",
                   "descricao", "pdf", "nf_cliente", "quantidade_kg", "recebida_em",
                   "autorizado_por", "motorista", "analise", "analise_responsavel",
                   "analise_data", "disposicao_diretoria", "disposicao_responsavel",
                   "disposicao_data", "fat_entrada_nf", "fat_novos_lotes", "fat_estorno",
                   "fat_sefaz", "faturamento_responsavel", "faturamento_data",
                   "comentarios_financeiro", "acoes_obs")

    @staticmethod
    def _valores_dev(d: Devolucao) -> tuple:
        def dia(valor):
            return valor.isoformat() if valor else None
        return (d.numero.strip(), limpo(d.cliente), d.operacao, d.produto.strip(),
                d.lote.strip(), d.motivo, d.origem, d.motivo_tipo, d.descricao.strip(), d.pdf,
                d.nf_cliente.strip(), d.quantidade_kg, dia(d.recebida_em),
                d.autorizado_por.strip(), d.motorista.strip(), d.analise.strip(),
                d.analise_responsavel.strip(), dia(d.analise_data),
                d.disposicao_diretoria.strip(), d.disposicao_responsavel.strip(),
                dia(d.disposicao_data), int(d.fat_entrada_nf), int(d.fat_novos_lotes),
                int(d.fat_estorno), int(d.fat_sefaz), d.faturamento_responsavel.strip(),
                dia(d.faturamento_data), d.comentarios_financeiro.strip(), d.acoes_obs.strip())

    def _devolucao(self, linha: sqlite3.Row) -> Devolucao:
        def dia(valor):
            return datetime.date.fromisoformat(valor[:10]) if valor else None

        def hora(valor):
            return datetime.datetime.fromisoformat(valor) if valor else None
        pesagens = [Pesagem(p["nf_mg"] or "", p["vol_of"] or "", p["bruto_kg"], p["tara_kg"])
                    for p in self._conexao.execute(
                        "SELECT * FROM devolucao_pesagem WHERE devolucao_id = ? ORDER BY ordem",
                        (linha["id"],))]
        pdfs = [p["caminho"] for p in self._conexao.execute(
            "SELECT caminho FROM devolucao_pdf WHERE devolucao_id = ? ORDER BY ordem",
            (linha["id"],))]
        if not pdfs and linha["pdf"]:          # devolução de antes da versão 9
            pdfs = [linha["pdf"]]
        lotes = [p["lote"] for p in self._conexao.execute(
            "SELECT lote FROM devolucao_lote WHERE devolucao_id = ? ORDER BY ordem",
            (linha["id"],))]
        return _versao_da_linha(Devolucao(
            pdfs=pdfs, lotes_criados=lotes, acoes_obs=linha["acoes_obs"] or "",
            numero=linha["numero"], cliente=linha["cliente"] or "", operacao=linha["operacao"],
            produto=linha["produto"] or "", lote=linha["lote"] or "", motivo=linha["motivo"],
            origem=linha["origem"], motivo_tipo=linha["motivo_tipo"],
            descricao=linha["descricao"] or "", pdf=linha["pdf"],
            nf_cliente=linha["nf_cliente"] or "", quantidade_kg=linha["quantidade_kg"],
            recebida_em=dia(linha["recebida_em"]),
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
            lancado_por=linha["lancado_por"] or "", criado_em=hora(linha["criado_em"]),
            id=linha["id"], rnc_id=linha["rnc_id"], excluida_em=hora(linha["excluida_em"]),
            excluida_por=linha["excluida_por"] or ""), linha)

    def _inicial_rrdm(self) -> str | None:
        return self._metadado("numero_inicial_rrdm") or RRDM_INICIAL

    def proximo_rrdm(self, ano: int) -> str:
        """Conta todas as devoluções, inclusive as da Lixeira (número nunca se repete)."""
        numeros = [n for (n,) in self._conexao.execute("SELECT numero FROM devolucao")]
        return proximo_numero(numeros, ano, self._inicial_rrdm())

    def rrdm_em_uso(self, numero: str, menos_id: int | None = None) -> bool:
        """Outra devolução (inclusive na Lixeira) já tem este número?"""
        linha = self._conexao.execute(
            "SELECT 1 FROM devolucao WHERE numero = ? AND id IS NOT ?", (numero.strip(), menos_id))
        return linha.fetchone() is not None

    def obter_devolucao(self, id_devolucao: int) -> Devolucao | None:
        linha = self._conexao.execute(
            "SELECT * FROM devolucao WHERE id = ?", (id_devolucao,)).fetchone()
        return self._devolucao(linha) if linha else None

    def listar_devolucoes(self, lixeira: bool = False) -> list[Devolucao]:
        """Mais novas primeiro. `lixeira=True` lista só as excluídas."""
        filtro = "IS NOT NULL" if lixeira else "IS NULL"
        linhas = self._conexao.execute(
            f"SELECT * FROM devolucao WHERE excluida_em {filtro} "
            "ORDER BY recebida_em DESC, id DESC")
        return [self._devolucao(linha) for linha in linhas]

    @_escrita
    def salvar_devolucao(self, devolucao: Devolucao, agora: datetime.datetime | None = None,
                         forcar: bool = False, numero_digitado: bool = False) -> Devolucao:
        """Inclui ou altera; as linhas de pesagem são regravadas. Número sugerido e já usado
        (outro computador gravou antes): pega o próximo livre. Digitado e já usado: recusa."""
        agora = agora or datetime.datetime.now()
        devolucao.recebida_em = devolucao.recebida_em or agora.date()   # em branco = hoje
        erros = conferir_devolucao(devolucao)
        if erros:
            raise ErroDeValidacao(erros)
        repetido = [f"O número RRDM {devolucao.numero} já é de outra devolução."]
        with self._conexao:
            self._conexao.execute("BEGIN IMMEDIATE")
            if devolucao.id is None:
                usados = [n for (n,) in self._conexao.execute("SELECT numero FROM devolucao")]
                if devolucao.numero in usados and numero_digitado:
                    raise ErroDeValidacao(repetido)
                if not devolucao.numero or devolucao.numero in usados:
                    ano = (devolucao.recebida_em or agora).year
                    devolucao.numero = proximo_numero(usados, ano, self._inicial_rrdm())
                colunas = ", ".join(self._CAMPOS_DEV + ("rnc_id", "lancado_por", "criado_em"))
                marcas = ", ".join("?" * (len(self._CAMPOS_DEV) + 3))
                cursor = self._conexao.execute(
                    f"INSERT INTO devolucao ({colunas}) VALUES ({marcas})",
                    self._valores_dev(devolucao)
                    + (devolucao.rnc_id, devolucao.lancado_por,
                       agora.isoformat(timespec="seconds")))
                devolucao.id, devolucao.criado_em = cursor.lastrowid, agora
                self._nova_versao("devolucao", devolucao, agora)
            else:
                if self.rrdm_em_uso(devolucao.numero, devolucao.id):
                    raise ErroDeValidacao(repetido)
                self._marcar_versao("devolucao", devolucao, forcar, agora)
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
            for tabela, itens in (("devolucao_pdf", devolucao.pdfs),
                                  ("devolucao_lote", devolucao.lotes_criados)):
                self._conexao.execute(f"DELETE FROM {tabela} WHERE devolucao_id = ?",
                                      (devolucao.id,))
                for ordem, item in enumerate(i for i in itens if i and i.strip()):
                    self._conexao.execute(f"INSERT INTO {tabela} VALUES (?, ?, ?)",
                                          (devolucao.id, ordem, item.strip()))
        return devolucao

    @_escrita
    def excluir_devolucao(self, id_devolucao: int, usuario: str,
                          agora: datetime.datetime | None = None) -> None:
        """Manda para a Lixeira (de onde se restaura)."""
        agora = agora or datetime.datetime.now()
        with self._conexao:
            self._conexao.execute(
                "UPDATE devolucao SET excluida_em = ?, excluida_por = ? WHERE id = ?",
                (agora.isoformat(timespec="seconds"), usuario, id_devolucao))

    @_escrita
    def restaurar_devolucao(self, id_devolucao: int) -> None:
        with self._conexao:
            self._conexao.execute(
                "UPDATE devolucao SET excluida_em = NULL, excluida_por = NULL WHERE id = ?",
                (id_devolucao,))

    @_escrita
    def excluir_devolucao_permanente(self, id_devolucao: int) -> None:
        """Apaga de vez (só o que já está na Lixeira; a pesagem vai junto)."""
        with self._conexao:
            self._conexao.execute(
                "DELETE FROM devolucao WHERE id = ? AND excluida_em IS NOT NULL", (id_devolucao,))

    # ---------------------------------------------------------------- ação corretiva (fase 0.4)

    _CAMPOS_AC = ("titulo", "problema", "abrangencia", "contencao", "contencao_feita_em",
                  "etapa_ocorrencia", "etapa_deteccao", "modo_falha", "causa_ocorrencia",
                  "causa_deteccao", "padronizar_texto", "eficacia_texto", "eficacia_resultado",
                  "encerrada_em")

    @staticmethod
    def _valores_ac(a: AcaoCorretiva) -> tuple:
        def iso(valor):
            if valor is None:
                return None
            if isinstance(valor, datetime.datetime):
                return valor.isoformat(timespec="minutes")
            return valor.isoformat()
        return (a.titulo.strip(), a.problema.strip(), a.abrangencia.strip(), a.contencao.strip(),
                iso(a.contencao_feita_em), a.etapa_ocorrencia, a.etapa_deteccao,
                a.modo_falha.strip(), a.causa_ocorrencia.strip(), a.causa_deteccao.strip(),
                a.padronizar_texto.strip(), a.eficacia_texto.strip(), a.eficacia_resultado,
                iso(a.encerrada_em))

    def proximo_ac(self, ano: int) -> str:
        numeros = [n for (n,) in self._conexao.execute("SELECT numero FROM acao_corretiva")]
        return proximo_numero(numeros, ano, self._metadado("numero_inicial_ac") or AC_INICIAL)

    def _acao(self, linha: sqlite3.Row) -> AcaoCorretiva:
        def dia(valor):
            return datetime.date.fromisoformat(valor) if valor else None

        def hora(valor):
            return datetime.datetime.fromisoformat(valor) if valor else None
        id_acao = linha["id"]
        itens: dict[str, list[str]] = {}
        for grupo, texto in self._conexao.execute(
                "SELECT grupo, texto FROM acao_item WHERE acao_id = ? ORDER BY grupo, ordem",
                (id_acao,)):
            itens.setdefault(grupo, []).append(texto)
        tarefas = [Tarefa(t["descricao"] or "", t["tipo"], t["responsavel"] or "", dia(t["prazo"]),
                          t["custo"], dia(t["concluida_em"]))
                   for t in self._conexao.execute(
                       "SELECT * FROM acao_tarefa WHERE acao_id = ? ORDER BY ordem", (id_acao,))]
        rncs = [r for (r,) in self._conexao.execute(
            "SELECT rnc_id FROM acao_rnc WHERE acao_id = ? ORDER BY rnc_id", (id_acao,))]
        return _versao_da_linha(AcaoCorretiva(
            rnc_ids=rncs, numero=linha["numero"], aberta_em=hora(linha["aberta_em"]),
            titulo=linha["titulo"] or "", problema=linha["problema"] or "",
            abrangencia=linha["abrangencia"] or "", equipe=itens.get("equipe", []),
            contencao=linha["contencao"] or "",
            contencao_feita_em=hora(linha["contencao_feita_em"]),
            etapa_ocorrencia=linha["etapa_ocorrencia"], etapa_deteccao=linha["etapa_deteccao"],
            modo_falha=linha["modo_falha"] or "",
            ishikawa={m: itens[f"ishikawa:{m}"] for m, _ in SEIS_M if f"ishikawa:{m}" in itens},
            porques_ocorrencia=itens.get("porque_ocorrencia", []),
            porques_deteccao=itens.get("porque_deteccao", []),
            causa_ocorrencia=linha["causa_ocorrencia"] or "",
            causa_deteccao=linha["causa_deteccao"] or "", tarefas=tarefas,
            padronizar=itens.get("padronizar", []),
            padronizar_texto=linha["padronizar_texto"] or "",
            eficacia_texto=linha["eficacia_texto"] or "",
            eficacia_resultado=linha["eficacia_resultado"],
            encerrada_em=dia(linha["encerrada_em"]), lancado_por=linha["lancado_por"] or "",
            criado_em=hora(linha["criado_em"]), id=id_acao,
            excluida_em=hora(linha["excluida_em"]), excluida_por=linha["excluida_por"]), linha)

    def obter_acao(self, id_acao: int) -> AcaoCorretiva | None:
        linha = self._conexao.execute(
            "SELECT * FROM acao_corretiva WHERE id = ?", (id_acao,)).fetchone()
        return self._acao(linha) if linha else None

    def listar_acoes(self, lixeira: bool = False) -> list[AcaoCorretiva]:
        """Mais novas primeiro. `lixeira=True` lista só as excluídas."""
        filtro = "IS NOT NULL" if lixeira else "IS NULL"
        linhas = self._conexao.execute(
            f"SELECT * FROM acao_corretiva WHERE excluida_em {filtro} "
            "ORDER BY aberta_em DESC, id DESC").fetchall()
        return [self._acao(linha) for linha in linhas]

    def acoes_da_rnc(self) -> dict[int, list[tuple[int, str]]]:
        """rnc_id → [(id, número)] das ações fora da Lixeira (lista de RNCs e botão da RNC)."""
        resultado: dict[int, list[tuple[int, str]]] = {}
        for rnc_id, id_acao, numero in self._conexao.execute(
                "SELECT ar.rnc_id, a.id, a.numero FROM acao_rnc ar "
                "JOIN acao_corretiva a ON a.id = ar.acao_id "
                "WHERE a.excluida_em IS NULL ORDER BY a.numero"):
            resultado.setdefault(rnc_id, []).append((id_acao, numero))
        return resultado

    def nomes_pessoas(self) -> list[str]:
        """Nomes já usados na equipe e como responsáveis (sugestões, grafia da maioria)."""
        nomes = [n for (n,) in self._conexao.execute(
            "SELECT texto FROM acao_item WHERE grupo = 'equipe' "
            "UNION ALL SELECT responsavel FROM acao_tarefa WHERE responsavel <> ''")]
        return sorted(grafias_preferidas(nomes).values(), key=chave)

    @_escrita
    def salvar_acao(self, acao: AcaoCorretiva, agora: datetime.datetime | None = None,
                    forcar: bool = False) -> AcaoCorretiva:
        """Inclui (com o próximo AC livre) ou altera; as listas e tarefas são regravadas."""
        erros = conferir_acao(acao)
        if any(self.obter_rnc(rnc_id) is None for rnc_id in acao.rnc_ids):
            erros.append("A ação está ligada a uma RNC que não existe mais.")
        if erros:
            raise ErroDeValidacao(erros)
        agora = agora or datetime.datetime.now()
        acao.aberta_em = acao.aberta_em or agora
        with self._conexao:
            self._conexao.execute("BEGIN IMMEDIATE")
            if acao.id is None:
                usados = [n for (n,) in self._conexao.execute(
                    "SELECT numero FROM acao_corretiva")]
                if not acao.numero or acao.numero in usados:
                    acao.numero = proximo_numero(
                        usados, acao.aberta_em.year,
                        self._metadado("numero_inicial_ac") or AC_INICIAL)
                colunas = ", ".join(("numero", "aberta_em") + self._CAMPOS_AC
                                    + ("lancado_por", "criado_em"))
                marcas = ", ".join("?" * (len(self._CAMPOS_AC) + 4))
                cursor = self._conexao.execute(
                    f"INSERT INTO acao_corretiva ({colunas}) VALUES ({marcas})",
                    (acao.numero, acao.aberta_em.isoformat(timespec="minutes"))
                    + self._valores_ac(acao)
                    + (acao.lancado_por, agora.isoformat(timespec="seconds")))
                acao.id, acao.criado_em = cursor.lastrowid, agora
                self._nova_versao("acao_corretiva", acao, agora)
            else:
                self._marcar_versao("acao_corretiva", acao, forcar, agora)
                campos = ", ".join(f"{c} = ?" for c in ("aberta_em",) + self._CAMPOS_AC)
                self._conexao.execute(
                    f"UPDATE acao_corretiva SET {campos} WHERE id = ?",
                    (acao.aberta_em.isoformat(timespec="minutes"),) + self._valores_ac(acao)
                    + (acao.id,))
            for tabela in ("acao_rnc", "acao_item", "acao_tarefa"):
                self._conexao.execute(f"DELETE FROM {tabela} WHERE acao_id = ?", (acao.id,))
            for rnc_id in dict.fromkeys(acao.rnc_ids):
                self._conexao.execute("INSERT INTO acao_rnc VALUES (?, ?)", (acao.id, rnc_id))
            grupos = {"equipe": acao.equipe, "padronizar": acao.padronizar,
                      "porque_ocorrencia": acao.porques_ocorrencia,
                      "porque_deteccao": acao.porques_deteccao}
            grupos.update({f"ishikawa:{m}": textos for m, textos in acao.ishikawa.items()})
            for grupo, textos in grupos.items():
                # os porquês guardam a posição (o 3º continua 3º mesmo com o 2º vazio)
                posicional = grupo.startswith("porque")
                ordem = 0
                for indice, texto in enumerate(textos):
                    resto = any(t.strip() for t in textos[indice:])
                    if texto.strip() or (posicional and resto):
                        self._conexao.execute("INSERT INTO acao_item VALUES (?, ?, ?, ?)",
                                              (acao.id, grupo, ordem, texto.strip()))
                        ordem += 1
            for ordem, tarefa in enumerate(t for t in acao.tarefas if not t.vazia()):
                self._conexao.execute(
                    "INSERT INTO acao_tarefa VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (acao.id, ordem, tarefa.descricao.strip(), tarefa.tipo,
                     tarefa.responsavel.strip(),
                     tarefa.prazo.isoformat() if tarefa.prazo else None, tarefa.custo,
                     tarefa.concluida_em.isoformat() if tarefa.concluida_em else None))
        return acao

    @_escrita
    def excluir_acao(self, id_acao: int, usuario: str,
                     agora: datetime.datetime | None = None) -> None:
        """Manda para a Lixeira (de onde se restaura)."""
        agora = agora or datetime.datetime.now()
        with self._conexao:
            self._conexao.execute(
                "UPDATE acao_corretiva SET excluida_em = ?, excluida_por = ? WHERE id = ?",
                (agora.isoformat(timespec="seconds"), usuario, id_acao))

    @_escrita
    def restaurar_acao(self, id_acao: int) -> None:
        with self._conexao:
            self._conexao.execute("UPDATE acao_corretiva SET excluida_em = NULL, "
                                  "excluida_por = NULL WHERE id = ?", (id_acao,))

    @_escrita
    def excluir_acao_permanente(self, id_acao: int) -> None:
        """Apaga de vez (só o que já está na Lixeira; a tela pede confirmação)."""
        with self._conexao:
            self._conexao.execute(
                "DELETE FROM acao_corretiva WHERE id = ? AND excluida_em IS NOT NULL",
                (id_acao,))

    # ---------------------------------------------------------------- lições (fase 0.5)

    _CAMPOS_LICAO = ("titulo", "defeito", "acao_id", "data", "o_que_aconteceu", "causa",
                     "aprendizado", "o_que_mudou", "autor")

    @staticmethod
    def _licao(linha: sqlite3.Row) -> Licao:
        def hora(valor):
            return datetime.datetime.fromisoformat(valor) if valor else None
        return _versao_da_linha(Licao(
            titulo=linha["titulo"], defeito=linha["defeito"], acao_id=linha["acao_id"],
            data=datetime.date.fromisoformat(linha["data"]) if linha["data"] else None,
            o_que_aconteceu=linha["o_que_aconteceu"] or "", causa=linha["causa"] or "",
            aprendizado=linha["aprendizado"] or "", o_que_mudou=linha["o_que_mudou"] or "",
            autor=linha["autor"] or "", criado_em=hora(linha["criado_em"]), id=linha["id"],
            excluida_em=hora(linha["excluida_em"]), excluida_por=linha["excluida_por"]), linha)

    def obter_licao(self, id_licao: int) -> Licao | None:
        linha = self._conexao.execute(
            "SELECT * FROM licao WHERE id = ?", (id_licao,)).fetchone()
        return self._licao(linha) if linha else None

    def listar_licoes(self, lixeira: bool = False, defeito: str | None = None) -> list[Licao]:
        """Mais novas primeiro; `defeito` filtra (para mostrar na RNC)."""
        sql = "SELECT * FROM licao WHERE excluida_em " + ("IS NOT NULL" if lixeira else "IS NULL")
        parametros: tuple = ()
        if defeito:
            sql += " AND defeito = ?"
            parametros = (defeito,)
        sql += " ORDER BY data DESC, id DESC"
        return [self._licao(linha) for linha in self._conexao.execute(sql, parametros)]

    def licoes_da_acao(self, id_acao: int) -> list[Licao]:
        return [self._licao(linha) for linha in self._conexao.execute(
            "SELECT * FROM licao WHERE acao_id = ? AND excluida_em IS NULL ORDER BY id",
            (id_acao,))]

    @_escrita
    def salvar_licao(self, licao: Licao, agora: datetime.datetime | None = None,
                     forcar: bool = False) -> Licao:
        erros = conferir_licao(licao)
        if erros:
            raise ErroDeValidacao(erros)
        agora = agora or datetime.datetime.now()
        licao.data = licao.data or agora.date()
        valores = (licao.titulo.strip(), licao.defeito, licao.acao_id, licao.data.isoformat(),
                   licao.o_que_aconteceu.strip(), licao.causa.strip(),
                   licao.aprendizado.strip(), licao.o_que_mudou.strip(), licao.autor)
        with self._conexao:
            self._conexao.execute("BEGIN IMMEDIATE")
            if licao.id is None:
                colunas = ", ".join(self._CAMPOS_LICAO + ("criado_em",))
                marcas = ", ".join("?" * (len(self._CAMPOS_LICAO) + 1))
                cursor = self._conexao.execute(
                    f"INSERT INTO licao ({colunas}) VALUES ({marcas})",
                    valores + (agora.isoformat(timespec="seconds"),))
                licao.id, licao.criado_em = cursor.lastrowid, agora
                self._nova_versao("licao", licao, agora)
            else:
                self._marcar_versao("licao", licao, forcar, agora)
                campos = ", ".join(f"{c} = ?" for c in self._CAMPOS_LICAO)
                self._conexao.execute(f"UPDATE licao SET {campos} WHERE id = ?",
                                      valores + (licao.id,))
        return licao

    @_escrita
    def excluir_licao(self, id_licao: int, usuario: str,
                      agora: datetime.datetime | None = None) -> None:
        """Manda para a Lixeira (de onde se restaura)."""
        agora = agora or datetime.datetime.now()
        with self._conexao:
            self._conexao.execute(
                "UPDATE licao SET excluida_em = ?, excluida_por = ? WHERE id = ?",
                (agora.isoformat(timespec="seconds"), usuario, id_licao))

    @_escrita
    def restaurar_licao(self, id_licao: int) -> None:
        with self._conexao:
            self._conexao.execute(
                "UPDATE licao SET excluida_em = NULL, excluida_por = NULL WHERE id = ?",
                (id_licao,))

    @_escrita
    def excluir_licao_permanente(self, id_licao: int) -> None:
        """Apaga de vez (só o que já está na Lixeira; a tela pede confirmação)."""
        with self._conexao:
            self._conexao.execute(
                "DELETE FROM licao WHERE id = ? AND excluida_em IS NOT NULL", (id_licao,))

    # ---------------------------------------------------------------- PDF digitalizado

    def pasta_pdfs(self) -> str | None:
        return self._metadado("pasta_pdfs")

    @_escrita
    def definir_pasta_pdfs(self, pasta: str) -> None:
        with self._conexao:
            self._conexao.execute(
                "INSERT OR REPLACE INTO metadados (chave, valor) VALUES ('pasta_pdfs', ?)",
                (pasta,))

    def pdfs_da_rnc(self, id_rnc: int | None, pdf_antigo: str | None = None) -> list[str]:
        """Os PDFs ligados à RNC (a RNC de antes da 1.4.0 tinha um só, na coluna `pdf`)."""
        if id_rnc is None:
            return []
        lista = [p["caminho"] for p in self._conexao.execute(
            "SELECT caminho FROM rnc_pdf WHERE rnc_id = ? ORDER BY ordem", (id_rnc,))]
        return lista or ([pdf_antigo] if pdf_antigo else [])

    @_escrita
    def gravar_pdfs_rnc(self, id_rnc: int, caminhos: list[str]) -> None:
        """Troca a lista de PDFs da RNC (o primeiro também vai na coluna `pdf`)."""
        with self._conexao:
            self._conexao.execute("DELETE FROM rnc_pdf WHERE rnc_id = ?", (id_rnc,))
            for ordem, caminho in enumerate(caminhos):
                self._conexao.execute("INSERT INTO rnc_pdf VALUES (?, ?, ?)",
                                      (id_rnc, ordem, caminho))
            self._conexao.execute("UPDATE rnc SET pdf = ? WHERE id = ?",
                                  (caminhos[0] if caminhos else None, id_rnc))

    def copiar_pdf(self, origem: Path, numero: str, prefixo: str = "RNC",
                   varios: bool = False) -> str:
        """Copia o PDF para `<pasta_pdfs>/<ano>/RNC_NNN-AA.pdf` (ou RRDM_…) e devolve o caminho
        novo (a ficha guarda o caminho ao salvar). Sem pasta ou sem arquivo = erro."""
        pasta = self.pasta_pdfs()
        if not pasta:
            raise ErroDeValidacao(["Escolha primeiro a pasta da rede onde ficam os PDFs."])
        origem = Path(origem)
        if not origem.is_file():
            raise ErroDeValidacao([f"Arquivo não encontrado: {origem}"])
        partes = separar(numero)
        ano = f"20{partes[1]:02d}" if partes else "sem_ano"
        base = f"{prefixo}_{numero.replace('/', '-')}"
        destino = Path(pasta) / ano / f"{base}.pdf"
        if varios:   # mais de um PDF na mesma ficha: _2, _3… (nunca por cima de outro)
            contador = 1
            while destino.exists() and origem.resolve() != destino.resolve():
                contador += 1
                destino = Path(pasta) / ano / f"{base}_{contador}.pdf"
        destino.parent.mkdir(parents=True, exist_ok=True)
        if origem.resolve() != destino.resolve():
            shutil.copy2(origem, destino)
        return str(destino)
