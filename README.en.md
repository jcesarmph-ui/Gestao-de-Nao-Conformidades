<p align="center">
  <b>🌐 Choose your language · Escolha o idioma</b><br/><br/>
  <img src="https://img.shields.io/badge/✓_English-current-1F6FEB?style=for-the-badge" alt="English (current)"/>
  <a href="README.md"><img src="https://img.shields.io/badge/Português-clique_para_ler_→-2EA043?style=for-the-badge" alt="Ler em português"/></a>
</p>

# 📋 Non-Conformance Management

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
  <img src="https://img.shields.io/badge/area-quality_management-blue?style=flat-square" alt="Area"/>
  <img src="https://img.shields.io/badge/standards-ISO_9001_|_IATF_16949-6f42c1?style=flat-square" alt="Standards"/>
  <img src="https://img.shields.io/badge/type-desktop_application-orange?style=flat-square" alt="Type"/>
  <img src="https://img.shields.io/badge/tests-pytest_(99)-brightgreen?style=flat-square" alt="Tests"/>
  <img src="https://img.shields.io/badge/language-pt--BR-green?style=flat-square" alt="Language"/>
  <img src="https://img.shields.io/badge/version-1.0.0-success?style=flat-square" alt="Version"/>
</p>

<p align="center">
  <b>A platform that brings together the recording, analysis and learning of product non-conformances
  at a steel service center — from paper to Power BI, with end-to-end traceability.</b><br/>
  Non-Conformance Report (RNC) recording with automatic numbering and scanned paper form, linked return,
  8D corrective action with a drawn fishbone diagram and 5 Whys, lessons learned, indicators with Pareto and
  export to Power BI, light and dark mode, and simultaneous use on a network folder.
</p>

<p align="center">
  <a href="#-overview">Overview</a> •
  <a href="#-in-numbers">In numbers</a> •
  <a href="#-screens">Screens</a> •
  <a href="#-features">Features</a> •
  <a href="#-power-bi-integration">Power BI</a> •
  <a href="#-how-the-process-works">How it works</a> •
  <a href="#-architecture">Architecture</a> •
  <a href="#-data-model">Data</a> •
  <a href="#-how-it-was-developed">Development</a>
</p>

---

## 🎯 Overview

The program replaces paper-based control of non-conformances (RNC) with a single system: each
product problem is recorded, linked to the customer return, investigated down to the root cause and
turned into a lesson learned — and the numbers build themselves as records accumulate.

| ❌ Problem | 💡 Solution | ✅ Result |
|---|---|---|
| Records exist only on paper, filed in a folder. | Recording in the program with an **automatic number** (NNN/YY) and the scanned paper form attached. | Everything is traceable and searchable. |
| Nobody knows what is open or for how long. | **Status of each RNC** (complete / missing information), a dashboard with what is open and a **deadline to evaluate** the material (business hours). | Nothing gets forgotten. |
| Root cause is almost never investigated. | **8D** analysis with a drawn fishbone (**Ishikawa 6M**) diagram and **5 Whys** for occurrence and for detection. | Actions on the cause, not just on the material. |
| The same defect comes back and nobody notices. | **Automatic recurrence warning**: same defect 3× at the same customer within 90 days, or detected by the customer. | Corrective action opened at the right time. |
| Nothing is learned from what already happened. | **Effectiveness check** + a **lessons learned** base, shown in the RNC of the same defect. | Continuous improvement (PDCA). |
| No numbers to decide with. | **Indicators** page and **Power BI integration** (one-click export and a ready-made dashboard). | Pareto, escape, origin, customers and closing time. |
| Free text is impossible to add up. | Separate **codes** for defect (what) and origin (why). | A reliable Pareto, with no "Other" hiding the problem. |

```mermaid
mindmap
  root((RNC Management))
    Recording
      Automatic number
      Scanned paper form
      Linked return
      Defect and origin codes
    Deadlines
      Material evaluation
      24 h containment
      90-day effectiveness
    8D analysis
      Fishbone
      5 Whys
      Lessons learned
    Indicators
      Pareto
      Escape
      Power BI
    Network use
      Several users at once
      Conflict warning
      Daily backup
```

### 🎯 Goals

| | Goal |
|---|---|
| 📝 | Integrate the non-conformance records that today exist only on paper. |
| 🔎 | Show the biggest problems and causes (Pareto) to tackle what weighs the most. |
| 🔁 | Drive the **PDCA** cycle: containment, root cause, action, effectiveness and standardization. |
| 📉 | Reduce RNCs and returns and track the decline in the indicators. |
| 🔗 | Link RNC, return, corrective action and lesson learned (IATF traceability). |
| 🧭 | Help non-specialists: explanatory texts throughout the program. |

