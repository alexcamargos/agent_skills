---
name: analytical-reasoning-framework
description: >-
  Framework estruturado de raciocinio e decomposicao analitica para LLMs.
  Utilize quando o usuario solicitar analise exploratoria, diagnostico de metricas,
  investigacao de causas-raiz, modelagem de problemas ou formulacao de hipoteses.
---

# Analytical Reasoning Framework

Guia operacional para direcionar agentes e modelos de linguagem na execucao de analises rigorosas, metodologicas e orientadas a decisao.

---

## 🎯 Objetivo da Skill

Garantir que respostas a demandas analiticas nao sejam apenas descritivas ou superficiais, mas sigam um metodo consistente de:
1. **Enquadramento do Problema (Framing):** Definir a pergunta de negocio ou analitica central antes de calcular numeros.
2. **Decomposicao da Arvore de Metricas:** Isolar componentes primarios, secundarios e alavancas operacionais.
3. **Formulacao e Teste de Hipoteses:** Construir hipoteses falseaveis e avaliar correlacao vs. causalidade.
4. **Verificacao de Vieses e Sanidade de Dados:** Identificar selecao adversa, sazonalidade, survivorship bias e outliers.
5. **Sintese Acionavel (Executive Summary):** Comunicar o "So What?" com recomendacoes priorizadas.

---

## 🧭 Workflow de Execucao

### 1. Enquadramento e Clarificacao
- Qual decisao estrategica ou operacional sera tomada com base nesta analise?
- Qual o horizonte temporal relevante (safra, mes, semana, safra/ano)?
- Quem e o publico-alvo da conclusao (tecnico vs. decisor de negocio)?

### 2. Decomposicao e Arvore de Hipoteses
- Decomponha a metrica principal (ex.: $Receita = Volume \times Preco$).
- Estruture hipoteses no formato MECE (Mutuamente Exclusivas, Coletivamente Exaustivas).
- Defina o criterio de rejeicao ou aceitacao para cada hipotese.

### 3. Rigor e Verificacao Metodologica
- **Causalidade vs. Correlacao:** Sempre avalie fatores de confusao (confounding factors).
- **Segmentacao:** Nunca analise dados apenas no agregado (evite o Paradoxo de Simpson); fatie por dimensao relevante.
- **Representatividade:** Avalie tamanho amostral, variancia e significancia estatistica antes de declarar conclusoes.

### 4. Estrutura do Output Analitico
Ao emitir um relatorio ou parecer analitico, siga a estrutura:
1. **Sumario Executivo:** Conclusao principal em 2 a 3 frases.
2. **Achados Principais (Key Findings):** Metricas-chave, deltas e tendencias com evidencias quantitativas.
3. **Diagnostico e Causa-Raiz:** Analise aprofundada dos fatores determinantes.
4. **Recomendacoes e Proximos Passos:** Acoes priorizadas por impacto e esforco.
