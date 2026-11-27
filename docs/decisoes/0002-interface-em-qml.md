# 0002 — Interface nova em QML (Qt Quick)

**Data:** 2026-11-27 · **Situação:** aceita, em andamento (fase 0.7)

## Contexto
A interface feita com PySide6 Widgets funciona, mas o visual escolhido (Material 3: cartões
bem arredondados, menu em pílula, animações) é difícil de chegar com folhas de estilo. Também havia
a vontade de aprender um jeito novo de fazer telas. O programa continua precisando virar `.exe`,
sem servidor (Streamlit e parecidos ficaram de fora).

## Opções comparadas (maquetes da tela Painel)
QML (Qt Quick), pywebview, Flet, Electron e Tauri.

## Decisão
**QML**, com o visual da maquete do Flet. Continua sendo Qt/PySide6: as camadas `regras/` e
`dados/` não mudam, o `.exe` continua sendo gerado pelo PyInstaller e as telas antigas funcionam
juntas durante a troca.

## Como a troca é feita
- `interface_qml/ponte.py`: um `QObject` que entrega os dados ao QML (propriedades) e recebe os
  cliques (slots). O QML só desenha.
- Uma página por vez. Enquanto uma página não é refeita, o menu abre a tela antiga nela, e as
  fichas antigas (ex.: NOVA RNC) abrem por cima da janela QML.
- No fim, o `app.py` principal passa a abrir a janela QML, com a trava de edição.

## Consequências
- Visual mais moderno e fácil de mudar (cores e tamanhos num só lugar).
- Durante a troca existem duas interfaces no projeto; a antiga sai quando tudo estiver em QML.