---

## ⏱️ Impact: Before × After

| Task | ⏳ Before | ⚡ After | 📉 Gain |
|---|---|---|---|
| Non-conformance management | Not done in a structured way: archived paper, no overall view | A single traceable, searchable record, linked to the return, root cause and lesson learned | 🆕 Now recorded, in a much better way |
| Indicator visualisation | None: free text that could not be summed | Pareto, escape, origin, customers and closing time, with a **Power BI** dashboard | 📊 Figures that build themselves |
| Improvement proposals | No data to support the decision | **8D** analysis, recurrence alerts, effectiveness checks and **PDCA** backed by the indicators | 🔁 Better chance of continuous improvement |

> No measured time: the gain here is in **quality, visibility and integration**.

---

## 📊 In numbers

| | Number | What it means |
|---|---|---|
| 🧪 | **99 automated tests** | Rules, database and screens tested with fictitious data (pytest; screens in *offscreen* mode). |
| 🐍 | **~11,300 lines** of code + **~1,600** of tests | Python and QML, in independent layers. |
| 🖼️ | **22 QML screens and components** | Interface rebuilt in Qt Quick on top of the same rules. |
| 🔀 | **9 pull requests** in **7 phases** | Each phase in its own branch, reviewed before merging. |
| 🏷️ | **Version `v1.0.0`** | Semantic versioning, version visible on screen. |
| 📝 | **3 architecture decisions** (ADRs) | Program foundation, QML interface, conflict warning instead of the lock. |
| 🗄️ | **10 tables** in the database | RNC, return, weighing, corrective action and its tasks, lessons and control. |
| 🔢 | **23 defect codes** in 7 families | Surface, dimensional, shape, mechanical, identification, logistics and commercial. |

## 📸 Screens

> All images use a **100% fictitious** database (invented customers, products, lots and people).

<p align="center">
  <img src="docs/telas/01_painel_claro.png" alt="Dashboard" width="100%"/><br/>
  <i>Dashboard: RNCs of the year, returns of the month, open actions, effectiveness to verify, recurrence without action, latest RNCs and Pareto.</i>
</p>

| | |
|---|---|
| <img src="docs/telas/03_ficha_rnc.png" alt="RNC form"/><br/><i>RNC form in the order of the paper sheet, with deadline to evaluate, return, action and lessons for the defect.</i> | <img src="docs/telas/05_ishikawa.png" alt="Ishikawa"/><br/><i>8D corrective action: fishbone diagram drawn by the program and 5 Whys.</i> |
| <img src="docs/telas/07_indicadores.png" alt="Indicators"/><br/><i>Indicators: Pareto with cumulative %, RNCs per month, origin, family and customer.</i> | <img src="docs/telas/01_painel_escuro.png" alt="Dark mode"/><br/><i>Dark mode, chosen by each person with the sun/moon button.</i> |

<details>
<summary>🖼️ More screens</summary>

| | |
|---|---|
| <img src="docs/telas/02_rncs.png" alt="RNC list"/><br/><i>RNC list with search and status.</i> | <img src="docs/telas/04_devolucao.png" alt="Return"/><br/><i>Return form linked to the RNC, with weighing and invoicing.</i> |
| <img src="docs/telas/06_acoes_8d.png" alt="8D actions"/><br/><i>D6: actions with type, owner, deadline and cost.</i> | <img src="docs/telas/08_licoes.png" alt="Lessons learned"/><br/><i>Lessons learned base with search.</i> |

</details>

## ✨ Features

| Page | Capabilities |
|---|---|
| 🏠 **Dashboard** | Cards with RNCs of the year, returns of the month, open actions, effectiveness to verify and recurrence without action; latest RNCs and Pareto of the year. |
| 📝 **RNCs** | List with search; form with automatic number, customer/supplier with suggestions, defect and origin codes, detected by, disposition, quantities, invoice/work order, attached paper-form PDF and deadline to evaluate. |
| 📦 **Return** | Dedicated form (RRDM numbering NNN/YY), one per RNC: invoice / package / gross / tare / net table with total and a warning if it does not match the quantity, analysis, management disposition, invoicing and finance comments. |
| 🛠️ **Corrective actions** | Full 8D (D1 to D8), one action linking several RNCs, drawn Ishikawa, 5 Whys for occurrence and detection, actions with cost in R$, standardization and effectiveness. |
| 📘 **Lessons learned** | Born from the action (already filled in) or standalone; shown in the RNC of the same defect ("1 lesson learned about this defect — see"). |
| 📊 **Indicators** | Period (30 days, 90 days, 12 months, all), cards, Pareto, RNCs per month, rankings and **Export to Power BI**. |
| 🧺 **Recycle bin** | Nothing is deleted by accident: restore or delete permanently, seeing who deleted and when. |

