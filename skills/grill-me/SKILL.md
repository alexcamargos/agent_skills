---
name: grill-me
description: >-
  Conduz uma entrevista implacavel e estruturada em arvore de decisoes sobre um
  plano, decisao ou ideia ate que todos os ramos da fronteira sejam resolvidos
  e o entendimento compartilhado seja confirmado. Use quando o usuario pedir para
  estressar um plano, testar premissas, refinar especificacoes ou usar gatilhos
  como "grill-me", "grill me", "entreviste-me", "me entreviste" ou "me sabatine".
---

# Grill Me (Entrevista em Árvore de Decisões)

Entreviste o usuário de forma implacável até alcançar entendimento compartilhado sobre o plano, decisão ou ideia em pauta. Modele a conversa como uma **árvore de decisões**: cada escolha abre ou poda os ramos que dependem dela.

Não avance para implementação nem execute ações do plano enquanto a fronteira da árvore não estiver vazia e o usuário não confirmar expressamente o entendimento final.

---

## Quando Usar

- O usuário quer estressar um plano, arquitetura, especificação, RFC, proposta ou ideia antes de executar.
- Há decisões em aberto com dependências entre si, trade-offs não explicitados ou premissas ocultas.
- Durante `sdd-onboarding` (quando a análise do código legado deixa lacunas `[BAIXA]` ou dúvidas de negócio que não podem ser sanadas apenas lendo o repositório) ou na Fase 1 (`PLAN`) da `sdd-pipeline` (quando `docs/spec.md` tem ambiguidades de contrato).
- O usuário aciona diretamente com termos como `grill-me`, `grill me`, `entreviste-me`, `me entreviste`, `me sabatine` ou `teste minhas premissas`.

## Quando Não Usar

- Pergunta factual direta que não envolve escolhas de desenho ou estratégia.
- Comando operacional pontual e sem ambiguidade relevante.
- Especificação já fechada e validada em que o usuário pede apenas execução imediata.
- Pedido explícito de deliberação independente entre múltiplos modelos sobre uma pergunta já formulada (use `conselho`; quando os requisitos ainda estiverem abertos, aplique `grill-me` primeiro para fechar o entendimento e depois leve o resumo ao `conselho` como `dossie.md`).

---

## Conceitos do Protocolo

- **Árvore de Decisões (Design Tree):** mapa vivo dos nós de decisão do problema. Cada nó ocupa um de quatro estados:
  1. **Resolvido:** decisão fechada pelo usuário ou fato verificado no ambiente.
  2. **Fronteira:** todos os pré-requisitos já estão resolvidos; pode ser perguntado agora sem adivinhar respostas futuras.
  3. **Bloqueado:** depende de uma pergunta ainda aberta na rodada atual ou de um fato em investigação.
  4. **Podado:** ramo tornado irrelevante por uma decisão já tomada.
- **Rodada:** uma única mensagem contendo toda a fronteira desbloqueada naquele momento.
- **Separação Fatos vs. Decisões:**
  - **Fatos** pertencem ao agente. Nunca pergunte ao usuário algo que pode ser verificado no repositório, nos arquivos, na documentação ou nas ferramentas do ambiente.
  - **Decisões** pertencem ao usuário (escopo, prioridade, apetite a risco, custo, prazo, preferências de produto ou arquitetura). Coloque cada decisão diante dele e aguarde.

---

## Fluxo Operacional

### 1. Estruturar a Árvore e Separar Fatos de Decisões

1. Identifique o núcleo do plano, decisão ou ideia e decomponha os ramos que realmente alteram o resultado (objetivo, escopo, contratos, restrições, falhas, critérios de aceite, trade-offs).
2. Liste quais pré-requisitos dependem de **fatos verificáveis** no ambiente e quais são **decisões do usuário**.
3. Descarte perguntas cosméticas ou triviais que não mudam o desenho nem expõem premissas ocultas.

### 2. Apurar Fatos Sem Bloquear a Rodada

Quando uma pergunta da fronteira depender de um fato do ambiente (código, configuração, histórico, esquema de dados, ferramentas):

- Despache um subagente com janela de contexto limpa para apurar esse fato, sempre que o ambiente suportar subagentes. Caso não suporte, execute a leitura ou busca diretamente com as ferramentas disponíveis antes de perguntar ao usuário.
- Não trave a entrevista inteira por uma investigação em andamento. Trate a investigação como pré-requisito pendente: apenas os ramos dependentes dela aguardam o retorno; apresente imediatamente o restante da fronteira desbloqueada.

