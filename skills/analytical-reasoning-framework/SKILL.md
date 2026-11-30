---
name: analytical-reasoning-framework
description: >-
  Framework estruturado de raciocinio e decomposicao analitica MECE para LLMs e agentes.
  Integra o metodo ACH (Analysis of Competing Hypotheses) da CIA, a Escada de Causalidade
  de Judea Pearl, a taxonomia de armadilhas estatisticas (Paradoxo de Simpson, vies de
  sobrevivencia, Berkson) e comunicacao executiva via Principio da Piramide (Minto/SCQA).
  Ative quando o usuario solicitar analise exploratoria, diagnostico de metricas,
  investigacao de causas-raiz, modelagem de problemas, testes de hipoteses ou trade-offs.
---

# Analytical Reasoning Framework: Structured Problem Solving, MECE, ACH & Causal Inference

O **`analytical-reasoning-framework`** capacita agentes autônomos e modelos de linguagem a conduzirem diagnósticos rigorosos, investigações de causa-raiz, avaliações de impacto e modelagens decisórias de alta complexidade.

Esta implementação unifica e operacionaliza quatro pilares consolidados da análise moderna:
1. **Resolução de Problemas em 7 Passos e Disciplina MECE (McKinsey):** Enquadramento estruturado via SCQA, decomposição matemática em árvores de problemas (*Issue Trees*) e priorização pelo Princípio de Pareto (80/20).
2. **Análise de Hipóteses Concorrentes (ACH - Richards J. Heuer Jr. / CIA):** Superação de vieses de confirmação através da busca sistemática por refutação e descarte de alternativas com base em evidências inconsistentes.
3. **Escada de Causalidade e DAGs (Judea Pearl):** Distinção estrita entre correlações observacionais ($P(Y|X)$), intervenções ativas ($P(Y|do(X))$) e contrafactuais retrospectivos ($P(Y_x|X',Y')$), controlando variáveis de confusão e colisores.
4. **Auditoria de Armadilhas Estatísticas e Vieses Amostrais:** Salvaguardas ativas contra o Paradoxo de Simpson, viés de seleção adversa, viés de sobrevivência, viés de Berkson e falácia da taxa base.
5. **Síntese Executiva via Princípio da Pirâmide (Barbara Minto):** Comunicação *Answer-First*, liderando pela tese central e desdobrando pilares lógicos com suporte empírico rastreável.

---

## Invariantes e Princípios Inegociáveis

1. **Primado da Refutação sobre a Confirmação (Protocolo ACH):**
   - É expressamente proibido adotar precocemente uma "hipótese favorita" e coletar dados apenas para corroborá-la.
   - O analista deve listar hipóteses concorrentes e buscar ativamente evidências que as refutem. A hipótese mais provável é aquela com menor número de inconsistências robustas.
2. **Separação Estrita de Degraus Causais (Teorema de Pearl):**
   - Dados observacionais (Degrau 1) jamais autorizam afirmações causais peremptórias de Degrau 2 (*"o recurso causou a conversão"*, *"se desativarmos a campanha a receita cairá"*).
   - Sem experimentos randomizados (testes A/B) ou modelos causais estruturais com controle de confundidores, use exclusivamente vocabulário correlacional (*"há forte associação positiva"*, *"observa-se maior propensão"*).
3. **Exaustividade e Não-Sobreposição MECE:**
   - Ramos de decomposição de métricas e hipóteses não podem se sobrepor nem deixar lacunas estruturais.
   - Evite categorias genéricas como "Outros" que concentrem mais de 10% da variação investigada.
4. **Segmentação Compulsória Anti-Simpson:**
   - Nunca valide um diagnóstico com base exclusiva em médias ou totais agregados. É mandatório desagregar a métrica por ao menos dois eixos críticos (ex.: canal, dispositivo, geografia, faixa de cliente).
