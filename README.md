<p align="center">
  <b>🌐 Choose your language · Escolha o idioma</b><br/><br/>
  <img src="https://img.shields.io/badge/✓_Português-atual-1F6FEB?style=for-the-badge" alt="Português (atual)"/>
  <a href="README.en.md"><img src="https://img.shields.io/badge/English-read_in_English_→-2EA043?style=for-the-badge" alt="Read in English"/></a>
</p>

# 📋 Gestão de Não Conformidades

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/PySide6-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="PySide6"/>
  <img src="https://img.shields.io/badge/Qt_Quick-QML-41CD52?style=for-the-badge&logo=qt&logoColor=white" alt="QML"/>
  <img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite"/>
  <img src="https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black" alt="Power BI"/>
  <img src="https://img.shields.io/badge/pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="pytest"/>
</p>
<p align="center">
  <img src="https://img.shields.io/badge/PyInstaller-.exe-4B8BBE?style=for-the-badge&logo=python&logoColor=white" alt="PyInstaller"/>
  <img src="https://img.shields.io/badge/Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Windows"/>
  <img src="https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white" alt="Git"/>
  <img src="https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white" alt="GitHub"/>
  <img src="https://img.shields.io/badge/Claude_Code-D97757?style=for-the-badge&logo=claude&logoColor=white" alt="Claude Code"/>
</p>
<p align="center">
  <img src="https://img.shields.io/badge/área-gestão_da_qualidade-blue?style=flat-square" alt="Área"/>
  <img src="https://img.shields.io/badge/norma-ISO_9001_|_IATF_16949-6f42c1?style=flat-square" alt="Normas"/>
  <img src="https://img.shields.io/badge/tipo-aplicação_desktop-orange?style=flat-square" alt="Tipo"/>
  <img src="https://img.shields.io/badge/testes-pytest_(99)-brightgreen?style=flat-square" alt="Testes"/>
  <img src="https://img.shields.io/badge/idioma-pt--BR-green?style=flat-square" alt="Idioma"/>
  <img src="https://img.shields.io/badge/versão-1.0.0-success?style=flat-square" alt="Versão"/>
</p>

<p align="center">
  <b>Plataforma que integra o registro, a análise e o aprendizado das não conformidades de produto
  de um centro de serviços de aço — do papel ao Power BI, com rastreabilidade de ponta a ponta.</b><br/>
  Registro da RNC com número automático e papel digitalizado, devolução ligada, ação corretiva 8D
  com espinha de peixe desenhada e 5 Porquês, lições aprendidas, indicadores com Pareto e
  exportação para o Power BI, modo claro e escuro e uso simultâneo numa pasta de rede.
</p>

<p align="center">
  <a href="#-visão-geral">Visão Geral</a> •
  <a href="#-em-números">Em números</a> •
  <a href="#-telas">Telas</a> •
  <a href="#-funcionalidades">Funcionalidades</a> •
  <a href="#-integração-com-o-power-bi">Power BI</a> •
  <a href="#-como-o-processo-funciona">Como funciona</a> •
  <a href="#-arquitetura">Arquitetura</a> •
  <a href="#-modelo-de-dados">Dados</a> •
  <a href="#-como-foi-desenvolvido">Desenvolvimento</a>
</p>

---

## 🎯 Visão Geral

O programa substitui o controle em papel das não conformidades (RNC) por um sistema único: cada
problema de produto é registrado, ligado à devolução do cliente, investigado até a causa raiz e
transformado em lição aprendida — e os números se formam sozinhos com o acúmulo dos registros.

| ❌ Problema | 💡 Solução | ✅ Resultado |
|---|---|---|
| Registros só em papel, arquivados numa pasta. | Registro no programa com **número automático** (NNN/AA) e o papel digitalizado anexado. | Tudo rastreável e pesquisável. |
| Ninguém sabe o que está aberto nem há quanto tempo. | **Situação de cada RNC** (completa / falta preencher), painel com o que está aberto e **prazo para avaliar** o material (horário útil). | Nada fica esquecido. |
| Causa raiz quase nunca investigada. | Análise **8D** com espinha de peixe (**Ishikawa 6M**) desenhada e **5 Porquês** de ocorrência e de detecção. | Ações sobre a causa, não só sobre o material. |
| Mesmo defeito volta sem ninguém perceber. | **Aviso automático de reincidência**: mesmo defeito 3× no mesmo cliente em 90 dias, ou detectado pelo cliente. | Ação corretiva aberta na hora certa. |
| Nada se aprende com o que já aconteceu. | **Verificação de eficácia** + base de **lições aprendidas**, mostradas na própria RNC do mesmo defeito. | Melhoria contínua (PDCA). |
| Sem números para decidir. | Página de **Indicadores** e **integração com o Power BI** (exportação com um clique e painel pronto). | Pareto, escape, origem, clientes e tempo de fechamento. |
| Texto livre impossível de somar. | **Códigos** de defeito (o quê) e origem (por quê), separados. | Pareto confiável, sem "Outros" escondendo o problema. |

