# Análise de Hipóteses Concorrentes (ACH - Richards J. Heuer Jr.)

A metodologia **Analysis of Competing Hypotheses (ACH)** foi desenvolvida por Richards J. Heuer Jr. durante sua carreira como metodologista na Central Intelligence Agency (CIA) e sintetizada na obra clássica *The Psychology of Intelligence Analysis* (1999). 

O método foi projetado para mitigar vícios cognitivos severos — sobretudo o **viés de confirmação**, a **ancoragem** e a **racionalização retrospectiva** — em investigações complexas caracterizadas por dados incompletos, ambíguos ou potencialmente enganosos.

---

## 🧠 Filosofia Central: O Primado da Refutação

O cérebro humano intuitivo (Pensamento Rápido / Sistema 1) tende a formular precocemente uma hipótese favorita e subsequentemente procurar e valorizar apenas evidências que confirmem essa teoria inicial, descartando sinais contrários.

A ACH inverte radicalmente essa postura:
> **Em vez de buscar provar uma hipótese favorita, o analista deve ativamente tentar REFUTAR todas as hipóteses concorrentes.**

Do ponto de vista lógico e probabilístico:
- Uma evidência que é compatível com múltiplas hipóteses não possui poder diagnóstico.
- Uma evidência que é frontalmente inconsistente com uma hipótese pode eliminá-la de imediato ou reduzir drasticamente sua plausibilidade relativa.
- **A hipótese mais provável geralmente é aquela com o MENOR número de inconsistências robustas**, e não aquela com o maior acúmulo de fatos congruentes.

---

## 🧭 O Protocolo ACH em 8 Etapas

```mermaid
flowchart TD
    E1["1. Identificar Hipoteses Concorrentes"] --> E2["2. Mapear Fatos, Evidencias & Premissas"]
    E2 --> E3["3. Construir Matriz Hipotese x Evidencia"]
    E3 --> E4["4. Avaliar Diagnosticiade e Consistencia"]
    E4 --> E5["5. Refinar Matriz e Eliminar Nao-Diagnosticos"]
    E5 --> E6["6. Ponderar Inconsistencias e Classificar"]
    E6 --> E7["7. Analise de Sensibilidade de Premissas"]
    E7 --> E8["8. Sintese, Veredito e Gatilhos de Monitoramento"]
```

### Etapa 1: Formular Hipóteses Concorrentes ($H_1, H_2, \dots, H_n$)
- Construir uma lista de hipóteses plausíveis que sejam mutuamente exclusivas.
- Incluir hipóteses contraintuitivas ou improváveis para evitar pontos cegos cognitivos.
- Evitar hipóteses vagas ou que não possam ser falseadas por dados observáveis.

### Etapa 2: Mapear Evidências e Argumentos ($E_1, E_2, \dots, E_m$)
- Listar todas as evidências objetivas, ausências de dados relevantes, métricas históricas e premissas operacionais que influenciam o problema.

### Etapa 3: Montar a Matriz Hipótese $\times$ Evidência
- Dispor as hipóteses nas colunas e as evidências nas linhas.
- Cruzar sistematicamente cada célula $(E_i, H_j)$.

### Etapa 4: Avaliação de Consistência e Diagnosticiade
Para cada célula, determinar a relação entre a evidência e a hipótese:
- **C (Consistente):** Se a hipótese $H_j$ for verdadeira, a evidência $E_i$ é esperada.
- **I (Inconsistente):** Se a hipótese $H_j$ for verdadeira, a evidência $E_i$ contraria frontalmente a premissa.
- **N (Neutro / Não-Diagnóstico):** A evidência $E_i$ é plausível em praticamente todas as hipóteses, não servindo para discriminá-las.

### Etapa 5: Refinamento e Descarte de Ruído
- Eliminar evidências com diagnosticiade nula (que sejam neutras para todos os cenários).
- Reavaliar se novas hipóteses emergiram durante a análise dos dados.

### Etapa 6: Avaliação das Inconsistências
- Somar as inconsistências ponderadas por coluna.
- A hipótese mais resiliente aos dados empíricos é aquela que sobreviveu às tentativas de descarte com a menor quantidade de inconsistências críticas.

### Etapa 7: Análise de Sensibilidade (*Sensitivity Analysis*)
- Testar a fragilidade do resultado:
  - *Se a evidência-chave $E_k$ estiver corrompida, desatualizada ou incorreta, o ranking de hipóteses se inverte?*
  - Identificar premissas estruturantes (*load-bearing assumptions*) que exigem validação empírica prioritária.

### Etapa 8: Comunicação de Conclusões e Indicadores de Alerta
- Reportar as probabilidades relativas de cada hipótese.
- Destacar os fatores que desqualificaram as alternativas concorrentes.
- Definir **indicadores de monitoramento (*milestones / tripwires*)**: eventos futuros que, se observados, confirmam ou invalidam as conclusões provisórias.

---

## 📊 Exemplo Prático de Matriz ACH

Cenário: Queda abrupta de conversão de novos usuários em uma plataforma SaaS no início do trimestre.

| Evidência / Métrica Observada | $H_1$: Problema Técnico de Checkout | $H_2$: Reajuste de Preço de Planos | $H_3$: Mudança no Mix de Mídia (Tráfego de Baixa Qualidade) | Diagnosticiade da Evidência |
| :--- | :---: | :---: | :---: | :---: |
| **$E_1$:** Taxa de erro 500 no gateway permaneceu em 0.01% estável. | **I** *(Refuta)* | **C** | **C** | **Alta** (elimina $H_1$) |
| **$E_2$:** O tráfego orgânico manteve taxa de conversão histórica de 3.2%. | **I** | **I** *(Deveria cair também)* | **C** | **Alta** (discrimina $H_2$ vs $H_3$) |
| **$E_3$:** A conversão em campanhas pagas no canal TikTok despencou 60%. | **C** | **C** | **C** *(Esperado)* | **Baixa** (congruente com todas) |
| **$E_4$:** CPC médio em mídia caiu 40% acompanhado de salto de 90% em cliques. | **N** | **N** | **C** *(Sinal de tráfego desqualificado)* | **Alta** |
| **Total de Inconsistências (I)** | **2** | **1** | **0** | **Vencedora: $H_3$** |

---

## 🛡️ Benefícios para Agentes Autônomos de IA

1. **Rastreabilidade e Auditabilidade Total:** O processo decisório do agente fica explícito em uma tabela auditável, eliminando caixas-pretas de raciocínio.
2. **Blindagem contra Respostas Precipitadas:** Impede que o modelo selecione a resposta mais frequente em seu pré-treinamento e rationalize argumentos fictícios em torno dela.
3. **Identificação Transparente de Incerteza:** Permite ao agente declarar com precisão quando os dados disponíveis são insuficientes para discriminar entre duas hipóteses concorrentes.
