<div align="center">

# 📋 Gestão de Não Conformidades

![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-rede-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-testes-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![Claude Code](https://img.shields.io/badge/Claude_Code-IA-D97757?style=for-the-badge&logo=anthropic&logoColor=white)
![Status](https://img.shields.io/badge/status-em_desenvolvimento-ffd54f?style=for-the-badge)

**Plataforma que integra o registro, a análise e o aprendizado das não conformidades de produto
de um centro de serviços de aço — do papel ao Power BI, com rastreabilidade de ponta a ponta.**

</div>

---

## 🎯 Visão Geral

| ❌ Problema | 💡 Solução | ✅ Resultado esperado |
|---|---|---|
| Registros só em papel, arquivados numa pasta | Registro no programa com número automático e o papel digitalizado anexado | Tudo rastreável e pesquisável |
| Ninguém sabe o que está aberto nem há quanto tempo | Situação de cada RNC e prazos com cores (no prazo, vencendo, atrasado) | Nada fica esquecido |
| Causa raiz quase nunca investigada | Análise 8D com espinha de peixe (Ishikawa 6M) desenhada e 5 Porquês | Ações sobre a causa, não só sobre o material |
| Mesmo defeito volta sem ninguém perceber | Aviso automático de reincidência | Ação corretiva aberta na hora certa |
| Nada se aprende com o que já aconteceu | Verificação de eficácia + base de lições aprendidas | Melhoria contínua (PDCA) |
| Sem números para decidir | Exportação automática para Power BI | Pareto, escape, prazos e devoluções |

```mermaid
mindmap
  root((Gestão de RNC))
    Registro
      Número automático
      Papel digitalizado
      Devolução ligada
    Prazos
      Avaliação do material
      Causa raiz
      Ação e eficácia
    Análise 8D
      Espinha de peixe
      5 Porquês
      Lições aprendidas
    Indicadores
      Pareto
      Power BI
```

## 🏗️ Arquitetura

```mermaid
flowchart LR
    I[Interface<br/>PySide6] --> R[Regras<br/>prazos, trava, 8D]
    R --> D[Dados<br/>Repositório]
    D --> B[(SQLite<br/>pasta da rede)]
    B --> K[Backup diário]
    B --> P[Exportação<br/>Power BI]
```

| Tecnologia | Aplicação no projeto |
|---|---|
| Python | Regras de negócio e testes |
| PySide6 (Qt) | Janelas no padrão visual da empresa (modo escuro e claro) |
| SQLite | Banco na pasta da rede, com trava de edição e backup diário |
| pytest | Testes automáticos, inclusive da janela (modo offscreen) |
| ruff | Revisão automática do código |
| Power BI | Painéis de indicadores (próximas fases) |

## 🛠️ Como foi desenvolvido

- Estudo piloto com uma amostra real antes de programar (Pareto, reincidência, falhas do formulário).
- Processo desenhado segundo ISO 9001 e IATF 16949 (contenção, causa raiz, ação, eficácia).
- Cada fase em uma branch com Pull Request; decisões registradas em [`docs/decisoes`](docs/decisoes).
- Ideias de artigos acadêmicos cruzadas com o código, para as próximas fases, em [`docs/ideias`](docs/ideias).

### 🗺️ Roteiro

- [x] **0.1** — Base: janela no padrão, banco na rede, trava de edição, backup diário
- [ ] **0.2** — Registro da RNC (número automático, códigos de defeito/origem, digitalização, Lixeira)
- [ ] **0.3** — Devolução ligada à RNC (conferência de peso, reinspeção)
- [ ] **0.4** — Situação, prazos e painel (aviso de reincidência, configurações)
- [ ] **0.5** — Análise 8D com espinha de peixe e 5 Porquês
- [ ] **0.6** — Eficácia e lições aprendidas
- [ ] **0.7** — Exportação e painel Power BI
- [ ] **0.8** — Glossário, PDF e demonstração
- [ ] **1.0.0** — Em uso na empresa

<details>
<summary>📁 Estrutura do repositório</summary>

```
src/gestao_rnc/
├── dados/        banco, backup, repositório
├── regras/       regras de negócio (trava de edição…)
└── interface/    janelas, tema, ícones
tests/            testes automáticos
docs/decisoes/    registros de decisão (ADR)
```
</details>

---

<div align="center">

**Cada não conformidade registrada é uma chance de melhorar — desde que alguém aprenda com ela.**

</div>