```mermaid
mindmap
  root((Gestão de RNC))
    Registro
      Número automático
      Papel digitalizado
      Devolução ligada
      Códigos de defeito e origem
    Prazos
      Avaliação do material
      Contenção 24 h
      Eficácia 90 dias
    Análise 8D
      Espinha de peixe
      5 Porquês
      Lições aprendidas
    Indicadores
      Pareto
      Escape
      Power BI
    Uso em rede
      Vários ao mesmo tempo
      Aviso de conflito
      Backup diário
```

### 🎯 Objetivos

| | Objetivo |
|---|---|
| 📝 | Integrar os registros de não conformidade que hoje ficam só em papel. |
| 🔎 | Mostrar os maiores problemas e causas (Pareto) para atacar o que mais pesa. |
| 🔁 | Conduzir o **PDCA**: contenção, causa raiz, ação, eficácia e padronização. |
| 📉 | Reduzir as RNCs e as devoluções e acompanhar a queda nos indicadores. |
| 🔗 | Ligar RNC, devolução, ação corretiva e lição aprendida (rastreabilidade IATF). |
| 🧭 | Ajudar quem não é especialista: textos explicativos em todo o programa. |

---

## ⏱️ Impacto: antes × depois

| Tarefa | ⏳ Antes | ⚡ Depois | 📉 Ganho |
|---|---|---|---|
| Gestão da não conformidade | Não era feita de forma estruturada: papel arquivado, sem visão do conjunto | Registro único, rastreável e pesquisável, ligado à devolução, à causa raiz e à lição aprendida | 🆕 Passou a ser registrada, de forma muito melhor |
| Visualização de indicadores | Inexistente: texto livre impossível de somar | Pareto, escape, origem, clientes e tempo de fechamento, com painel do **Power BI** | 📊 Números que se formam sozinhos |
| Propostas de melhoria | Sem dados para sustentar a decisão | Análise **8D**, reincidência avisada, eficácia verificada e **PDCA** apoiados nos indicadores | 🔁 Mais chance de melhoria contínua |

> Sem tempo medido: o ganho aqui é de **qualidade, visibilidade e integração**.

---

## 📊 Em números

| | Número | O que significa |
|---|---|---|
| 🧪 | **99 testes automáticos** | Regras, banco e telas testados com dados fictícios (pytest; telas em modo *offscreen*). |
| 🐍 | **~11.300 linhas** de código + **~1.600** de testes | Python e QML, em camadas independentes. |
| 🖼️ | **22 telas e componentes QML** | Interface refeita em Qt Quick sobre as mesmas regras. |
| 🔀 | **9 pull requests** em **7 fases** | Cada fase numa branch própria, revisada antes de juntar. |
| 🏷️ | **Versão `v1.0.0`** | Versionamento semântico, versão visível na tela. |
| 📝 | **3 decisões de arquitetura** (ADRs) | Base do programa, interface em QML, aviso de conflito no lugar da trava. |
| 🗄️ | **10 tabelas** no banco | RNC, devolução, pesagem, ação corretiva e suas tarefas, lições e controle. |
| 🔢 | **23 códigos de defeito** em 7 famílias | Superfície, dimensional, forma, mecânica, identificação, logística e comercial. |

## 📸 Telas

> Todas as imagens usam um banco **100% fictício** (clientes, produtos, lotes e pessoas inventados).

<p align="center">
  <img src="docs/telas/01_painel_claro.png" alt="Painel" width="100%"/><br/>
  <i>Painel: RNCs do ano, devoluções do mês, ações abertas, eficácia a verificar, reincidência sem ação, últimas RNCs e Pareto.</i>
</p>

| | |
|---|---|
| <img src="docs/telas/03_ficha_rnc.png" alt="Ficha da RNC"/><br/><i>Ficha da RNC na ordem da folha de papel, com prazo para avaliar, devolução, ação e lições do defeito.</i> | <img src="docs/telas/05_ishikawa.png" alt="Ishikawa"/><br/><i>Ação corretiva 8D: espinha de peixe desenhada pelo programa e 5 Porquês.</i> |
| <img src="docs/telas/07_indicadores.png" alt="Indicadores"/><br/><i>Indicadores: Pareto com % acumulada, RNCs por mês, origem, família e cliente.</i> | <img src="docs/telas/01_painel_escuro.png" alt="Modo escuro"/><br/><i>Modo escuro, escolhido por cada pessoa no botão sol/lua.</i> |

