# Grill Me

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **Grill Me** conduz entrevistas implacáveis e estruturadas em árvore de decisões sobre um plano, decisão ou ideia até que todos os ramos relevantes da fronteira estejam resolvidos e o entendimento compartilhado seja confirmado pelo usuário.

---

## Princípios Operacionais

1. **Árvore de Decisões e Fronteira:** cada decisão abre ou poda decisões dependentes. Cada rodada pergunta apenas a **fronteira** — o conjunto de decisões cujos pré-requisitos já foram resolvidos.
2. **Aceite Rápido por "Sim":** toda pergunta da rodada traz uma recomendação explícita e é formulada de modo que responder "sim" feche aquele ramo sem atrito.
3. **Fatos com o Agente, Decisões com o Usuário:** fatos verificáveis no repositório, documentação ou ferramentas são apurados pelo agente (preferencialmente via subagente com contexto limpo) sem travar o restante da fronteira.
4. **Parar Antes de Agir:** o agente não implementa código nem dispara ações enquanto a fronteira não zerar e o usuário não confirmar explicitamente o resumo final.

---

## Fluxo da Entrevista

```mermaid
flowchart TD
    A["1. Mapear árvore e separar fatos de decisões"] --> B{"Há fatos verificáveis no ambiente?"}
    B -->|Sim| C["Despachar apuração em paralelo (subagente limpo ou busca local)"]
    B -->|Não| D["2. Montar rodada com toda a fronteira desbloqueada"]
    C --> D
    D --> E["3. Apresentar Q1..Qn com recomendações aceitáveis por 'sim'"]
    E --> F["4. Receber respostas e fatos apurados"]
    F --> G["5. Podar ramos, checar contradições e recomputar fronteira"]
    G --> H{"Fronteira vazia?"}
    H -->|Não| D
    H -->|Sim| I["6. Entregar Resumo de Entendimento Compartilhado"]
    I --> J{"Usuário confirmou?"}
    J -->|Não / Ajustes| G
    J -->|Sim| K["Liberado para executar o plano"]
```

---

## Gatilhos e Alias Semântico (`entreviste-me`)

O identificador canônico da skill é `grill-me`, mas o frontmatter inclui gatilhos em português (`entreviste-me`, `me entreviste`, `me sabatine`, `teste minhas premissas`) para ativação natural em qualquer ambiente compatível com o padrão Agent Skills, sem duplicar diretórios.

---

## Como Utilizar

Acione a skill antes de transformar um plano ou ideia em código, especificação definitiva ou decisão difícil de reverter:

```markdown
/grill-me Quero desenhar uma arquitetura de webhooks com retry e dead-letter queue
para o nosso serviço de cobrança.
```

```markdown
Entreviste-me sobre o plano de migrar o pipeline de dados de Pandas para Polars
neste repositório antes de começarmos a refatoração.
```

---

## Estrutura de Arquivos da Skill

- [`SKILL.md`](SKILL.md): protocolo operacional completo consumido pelo agente.
- [`evals.json`](evals.json): cenários comportamentais positivos e negativos de disparo.
