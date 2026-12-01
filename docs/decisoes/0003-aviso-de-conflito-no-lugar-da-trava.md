# 0003 — Aviso de conflito por ficha no lugar da trava do programa inteiro

**Data:** 2026-11-30 · **Situação:** aceita

## Contexto
A trava herdada dos programas antigos deixava só uma pessoa editando o programa inteiro, mesmo
quando cada uma mexia numa RNC diferente. O usuário decidiu que só importa quando duas pessoas
mexem na **mesma** RNC (ou devolução, ação corretiva, lição).

## Decisão
Sem trava: todos editam. Cada ficha guarda um número de versão, que sobe a cada gravação, e quem
salvou por último (usuário do Windows e PC) e quando. Ao salvar, se a versão no banco já não é a
que foi aberta, a gravação é recusada e a tela pergunta: **Ver o que foi salvo**, **Salvar o meu
por cima** ou **Voltar**. As listas se atualizam sozinhas a cada 30 segundos.

## Consequências
- Ninguém fica bloqueado; fichas diferentes nunca conflitam.
- No conflito, quem salvou por último decide; nada é sobrescrito sem a pessoa escolher.
- Bancos antigos ganham as colunas novas sozinhos ao abrir (esquema versão 6).
- A interface antiga (widgets) continua com a trava até ser aposentada.
