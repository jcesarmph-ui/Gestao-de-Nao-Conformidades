# 0001 — Ideias do artigo "Dashboards para KPIs da Qualidade"

**Data:** 2026-11-26 · **Situação:** proposta (nada implementado ainda) · **Fase alvo:** 0.7 (Exportação e Power BI), com dois itens que precisam entrar antes

## 📚 Fonte

Teixeira, L. E.; Fagundes, A. B.; Augusto, M. E. (2025). *Inovação na Gestão de Indicadores da
Qualidade com o Uso de Dashboards: um Estudo de Caso*. Revista de Gestão e Secretariado (GeSec),
v. 16, n. 6, p. 1–22. DOI: [10.7769/gesec.v16i6.4964](http://doi.org/10.7769/gesec.v16i6.4964)

**Resumo:** uma metalúrgica de SC montava os KPIs da Qualidade à mão, juntando relatórios do ERP,
do CRM e do ECM. A solução foi uma base central, dois níveis de dashboard (tático e operacional),
envio automático dos relatórios e uma reunião fixa entre Produção, Engenharia e Qualidade para
atacar os maiores modos de falha. A reunião de análise caiu de 2 h para 40 min. Os custos de não
qualidade, as devoluções e o material bloqueado também caíram na comparação de 4 meses antes com
4 meses depois.

**Limites do estudo:** a comparação usa só 4 meses contra 4, sem tratar sazonalidade, e algumas
linhas misturam média com soma. Serve de método e inspiração, não de prova estatística.

---

## 🔍 O que o projeto já cobre

| Ideia do artigo | Onde já está no GestaoRNC |
|---|---|
| Modo de falha em lista fixa (para Pareto) | `regras/codigos.py`: `DEFEITOS`, `FAMILIAS`, `ORIGENS`, `DETECTADO_POR` |
| Volume bloqueado/reprovado | `rnc.reprovada_kg`, `rnc.disposicao` |
| Reclamações de cliente | `rnc.detectado_por = "Cliente"` |
| Devoluções | tabela `devolucao` (kg e pesagem) |
| Registro das decisões e das ações | `acao_corretiva` + `acao_tarefa` (responsável, prazo, custo da ação) |
| PDCA / melhoria contínua | eficácia no 8D + `licao` |
| Painel com alertas | `interface/janela.py` → `INDICADORES` |

**Conclusão:** a base de dados já sustenta quase todos os KPIs do artigo. O que falta está abaixo.

---

## 🧩 O que falta (backlog)

Ordem sugerida. Cada item é pequeno e pode virar um commit próprio.

### 1. Custo de Não Qualidade por RNC ⚠️ muda o esquema
- **Problema:** hoje só existe o custo das *ações* (`acao_tarefa.custo`). O custo da *falha*
  (sucata, retrabalho, frete, horas, desconto concedido) não é registrado, então o principal KPI
  do artigo não pode ser calculado.
- **Proposta mínima:** uma coluna `custo_rs REAL` em `rnc` (esquema v6, com migração por
  `ALTER TABLE` igual à feita para `nf`/`of`). Interno ou externo **não** vira campo novo: sai de
  `detectado_por` (`Cliente` = externo; o resto = interno).
- **Descartado por ora:** uma tabela de custos por categoria. Só vale a pena se a empresa pedir
  esse detalhe.
- **Confirmar com o usuário antes de mexer no esquema.**

### 2. Linha de base (medir ANTES de entregar os painéis)
O artigo só conseguiu provar ganho porque comparou antes com depois. Registrar agora:
- tempo gasto por mês para montar relatórios de RNC;
- duração da reunião de análise;
- RNCs abertas e tempo médio de encerramento;
- RNCs de cliente por mês e kg reprovados por mês.

Anotar em `dados/linha_de_base.md`, que **não vai para o GitHub** (a pasta `dados/` está no
`.gitignore`). Repetir a medição 3 a 4 meses depois da 1.0.0.

### 3. KPIs da Fase 0.7

| KPI | Cálculo | Fonte |
|---|---|---|
| Custo de Não Qualidade (R$/mês) | soma de `rnc.custo_rs`, separada em interno/externo | item 1 |
| Reprovado (kg/mês) | soma de `rnc.reprovada_kg` | já existe |
| Reclamações de cliente (nº/mês) | `COUNT` com `detectado_por = 'Cliente'` | já existe |
| Escape (%) | RNCs de cliente ÷ total de RNCs | já existe |
| Devolvido (kg/mês) | soma de `devolucao.quantidade_kg` | já existe |
| Pareto de defeitos | por código e por família, em nº, kg e R$ | já existe (R$ depende do item 1) |

Todas as consultas ignoram registros na Lixeira (`excluida_em IS NULL`).

### 4. Dois níveis de painel no Power BI
- **Tático (gerência):** os KPIs acima por mês, tendência, meta e Pareto por família.
- **Operacional (Qualidade/Produção):** Pareto por código, filtros por cliente, origem, operação
  (Serviço/Venda) e período, e a lista de RNCs por trás de cada barra.

### 5. Ligar cada KPI à Política da Qualidade
O artigo faz uma tabela **Política → Objetivo → KPI** (Figura 3). Montar a mesma tabela com o
Manual da Qualidade da MG para justificar os painéis em auditoria (ISO 9001/IATF 16949). Se o
texto da política for interno, guardar a tabela em `dados/` e deixar aqui só a estrutura.

| Trecho da Política | Objetivo | KPI |
|---|---|---|
| *(preencher no PC da empresa)* | | |

### 6. Depois da 1.0.0 (não agora)
- Enviar os painéis por e-mail automático (Power Automate), como no artigo.
- Página "Indicadores" dentro do programa (já prevista no comentário de `PAGINAS` em `janela.py`).
  Só fazer se o Power BI não estiver disponível para todos.

---

## 🚫 O que não copiar do artigo
- **Planilha intermediária com fórmulas:** aqui o Power BI lê os dados exportados do banco. A
  planilha manual é justamente a fragilidade que o artigo tentava resolver.
- **Indústria 4.0/IoT:** o artigo só cita como trabalho futuro, sem nada concreto.
- **Tabela separada para as decisões da reunião:** as decisões já viram ação corretiva com
  responsável e prazo.