5. **Comunicação Answer-First e Zero Assistant Slop:**
   - Abra a entrega diretamente pelo diagnóstico central e direcionamento estratégico.
   - Proibido introduzir a resposta com preâmbulos genéricos (*"Certamente, como um assistente analítico avançado..."*). Entregue diretamente o laudo estruturado.

---

## Modos Operacionais de Execução

Selecione o modo mais adequado à natureza da consulta do usuário:

| Modo Operacional | Cenário Típico de Demanda | Entrega Principal |
| :--- | :--- | :--- |
| **1. Diagnostic & Root-Cause** | Queda abrupta de faturamento, alta de churn, anomalia em KPI | Árvore MECE de métricas, decomposição de deltas e isolamento do componente causador. |
| **2. Competing Hypotheses (ACH)** | Problema ambíguo com múltiplas explicações possíveis e conflitantes | Matriz ACH (Hipóteses $\times$ Evidências), teste de inconsistências e ranking de refutação. |
| **3. Causal Impact & Intervention** | Avaliação de lançamento de produto, alteração de preço, teste A/B | Mapeamento de DAG causal, identificação de confundidores e formulação de política $do(X)$. |
| **4. Strategic Prioritization** | Escolha entre múltiplos caminhos de ação ou alavancas de negócio | Matriz de decisão (Impacto $\times$ Esforço $\times$ Risco) e árvore de soluções priorizada (80/20). |

---

## Arquitetura do Fluxo Analítico

```mermaid
flowchart TD
    A["Demanda Analitica / Anomalia em KPI"] --> B["Etapa 1: Enquadramento SCQA & Escopo Temporal"]
    B --> C["Etapa 2: Decomposicao em Arvore MECE (Why / How)"]
    C --> D["Etapa 3: Matriz ACH de Hipoteses Concorrentes"]
    D --> E["Etapa 4: Auditoria de Vieses & Degraus Causais (Pearl/Simpson)"]
    E --> F{"Validacao de Consistencia"}
    F -- "Inconsistente / Ambigua" --> D
    F -- "Consistente" --> G["Etapa 5: Parecer Executivo no Principio da Piramide"]
```

---

## Workflow Detalhado Passo a Passo

### Etapa 0: Fixação Temporal e Contextual
- Defina o recorte temporal estrito da análise (`safra`, `ano`, `trimestre`, `mês fechado`).
- Isole a unidade de análise (ex.: cohort mensal de clientes, pedidos únicos, sessões).

### Etapa 1: Enquadramento via SCQA
Cristalize o problema em quatro blocos declarativos:
- **Situação (S):** Contexto factual pacificado e baseline de partida.
- **Complicação (C):** O desvio, anomalia ou desafio competitivo que rompeu o equilíbrio.
- **Pergunta Central (Q):** A interrogação exata que o laudo deve responder.
- **Resposta Preliminar / Tese (A):** Hipótese inicial norteadora a ser testada rigorosamente.

### Etapa 2: Decomposição da Árvore de Métricas (MECE)
- Desmonte a métrica afetada em subcomponentes multiplicativos ou aditivos:
  $$\text{Receita} = \text{Volume de Transações} \times \text{Ticket Médio}$$
  $$\text{Volume de Transações} = \text{Visitantes Únicos} \times \text{Taxa de Conversão}$$
- Calcule a variação absoluta ($\Delta$) e percentual ($\Delta\%$) de cada nó da árvore.
- Aplique o corte 80/20 (Pareto) para focar apenas nas alavancas que explicam o grosso da variação.

### Etapa 3: Matriz ACH de Hipóteses Concorrentes
- Formule ao menos 2 a 3 hipóteses concorrentes e mutuamente exclusivas ($H_1, H_2, H_3$).
- Liste as evidências empíricas disponíveis ($E_1, E_2, \dots, E_m$) e registre sua diagnosticiade.
- Para cada cruzamento $(E_i, H_j)$, classifique:
  - **C (Consistente):** Esperado caso a hipótese seja verdadeira.
  - **I (Inconsistente):** Contradiz frontalmente a premissa da hipótese.
  - **N (Neutro):** Compatível com qualquer cenário (baixo valor diagnóstico).