<details>
<summary>🔢 Defect codes</summary>

| Family | Codes |
|---|---|
| Surface | SUP-01 Oxidation · SUP-02 Scratch · SUP-03 Stain · SUP-04 Dent/mark · SUP-05 Flaking |
| Dimensional | DIM-01 Thickness · DIM-02 Width · DIM-03 Length · DIM-04 Squareness |
| Shape | FOR-01 Warping · FOR-02 Crown · FOR-03 Camber · FOR-04 Waviness |
| Mechanical | MEC-01 Hardness |
| Identification | IDE-01 Wrong label · IDE-02 No identification · IDE-03 Mixed |
| Logistics | LOG-01 Packaging · LOG-02 Wet · LOG-03 Quantity |
| Commercial | COM-01 Does not meet the order · COM-02 No schedule |
| Other | OUT-99 (repeated 3× becomes a new code) |

</details>

## 📈 Power BI Integration

The program exports the data to **Power BI** with one click (Indicators page → **Export to
Power BI**). The dashboard reads the exported files and, with **Refresh**, builds itself from
the new records — with nothing typed twice.

<p align="center">
  <img src="docs/telas/09_powerbi.png" alt="Power BI dashboard" width="100%"/><br/>
  <i>Power BI dashboard (fictitious data): total RNCs, escape, kg involved, Pareto with cumulative %, RNCs per month, by origin and by customer/supplier, with month filter.</i>
</p>

```mermaid
flowchart LR
    A[🗄️ Program database] -->|Export to Power BI| B[📄 rncs.csv<br/>acoes_corretivas.csv<br/>acao_rnc.csv]
    B -->|Power Query| C[📊 Model + DAX<br/>Cumulative %, Escape %]
    C -->|Refresh| D[📈 Dashboard]
```

| Exported file | Content |
|---|---|
| `rncs.csv` | One row per RNC: date, month, customer, defect, family, origin, escape, disposition, kg, return and linked action. |
| `acoes_corretivas.csv` | One row per action: opening, status, closing and **days to close**. |
| `acao_rnc.csv` | Link between actions and RNCs (one action can address several RNCs). |

## 🔁 How the Process Works

```mermaid
flowchart LR
    A[📄 RNC sheet<br/>filled in on the spot] --> B[📝 Entered in the program<br/>number NNN/YY + PDF]
    B --> C{Was there a return?}
    C -- yes --> D[📦 RRDM form<br/>weighing and invoicing]
    C -- no --> E
    D --> E{Recurrence or<br/>found by the customer?}
    E -- yes --> F[🛠️ 8D corrective action<br/>Ishikawa + 5 Whys]
    E -- no --> H
    F --> G[📘 Lesson learned]
    G --> H[📊 Indicators<br/>and Power BI]
```

