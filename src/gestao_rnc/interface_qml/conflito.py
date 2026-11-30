"""Duas pessoas na mesma ficha (ADR 0003): ninguém trava o programa inteiro.

Ao salvar, se outra pessoa salvou a mesma ficha depois que ela foi aberta aqui, o banco recusa
(`ConflitoDeEdicao`) e a pessoa escolhe: ver o que foi salvo, salvar o seu por cima ou voltar.
"""

from collections.abc import Callable

from PySide6.QtWidgets import QMessageBox, QWidget

from gestao_rnc.dados.repositorio import ConflitoDeEdicao

VER = "ver"          # a pessoa quer ver a ficha como a outra pessoa deixou
VOLTAR = "voltar"    # não fez nada (continua com o que digitou)

# Os testes trocam esta função para escolher sem abrir a caixa.
def perguntar(janela: QWidget | None, nome: str, conflito: ConflitoDeEdicao) -> str:
    """"ver", "por_cima" ou "" (voltar)."""
    quem = conflito.alterado_por or "Outra pessoa"
    caixa = QMessageBox(
        QMessageBox.Warning, "Outra pessoa salvou esta ficha",
        f"{quem} salvou a {nome} em {conflito.alterado_em}, enquanto você editava.\n\n"
        "O que você quer fazer?", parent=janela)
    ver = caixa.addButton("Ver o que foi salvo", QMessageBox.AcceptRole)
    por_cima = caixa.addButton("Salvar o meu por cima", QMessageBox.DestructiveRole)
    caixa.addButton("Voltar", QMessageBox.RejectRole)
    caixa.exec()
    return {ver: "ver", por_cima: "por_cima"}.get(caixa.clickedButton(), "")


def gravar(janela: QWidget | None, nome: str, salvar: Callable[[bool], object]):
    """Chama `salvar(forcar)`; no conflito pergunta. Devolve o que `salvar` devolveu, ou
    VER / VOLTAR."""
    try:
        return salvar(False)
    except ConflitoDeEdicao as conflito:
        escolha = perguntar(janela, nome, conflito)
    if escolha == "por_cima":
        return salvar(True)
    return VER if escolha == "ver" else VOLTAR