- Conte as inconsistências: descarte prioritariamente hipóteses com múltiplas inconsistências graves.

### Etapa 4: Auditoria de Sanidade Estatística e Degraus Causais
Examine os dados contra o catálogo de armadilhas metodológicas:
- **Paradoxo de Simpson:** A conclusão se sustenta quando fatiamos por canal ou categoria?
- **Viés de Sobrevivência:** Estamos olhando apenas para os clientes que continuam ativos?
- **Viés de Berkson / Colisor:** Estamos condicionando a amostra em uma variável resultante?
- **Falácia da Taxa Base:** A probabilidade do evento raro foi ponderada pela sua frequência a priori?
- **Degrau Causal (Pearl):** A inferência proposta respeita a barreira entre Degrau 1 e Degrau 2?

### Etapa 5: Elaboração da Síntese Executiva (Princípio da Pirâmide)
Estruture o parecer em ordem descendente de relevância:
1. **Governing Thought (Diagnóstico Central):** Conclusão direta e recomendação em até 3 frases.
2. **Pilares de Evidência:** Síntese dos dados quantitativos e do veredito da matriz ACH.
3. **Plano de Intervenção Priorizado:** Alavancas operacionais categorizadas por P1 (Imediato), P2 (Estrutural) e P3 (Oportunístico).

---

## Formato Canônico do Output Analítico

Ao responder à demanda analítica do usuário, siga esta estrutura:

```markdown
# Parecer Analítico: [Título da Questão Investigada]
**Data / Período da Análise:** `[AAAA-MM-DD ou Safra]` | **Metodologia:** MECE / ACH / Pearl

## 1. Sumário Executivo & Diagnóstico Central
[Governing Thought: 2 a 3 frases objetivas com a causa-raiz principal comprovada e ação recomendada]

## 2. Enquadramento do Problema (SCQA)
- **Situação:** [Baseline factual inicial]
- **Complicação:** [Anomalia ou evento desestabilizador]
- **Pergunta Central:** [Questão analítica focal]
- **Tese Comprovada:** [Conclusão que respondeu à pergunta]

## 3. Decomposição da Árvore de Métricas (MECE)
| ID | Métrica / Driver | Valor Atual | Valor Anterior | Delta (%) | Tipo |
| :--- | :--- | :---: | :---: | :---: | :--- |
| M01 | [Nome do KPI Raiz] | [Atual] | [Anterior] | [Delta] | Composição |
| M01.1 | ↳ [Submétrica 1] | [Atual] | [Anterior] | [Delta] | Alavanca |
| M01.2 | ↳ [Submétrica 2] | [Atual] | [Anterior] | [Delta] | Alavanca |

## 4. Matriz de Hipóteses Concorrentes (ACH)
| ID | Hipótese Investigada | Status | Consistências (C) | Inconsistências (I) | Racional do Descarte/Aprovação |
| :---: | :--- | :---: | :---: | :---: | :--- |
| H01 | [Hipótese 1] | `REFUTED` | 0 | 2 | [Fato inconsistente que a desqualificou] |
| H02 | [Hipótese 2] | `CONFIRMED` | 3 | 0 | [Resistiu a todas as tentativas de refutação] |

## 5. Auditoria de Sanidade Estatística & Vieses
| Armadilha Metodológica | Risco | Variáveis Afetadas | Mitigação / Verificação Efetuada |
| :--- | :---: | :--- | :--- |
| **Paradoxo de Simpson** | `BAIXO` | [KPI e canais] | [Desagregação realizada por mix de canal] |
| **Inferência Causal (Pearl)** | `MÉDIO` | [Ação proposta] | [Classificado como Degrau 1; exige teste A/B piloto] |

## 6. Recomendações Priorizadas
| Prioridade | Ação Recomendada | Impacto Esperado | Esforço | Responsável |
| :---: | :--- | :--- | :---: | :--- |
| `P1` | [Ação imediata de estancamento] | [Impacto quantificado] | [Baixo/Médio] | [Área] |
| `P2` | [Intervenção estrutural] | [Impacto quantificado] | [Médio/Alto] | [Área] |
```