<details>
<summary>🖼️ Mais telas</summary>

| | |
|---|---|
| <img src="docs/telas/02_rncs.png" alt="Lista de RNCs"/><br/><i>Lista de RNCs com pesquisa e situação.</i> | <img src="docs/telas/04_devolucao.png" alt="Devolução"/><br/><i>Ficha da devolução ligada à RNC, com pesagem e faturamento.</i> |
| <img src="docs/telas/06_acoes_8d.png" alt="Ações 8D"/><br/><i>D6: ações com tipo, responsável, prazo e custo.</i> | <img src="docs/telas/08_licoes.png" alt="Lições aprendidas"/><br/><i>Base de lições aprendidas com pesquisa.</i> |

</details>

## ✨ Funcionalidades

| Página | Recursos |
|---|---|
| 🏠 **Painel** | Cartões com RNCs do ano, devoluções do mês, ações abertas, eficácia a verificar e reincidência sem ação; últimas RNCs e Pareto do ano. |
| 📝 **RNCs** | Lista com pesquisa; ficha com número automático, cliente/fornecedor com sugestões, códigos de defeito e origem, detectado por, disposição, quantidades, NF/OF, PDF do papel anexado e prazo para avaliar. |
| 📦 **Devolução** | Ficha própria (numeração RRDM NNN/AA), uma por RNC: tabela NF / volume / bruto / tara / líquido com soma e aviso se não bate com a quantidade, análise, disposição da diretoria, faturamento e comentários do financeiro. |
| 🛠️ **Ações corretivas** | 8D completo (D1 a D8), uma ação ligando várias RNCs, Ishikawa desenhado, 5 Porquês de ocorrência e detecção, ações com custo em R$, padronização e eficácia. |
| 📘 **Lições aprendidas** | Nasce da ação (já preenchida) ou sozinha; aparece na RNC do mesmo defeito ("1 lição aprendida sobre este defeito — ver"). |
| 📊 **Indicadores** | Período (30 dias, 90 dias, 12 meses, tudo), cartões, Pareto, RNCs por mês, rankings e **Exportar para o Power BI**. |
| 🧺 **Lixeira** | Nada é apagado sem querer: restaurar ou excluir permanentemente, vendo quem excluiu e quando. |

<details>
<summary>🔢 Códigos de defeito</summary>

| Família | Códigos |
|---|---|
| Superfície | SUP-01 Oxidação · SUP-02 Risco · SUP-03 Mancha · SUP-04 Amassado/marca · SUP-05 Esfoliação |
| Dimensional | DIM-01 Espessura · DIM-02 Largura · DIM-03 Comprimento · DIM-04 Esquadro |
| Forma | FOR-01 Empeno · FOR-02 Abaulamento · FOR-03 Flecha · FOR-04 Ondulação |
| Mecânica | MEC-01 Dureza |
| Identificação | IDE-01 Etiqueta errada · IDE-02 Sem identificação · IDE-03 Misturado |
| Logística | LOG-01 Embalagem · LOG-02 Molhado · LOG-03 Quantidade |
| Comercial | COM-01 Não atende ao pedido · COM-02 Sem programa |
| Outros | OUT-99 (repetido 3× vira código novo) |

</details>

## 📈 Integração com o Power BI

O programa exporta os dados para o **Power BI** com um clique (página Indicadores → **Exportar
para o Power BI**). O painel lê os arquivos exportados e, com **Atualizar**, se monta sozinho com
os registros novos — sem digitar nada duas vezes.

<p align="center">
  <img src="docs/telas/09_powerbi.png" alt="Painel no Power BI" width="100%"/><br/>
  <i>Painel no Power BI (dados fictícios): total de RNCs, escape, kg envolvidos, Pareto com % acumulada, RNCs por mês, por origem e por cliente/fornecedor, com filtro por mês.</i>
</p>

```mermaid
flowchart LR
    A[🗄️ Banco do programa] -->|Exportar para o Power BI| B[📄 rncs.csv<br/>acoes_corretivas.csv<br/>acao_rnc.csv]
    B -->|Power Query| C[📊 Modelo + DAX<br/>Acumulado %, Escape %]
    C -->|Atualizar| D[📈 Painel]
```