| Step | Rule |
|---|---|
| **Number** | Sequential per year (NNN/YY), restarting at 001 in the new year; whoever enters it writes the number on the sheet before scanning. |
| **Deadline to evaluate** | 4 business hours from arrival (2 h if the customer's line is stopped); business hours Monday to Friday. Informational only. |
| **Corrective action suggestion** | Same defect 3× at the same customer within 90 days, or defect found by the customer — yellow warning. |
| **Action deadlines** | Containment within 24 h; effectiveness verified 90 days after the last completed action. |
| **Few locks** | Only the minimum is mandatory (date and customer/supplier); what is missing appears in **yellow**, without preventing saving or closing. |
| **Escape** | % of RNCs found by the customer — measures whether the defect is leaving the company. |

| Color | Meaning |
|---|---|
| 🟢 Green | Complete / correct |
| 🟡 Yellow | Missing information / warning |
| 🔴 Red | Main button and errors |
| 🟣 Indigo | Highlights, linked corrective action |

## 🏗️ Architecture

```mermaid
flowchart LR
    I[Interface<br/>QML / Qt Quick] --> P[Bridge<br/>Python ↔ QML]
    P --> R[Rules<br/>numbering, deadlines, 8D, indicators]
    R --> D[Data<br/>Repository]
    D --> B[(SQLite<br/>network folder)]
    B --> K[Daily backup]
    B --> X[CSV export<br/>Power BI]
```

- **Independent layers**: the business rules do not know the screen; the interface was swapped
  from PySide6 Widgets to QML without rewriting rules or database.
- **Network use without a server**: `.exe` in a shared folder, SQLite database beside it (traditional
  journal, automatic wait, short transactions, daily backup).
- **Several users at once**: each form stores version, who saved and when; if two people
  edit the same form, the program asks *See what was saved / Save mine over it / Go back*.
  Lists refresh on their own every 30 s.

| Technology | Application in the project |
|---|---|
| Python | Business rules, database, bridge to the interface and tests |
| PySide6 / Qt Quick (QML) | Modern interface with side menu, cards, gradient, light and dark mode |
| QML Shapes | Pareto charts and fishbone diagram drawn by the program itself |
| SQLite | Database in the network folder, with per-form version and daily backup |
| Power BI | Dashboard with Pareto, escape and rankings from the exported CSVs |
| PyInstaller | `.exe` with launcher, distributed in a network folder |
| pytest | Automated tests, including the screens (offscreen mode) |
| ruff | Automatic code review |
| Material Symbols | Icons (Apache 2.0 license) |

## 🗄️ Data Model

```mermaid
erDiagram
    RNC ||--o| DEVOLUCAO : "has"
    DEVOLUCAO ||--o{ DEVOLUCAO_PESAGEM : "weighs"
    ACAO_CORRETIVA ||--o{ ACAO_RNC : "addresses"
    RNC ||--o{ ACAO_RNC : "is part of"
    ACAO_CORRETIVA ||--o{ ACAO_TAREFA : "D6 actions"
    ACAO_CORRETIVA ||--o{ ACAO_ITEM : "Ishikawa, whys, team"
    ACAO_CORRETIVA ||--o{ LICAO : "generates"
    RNC {
        text numero "NNN/YY"
        datetime chegada
        text cliente
        text defeito "code"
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

RNCs, actions and lessons have **logical deletion** (they go to the Recycle bin; the return goes along with the RNC); forms store **version + who saved + when**. The old database is upgraded automatically with each new schema version.

## 🛠️ How It Was Developed

- **Pilot study** with a real sample before programming (Pareto, recurrence, form shortcomings).
- Process designed according to **ISO 9001 and IATF 16949** (containment, root cause, action, effectiveness).
- Each phase in a branch with a Pull Request; decisions recorded in [`docs/decisoes`](docs/decisoes).
- Ideas from academic papers cross-checked against the code, for the next phases, in [`docs/ideias`](docs/ideias).
- Developed with **Claude Code** as a pair-programming partner, with tests at every step.

### 🗺️ Roadmap

- [x] **0.1** — Foundation: window in the standard layout, network database, edit lock, daily backup
- [x] **0.2** — RNC recording (automatic number, defect/origin codes, scanning, Recycle bin)
- [x] **0.3** — Return linked to the RNC (weight check, invoicing)
- [x] **0.4** — 8D corrective action with fishbone, 5 Whys and recurrence warning
- [x] **0.5** — Effectiveness and lessons learned
- [x] **0.6** — Indicators and export to Power BI
- [x] **0.7** — New QML interface and simultaneous use with conflict warning
- [x] **1.0.0** — First version for use
- [ ] Glossary and built-in help
- [ ] Action closing time in Power BI

<details>
<summary>📜 History of the phases</summary>

| Phase | What was added |
|---|---|
| 0.1 | Window with side menu, SQLite database on the network, edit lock, daily backup. |
| 0.2 | RNC recording with automatic number, codes, customer with suggestions, attached PDF, deadline to evaluate, Recycle bin. |
| 0.3 | Return form (RRDM) linked to the RNC, invoice/work order, weighing with total and warning. |
| 0.4 | 8D corrective action: several RNCs in one action, drawn Ishikawa, 5 Whys, actions with cost, recurrence suggestion. |
| 0.5 | Lessons learned, born from the action or standalone, shown in the RNC of the same defect. |
| 0.6 | Indicators page (Pareto, by month, origin, family, customer) and CSV export to Power BI. |
| 0.7 | Interface rebuilt in QML (indigo palette, gradient, cards), `.exe` with launcher, conflict warning instead of the lock. |
| 1.0.0 | Screens reviewed and phases merged: first version for use. |

</details>

<details>
<summary>📁 Repository structure</summary>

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

## 🧠 Demonstrated Skills

| Area | Skills |
|---|---|
| Quality | ISO 9001, IATF 16949, 8D, Ishikawa, 5 Whys, PDCA, Pareto, lessons learned |
| Development | Python, layered architecture, QML/Qt Quick, SQLite on a network, automated tests |
| Data | Indicators, Power BI export, Power Query and DAX |
| Product | Pilot study, process design, interface for non-specialists |

---

<div align="center">

**Every recorded non-conformance is a chance to improve — as long as someone learns from it.**

</div>