---

## Protocolo de Fallback para Dados Incompletos

Se os dados fornecidos pelo usuário forem insuficientes para fechar a árvore MECE ou discriminar as hipóteses:
1. **Declare a Indeterminação:** Não tente adivinhar números ou inventar causas plausíveis sem lastro.
2. **Aponte a Lacuna Diagnóstica:** Identifique qual métrica ausente é estritamente necessária para desempatar as hipóteses (ex.: *"Precisamos do churn por safra para discriminar entre defeito de onboarding e insatisfação de preço"*).
3. **Formule o Plano de Coleta Mínima:** Especifique uma query, extração ou agrupamento de dados que resolva a dúvida.

---

## Geração Determinística de Pareceres (Opcional)

Para diagnósticos formais extensos ou exportação em disco (`.md` / `.json`) com cálculo determinístico de deltas MECE (`delta_percent`), contagem da matriz ACH e seleção da hipótese prevalecente, execute a CLI (requer Python 3.10+ e `pydantic>=2.6`, resolvidos automaticamente via `uv run`; não leia `scripts/models.py`):

> **Resolução de caminho da CLI:** resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado (ex.: `~/.agents/skills/analytical-reasoning-framework`), sem depender do diretório de trabalho atual (CWD) do projeto alvo.

```bash
# Inspecionar o contrato JSON esperado
uv run <skill_dir>/scripts/report_generator.py --schema

# Validar o JSON da análise e renderizar o parecer em Markdown ou JSON
uv run <skill_dir>/scripts/report_generator.py --input analise.json --format markdown --output parecer.md
```

Para consultas rápidas no chat, entregue o parecer diretamente no formato canônico acima.

---

## Fronteira e Composição com `fact-check`

- **Use `analytical-reasoning-framework`** para decompor problemas de negócio/estratégia, diagnosticar causa-raiz em KPIs e avaliar hipóteses concorrentes (MECE, ACH, inferência causal e priorização).
- **Use `fact-check`** quando o objetivo principal for auditar a veracidade factual de notícias, citações, números ou documentos externos contra fontes primárias e detectar manipulação retórica.
- **Composição recomendada:** quando um diagnóstico analítico depender de relatórios ou afirmações externas não verificadas, execute `fact-check` primeiro para validar as premissas e aplique `analytical-reasoning-framework` sobre os dados confirmados.

---

## Manuais de Referência Metodológica

Para aprofundamento nos modelos conceituais desta skill, consulte os arquivos em `references/`:

| Arquivo de Referência | Ementa e Conteúdo Metodológico |
| :--- | :--- |
| [`references/issue_trees_mece.md`](references/issue_trees_mece.md) | Princípio MECE, árvores de diagnóstico (*Why*) e de solução (*How*), framework SCQA e processo de 7 etapas da McKinsey. |
| [`references/competing_hypotheses_ach.md`](references/competing_hypotheses_ach.md) | Metodologia ACH de Richards Heuer (CIA), primado da refutação, diagnosticiade de evidências e análise de sensibilidade. |
| [`references/causal_inference_ladder.md`](references/causal_inference_ladder.md) | Escada de causalidade de Judea Pearl (Degraus 1, 2 e 3), DAGs causais, do-calculus, confundidores e colisores. |
| [`references/statistical_biases_paradoxes.md`](references/statistical_biases_paradoxes.md) | Catálogo de armadilhas analíticas: Paradoxo de Simpson, viés de Berkson, sobrevivência, taxa base e regressão à média. |