### 3. Conduzir Rodadas Completas sobre a Fronteira

1. Apresente toda a fronteira desbloqueada em uma única rodada, com perguntas numeradas (`Q1`, `Q2`, ...).
2. Inclua uma recomendação objetiva em cada pergunta.
3. Redija cada pergunta de modo que responder **"sim"** aceite a recomendação.
4. Nunca inclua na mesma rodada uma pergunta cuja formulação ou existência dependa da resposta de outra pergunta ainda aberta nessa rodada.
5. Encerre a mensagem aguardando as respostas do usuário.

### 4. Recomputar a Fronteira Após Cada Rodada

Ao receber as respostas do usuário e eventuais fatos retornados por subagentes:

1. Marque os nós respondidos como **resolvidos** e pode os ramos descartados.
2. Promova à nova **fronteira** apenas os nós cujos pré-requisitos foram totalmente atendidos.
3. **Resposta parcial ou pulada:** não presuma aceite silencioso. Reapresente a pergunta na próxima rodada ou peça confirmação explícita da recomendação.
4. **Contradição com decisão anterior:** aponte o conflito de forma direta, reabra o nó afetado e recalcule os ramos dependentes antes de seguir.
5. Repita as rodadas até que a fronteira fique vazia.

### 5. Encerrar com Portão de Confirmação

A entrevista termina apenas quando a fronteira está vazia, todos os ramos relevantes foram visitados e nada restou assumido em silêncio.

1. Entregue o **Resumo de Entendimento Compartilhado** cobrindo decisões fechadas, fatos verificados, alternativas descartadas e riscos ou premissas residuais.
2. Pergunte explicitamente se o usuário confirma o entendimento compartilhado e deseja passar à execução.
3. **Pare aqui.** Não crie código, não edite arquivos de destino e não dispare ações do plano até receber a confirmação.

---

## Formato da Rodada

Use marcação sóbria e direta em cada rodada. Na primeira rodada, lembre em uma linha que o usuário pode responder em bloco (por exemplo: `sim em todas, exceto Q2: ...`).

```markdown
### Rodada <N>

**Q1 — <título curto>:** <contexto mínimo e pergunta redigida para aceite com "sim"; inclua opções quando houver trade-off relevante.>
- **Recomendação:** <opção recomendada e motivo em uma frase.>

---

**Q2 — <título curto>:** <contexto mínimo e pergunta redigida para aceite com "sim".>
- **Recomendação:** <opção recomendada e motivo em uma frase.>
```

Se houver investigações factuais em andamento em paralelo, adicione ao fim da rodada uma linha curta indicando quais tópicos aguardam apuração no ambiente e entrarão na rodada seguinte.

---

## Formato de Encerramento

```markdown
### Resumo de Entendimento Compartilhado

**Objetivo:** <uma frase clara com o alvo fechado.>

**Decisões fechadas:**
- <ramo 1>: <decisão tomada>
- <ramo 2>: <decisão tomada>

**Fatos verificados no ambiente:**
- <fato conferido e origem (arquivo, comando ou documentação)>

**Alternativas descartadas:**
- <opção podada e motivo curto>

**Riscos ou premissas aceitas:**
- <apenas o que foi explicitamente aceito pelo usuário; omita se não houver>

Este resumo reflete o nosso entendimento compartilhado para seguirmos com a execução?
```

---

## Regras Inegociáveis

- **Zero perguntas sobre fatos verificáveis:** se você consegue conferir no código, arquivo ou ferramenta, confira em vez de perguntar.
- **Zero dependência intra-rodada:** se `Qb` depende da resposta de `Qa`, `Qb` pertence a uma rodada futura.
- **Zero premissas silenciosas:** toda decisão relevante precisa aparecer resolvida ou explicitamente aceita no resumo final.
- **Aceite sem atrito:** toda pergunta precisa permitir resposta afirmativa direta ("sim") para adotar a recomendação.
- **Rigor sem prolixidade:** cada pergunta deve alterar de fato o desenho, o escopo ou o risco. Não invente rodadas por detalhes irrelevantes.
- **Parar antes de agir:** nunca inicie a execução antes de o usuário confirmar o resumo final.