| Arquivo exportado | Conteúdo |
|---|---|
| `rncs.csv` | Uma linha por RNC: data, mês, cliente, defeito, família, origem, escape, disposição, kg, devolução e ação ligada. |
| `acoes_corretivas.csv` | Uma linha por ação: abertura, situação, encerramento e **dias até encerrar**. |
| `acao_rnc.csv` | Ligação entre ações e RNCs (uma ação pode tratar várias RNCs). |

## 🔁 Como o processo funciona

```mermaid
flowchart LR
    A[📄 Folha de RNC<br/>preenchida na hora] --> B[📝 Lançada no programa<br/>número NNN/AA + PDF]
    B --> C{Teve devolução?}
    C -- sim --> D[📦 Ficha RRDM<br/>pesagem e faturamento]
    C -- não --> E
    D --> E{Reincidência ou<br/>achado pelo cliente?}
    E -- sim --> F[🛠️ Ação corretiva 8D<br/>Ishikawa + 5 Porquês]
    E -- não --> H
    F --> G[📘 Lição aprendida]
    G --> H[📊 Indicadores<br/>e Power BI]
```

| Etapa | Regra |
|---|---|
| **Número** | Consecutivo por ano (NNN/AA), recomeça em 001 no ano novo; quem lança escreve o número na folha antes de digitalizar. |
| **Prazo para avaliar** | 4 h úteis desde a chegada (2 h se o cliente está parado); horário útil de segunda a sexta. Só informativo. |
| **Sugestão de ação corretiva** | Mesmo defeito 3× no mesmo cliente em 90 dias, ou defeito achado pelo cliente — aviso amarelo. |
| **Prazos da ação** | Contenção em 24 h; eficácia verificada 90 dias depois da última ação concluída. |
| **Poucas travas** | Obrigatório só o mínimo (data e cliente/fornecedor); o que falta aparece em **amarelo**, sem impedir salvar nem encerrar. |
| **Escape** | % das RNCs achadas pelo cliente — mede se o defeito está saindo da empresa. |

| Cor | Significado |
|---|---|
| 🟢 Verde | Completa / certo |
| 🟡 Amarelo | Falta preencher / aviso |
| 🔴 Vermelho | Botão principal e erros |
| 🟣 Índigo | Destaques, ação corretiva ligada |

## 🏗️ Arquitetura

```mermaid
flowchart LR
    I[Interface<br/>QML / Qt Quick] --> P[Ponte<br/>Python ↔ QML]
    P --> R[Regras<br/>numeração, prazos, 8D, indicadores]
    R --> D[Dados<br/>Repositório]
    D --> B[(SQLite<br/>pasta da rede)]
    B --> K[Backup diário]
    B --> X[Exportação CSV<br/>Power BI]
```

- **Camadas independentes**: a regra de negócio não conhece a tela; a interface foi trocada de
  PySide6 Widgets para QML sem reescrever regras nem banco.
- **Uso em rede sem servidor**: `.exe` numa pasta comum, banco SQLite ao lado (journal
  tradicional, espera automática, transações curtas, backup diário).
- **Vários ao mesmo tempo**: cada ficha guarda versão, quem salvou e quando; se duas pessoas
  mexem na mesma ficha, o programa pergunta *Ver o que foi salvo / Salvar o meu por cima / Voltar*.
  Listas se atualizam sozinhas a cada 30 s.

| Tecnologia | Aplicação no projeto |
|---|---|
| Python | Regras de negócio, banco, ponte com a interface e testes |
| PySide6 / Qt Quick (QML) | Interface moderna com menu lateral, cartões, degradê, modo claro e escuro |
| QML Shapes | Gráficos do Pareto e espinha de peixe desenhados pelo próprio programa |
| SQLite | Banco na pasta da rede, com versão por ficha e backup diário |
| Power BI | Painel com Pareto, escape e rankings a partir dos CSV exportados |
| PyInstaller | `.exe` com lançador, distribuído numa pasta da rede |
| pytest | Testes automáticos, inclusive das telas (modo offscreen) |
| ruff | Revisão automática do código |
| Material Symbols | Ícones (licença Apache 2.0) |

## 🗄️ Modelo de dados

