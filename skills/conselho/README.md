# Conselho

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **Conselho** orquestra um colegiado deliberativo composto por tres modelos de ponta de provedores distintos (Claude, GPT e Gemini) para analisar uma pergunta complexa, realizar revisao cruzada anonima e consolidar uma conclusao unica ratificada com trilha completa de auditoria em disco.

---

## Principios Operacionais

1. **Independencia entre Provedores:** As tres cadeiras pertencem a familias e provedores distintos (Anthropic, OpenAI e Google), reduzindo vieses correlacionados de uma unica familia de modelos.
2. **Anonimizacao por Sorteio:** A cada sessao, o Relator sorteia as letras `A`, `B` e `C` entre os modelos. Durante as rodadas, os pareceres circulam apenas por letra para que cada argumento pese pela evidencia.
3. **Execucao Sem Memoria entre Rodadas:** Cada rodada abre agentes limpos lendo apenas os arquivos especificados no despacho, evitando contaminacao de contexto e registrando toda a deliberacao em disco.
4. **Fonte Antes da Contagem:** Antes de contar votos ou redigir a minuta final, o Relator confere diretamente na fonte qualquer objecao factual que possa alterar a decisao recomendada.

---

## Fluxo de Deliberacao

```mermaid
flowchart TD
    A["1. Instruir (dossie.md + sorteio A/B/C)"] --> B["2. Rodada 1: Pareceres independentes"]
    B --> C["3. Rodada 2: Replicas e revisao cruzada"]
    C --> D["4. Conferencia na fonte e minuta.md"]
    D --> E["5. Rodada 3: Ratificacao (ASSINO / EMENDO / VOTO VENCIDO)"]
    E -->|Minuta alterada| F["Rodada 4: Votacao final binaria"]
    E -->|Minuta inalterada| G["6. Ata final (ata.md) + resposta ao usuario"]
    F --> G
```

---

## Pre-requisitos de Ambiente

Para rodar o protocolo completo com tres cadeiras independentes, o ambiente do agente precisa conseguir disparar os tres provedores em paralelo (via subagente nativo da sessao combinado com CLIs autenticadas, orquestrador multi-provedor ou API) com acesso compartilhado a pasta do conselho.

Caso algum provedor nao esteja disponivel no ambiente, o Relator pausa na etapa de instrucao e pede definicao ao usuario (substituir familia, seguir com duas cadeiras ou cancelar).

---

## Como Utilizar

Acione a skill quando uma decisao tecnica, arquitetural, estrategica ou analitica justificar revisao cruzada por mais de um modelo:

```markdown
/conselho Decida se devemos migrar a fila atual de eventos para RabbitMQ ou Kafka,
considerando as restricoes descritas em docs/arquitetura.md.
```

```markdown
Use a skill conselho para auditar os riscos tecnicos e contratuais da proposta em
docs/proposta-fornecedor.md e recomendar aceitar, renegociar ou recusar.
```

---

## Artefatos Gerados por Sessao

Cada execucao grava uma pasta datada (por padrao em `conselho/<AAAA-MM-DD>-<slug>/`):

- `dossie.md`: pergunta neutra, contexto, material de referencia, opcoes e restricoes.
- `rodada-1/A.md`, `B.md`, `C.md`: pareceres independentes iniciais.
- `rodada-2/A.md`, `B.md`, `C.md`: replicas de revisao cruzada e posicoes revisadas.
- `minuta.md`: sintese redigida pelo Relator apos verificacao factual na fonte.
- `rodada-3/` (e `rodada-4/`, se houver emendas aplicadas): votos de ratificacao.
- `ata.md`: registro final com conclusao ratificada, placar de origem e final, mapeamento `letra -> modelo`, mudancas de posicao e votos vencidos.

---

## Estrutura de Arquivos da Skill

- [`SKILL.md`](SKILL.md): protocolo operacional completo consumido pelo agente Relator e pelos despachos das cadeiras.
