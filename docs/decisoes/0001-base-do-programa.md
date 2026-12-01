# 0001 — Base do programa: desktop PySide6 com SQLite na pasta da rede

**Data:** 2026-11-24 · **Situação:** aceita

## Contexto
As não conformidades de produto são registradas só em papel e arquivadas: não há como saber o
que está aberto, quanto tempo levou, se houve ação corretiva nem o que se aprendeu. A empresa não
tem servidor dedicado; os programas internos rodam de uma pasta comum da rede.

## Decisão
- Programa desktop em **Python + PySide6**, empacotado em `.exe`, no mesmo padrão dos outros
  programas internos (camadas interface → regras → dados, tema escuro/claro, trava de edição).
- Banco **SQLite** na pasta de dados ao lado do `.exe`, em modo *journal* tradicional (nunca WAL),
  com `busy_timeout`, backup diário automático e acesso só pela classe `Repositorio`.
- **Trava de edição**: quem abre primeiro edita, os outros consultam.
- O papel continua sendo preenchido por quem encontra o problema; a Qualidade lança no programa,
  que dá o número (NNN/AA, consecutivo, recomeça a cada ano) e guarda a digitalização.

## Consequências
- Sem servidor nem instalação: atualizar é trocar o `.exe` com o programa fechado.
- Uso simultâneo limitado (1 editor por vez), suficiente para o volume esperado.