```mermaid
erDiagram
    RNC ||--o| DEVOLUCAO : "tem"
    DEVOLUCAO ||--o{ DEVOLUCAO_PESAGEM : "pesa"
    ACAO_CORRETIVA ||--o{ ACAO_RNC : "trata"
    RNC ||--o{ ACAO_RNC : "entra em"
    ACAO_CORRETIVA ||--o{ ACAO_TAREFA : "D6 ações"
    ACAO_CORRETIVA ||--o{ ACAO_ITEM : "Ishikawa, porquês, equipe"
    ACAO_CORRETIVA ||--o{ LICAO : "gera"
    RNC {
        text numero "NNN/AA"
        datetime chegada
        text cliente
        text defeito "código"
        text origem
        text detectado_por
        real quantidade_kg
        text disposicao
    }
    LICAO {
        text titulo
        text defeito
        text aprendizado
    }
```

RNCs, ações e lições têm **exclusão lógica** (vão para a Lixeira, a devolução vai junto com a RNC); as fichas guardam **versão + quem salvou + quando**. O banco antigo é atualizado sozinho a cada versão nova do esquema.

## 🛠️ Como foi desenvolvido

- **Estudo piloto** com uma amostra real antes de programar (Pareto, reincidência, falhas do formulário).
- Processo desenhado segundo **ISO 9001 e IATF 16949** (contenção, causa raiz, ação, eficácia).
- Cada fase em uma branch com Pull Request; decisões registradas em [`docs/decisoes`](docs/decisoes).
- Ideias de artigos acadêmicos cruzadas com o código, para as próximas fases, em [`docs/ideias`](docs/ideias).
- Desenvolvido com **Claude Code** como par de programação, com testes a cada etapa.

### 🗺️ Roteiro

- [x] **0.1** — Base: janela no padrão, banco na rede, trava de edição, backup diário
- [x] **0.2** — Registro da RNC (número automático, códigos de defeito/origem, digitalização, Lixeira)
- [x] **0.3** — Devolução ligada à RNC (conferência de peso, faturamento)
- [x] **0.4** — Ação corretiva 8D com espinha de peixe, 5 Porquês e aviso de reincidência
- [x] **0.5** — Eficácia e lições aprendidas
- [x] **0.6** — Indicadores e exportação para o Power BI
- [x] **0.7** — Interface nova em QML e uso simultâneo com aviso de conflito
- [x] **1.0.0** — Primeira versão para uso
- [ ] Glossário e ajuda integrada
- [ ] Tempo de fechamento das ações no Power BI

<details>
<summary>📜 História das fases</summary>

| Fase | O que entrou |
|---|---|
| 0.1 | Janela com menu lateral, banco SQLite na rede, trava de edição, backup diário. |
| 0.2 | Registro da RNC com número automático, códigos, cliente com sugestões, PDF anexado, prazo para avaliar, Lixeira. |
| 0.3 | Ficha da devolução (RRDM) ligada à RNC, NF/OF, pesagem com soma e aviso. |
| 0.4 | Ação corretiva 8D: várias RNCs numa ação, Ishikawa desenhado, 5 Porquês, ações com custo, sugestão por reincidência. |
| 0.5 | Lições aprendidas, nascidas da ação ou sozinhas, mostradas na RNC do mesmo defeito. |
| 0.6 | Página de Indicadores (Pareto, por mês, origem, família, cliente) e exportação CSV para o Power BI. |
| 0.7 | Interface refeita em QML (paleta índigo, degradê, cartões), `.exe` com lançador, aviso de conflito no lugar da trava. |
| 1.0.0 | Telas revisadas e fases juntadas: primeira versão para uso. |

</details>

<details>
<summary>📁 Estrutura do repositório</summary>

```
src/gestao_rnc/
├── dados/          banco, backup, repositório, exportação
├── regras/         RNC, devolução, ação 8D, lições, numeração, prazos, indicadores
├── interface/      componentes compartilhados, ícones, recursos
├── interface_qml/  interface atual: ponte Python ↔ QML e páginas
│   └── qml/        telas e componentes em Qt Quick
└── lancador.py     lançador do .exe na pasta da rede
tests/              testes automáticos
docs/decisoes/      registros de decisão (ADR)
docs/ideias/        ideias de artigos para as próximas fases
docs/telas/         imagens do README (dados fictícios)
```
</details>

## 🧠 Competências demonstradas

| Área | Competências |
|---|---|
| Qualidade | ISO 9001, IATF 16949, 8D, Ishikawa, 5 Porquês, PDCA, Pareto, lições aprendidas |
| Desenvolvimento | Python, arquitetura em camadas, QML/Qt Quick, SQLite em rede, testes automáticos |
| Dados | Indicadores, exportação para Power BI, Power Query e DAX |
| Produto | Estudo piloto, desenho de processo, interface para quem não é especialista |

---

<div align="center">

**Cada não conformidade registrada é uma chance de melhorar — desde que alguém aprenda com ela.**

</div>
