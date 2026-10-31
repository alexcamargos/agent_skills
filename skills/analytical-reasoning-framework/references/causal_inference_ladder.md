# A Escada de Causalidade de Judea Pearl e Inferência Causal

Na obra *The Book of Why* (2018), o cientista da computação e laureado com o Prêmio Turing **Judea Pearl** formalizou a **Escada de Causalidade** (*Ladder of Causation*). O modelo estabelece uma hierarquia epistemológica estrita de três degraus sobre quais tipos de perguntas analíticas podem ser respondidas a partir de diferentes classes de dados e premissas.

---

## 🪜 A Hierarquia dos Três Degraus Causais

```mermaid
flowchart BT
    D1["Degrau 1: Associacao (Ver / Observar)
    P(Y | X) - Correlacao e Padroes"]
    D2["Degrau 2: Intervencao (Fazer / Agir)
    P(Y | do(X)) - Experimentos e A/B Tests"]
    D3["Degrau 3: Contrafactuais (Imaginar / Retrospeccao)
    P(Y_x | X', Y') - 'E se tivessemos agido diferente?'"]
    
    D1 --> D2
    D2 --> D3
```

| Degrau | Atividade Cognitiva | Pergunta Típica | Notação Matemática | Exemplo em Negócios |
| :---: | :--- | :--- | :---: | :--- |
| **Degrau 1: Associação** (*Seeing*) | Observar, detectar correlações e padrões em dados passivos. | *"O que observar o evento $X$ me diz sobre o evento $Y$?"* | $P(y \mid x)$ | Usuários que usam o Modo Escuro gastam 15% mais tempo no app do que usuários comuns. |
| **Degrau 2: Intervenção** (*Doing*) | Agir, alterar variáveis ativamente e medir o impacto direto. | *"O que acontecerá com $Y$ se nós fizermos $X$?"* | $P(y \mid do(x))$ | Se forçarmos o Modo Escuro como padrão para todos os novos usuários, o tempo de uso subirá 15%? |
| **Degrau 3: Contrafactuais** (*Imagining*) | Retrospecção, imaginar cenários alternativos hipotéticos no passado. | *"Foi a ação $X$ que causou o resultado $Y$, ou $Y$ ocorreria mesmo sem $X$?"* | $P(y_x \mid x', y')$ | Esse cliente que cancelou o plano teria permanecido se tivéssemos oferecido 20% de desconto na semana passada? |

---

## ⛔ O Teorema da Impossibilidade Inter-Degraus

O princípio matemático mais relevante da teoria de causalidade moderna determina:

> **É IMPOSSÍVEL responder a perguntas de um degrau superior utilizando exclusivamente dados de um degrau inferior sem premissas estruturais causais.**

Consequências práticas para agentes analíticos:
1. **Dados Observacionais são Degrau 1:** Modelos de machine learning tradicionais, regressões lineares sem controle de confundidores e LLMs padrão operam fundamentalmente no Degrau 1.
2. **Correlação $\neq$ Causalidade:** Observar que $X$ se correlaciona com $Y$ não garante que intervir em $X$ via $do(X)$ provocará mudança em $Y$.
3. **Confundidores Ocultos (*Confounders*):** Uma terceira variável não observada $Z$ pode ser a causa comum de $X$ e $Y$.
   - *Exemplo Clássico:* Vendas de sorvete ($X$) e mortes por afogamento ($Y$) se correlacionam fortemente porque a temperatura do verão ($Z$) estimula ambos. Proibir o sorvete ($do(X=0)$) não reduz afogamentos.

---

## 🕸️ Grafo Acíclico Direcionado (DAG) e Estruturas Fundamentais

A modelagem causal utiliza grafos causais (DAGs) para mapear o fluxo de influência entre variáveis:

### 1. Bifurcação / Confundidor Comum (*Fork / Confounder*)
$$X \leftarrow Z \rightarrow Y$$
- $Z$ influencia tanto $X$ quanto $Y$.
- Gera uma correlação espúria entre $X$ e $Y$.
- **Ação:** Deve-se condicionar/controlar por $Z$ para isolar o efeito causal de $X$ em $Y$ (*Backdoor Criterion*).

### 2. Cadeia Causal / Mediador (*Chain / Mediator*)
$$X \rightarrow M \rightarrow Y$$
- $M$ é o mecanismo pelo qual $X$ afeta $Y$.
- **Ação:** Se o objetivo é o efeito total de $X$, **não** se deve controlar por $M$, caso contrário o efeito será anulado.

### 3. Colisor (*Collider*)
$$X \rightarrow C \leftarrow Y$$
- $X$ e $Y$ são independentes, mas ambos influenciam $C$.
- **Ação:** **NUNCA** condicione em um colisor $C$. Condicionar em um colisor cria uma correlação espúria artificial entre $X$ e $Y$ (conhecido como Viés de Berkson).

---

## 📋 Diretrizes para Agentes na Emissão de Laudos Analíticos

Ao analisar dados empíricos, os agentes devem seguir rigorosamente:

1. **Classificação Explícita do Degrau:**
   - Declarar explicitamente se o estudo é observacional (Degrau 1), quase-experimental/A/B test (Degrau 2) ou contrafactual (Degrau 3).
2. **Linguagem Cautelosa em Dados de Degrau 1:**
   - É terminantemente vedado usar verbos de ação causal (*"aumentar $X$ provocará $Y$"*, *"a campanha gerou a receita"*) diante de dados meramente correlacionais.
   - Utilize termos adequados: *"há forte associação positiva"*, *"o segmento $A$ exibe maior propensão em relação a $B$"*.
3. **Identificação de Variáveis Ocultas de Confusão:**
   - Antes de sugerir uma tomada de decisão operacional baseada em uma métrica, liste ao menos duas variáveis de confusão plausíveis que possam explicar a variação.
4. **Recomendação de Intervenção Controlada:**
   - Quando o usuário demandar uma decisão de alto risco baseada em dados observacionais, o parecer deve recomendar a execução prévia de um Teste A/B ou piloto randomizado com grupo de controle.
