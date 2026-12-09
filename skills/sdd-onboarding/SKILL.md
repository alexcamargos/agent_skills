---
name: sdd-onboarding
description: >-
  Conduz engenharia reversa segura e onboarding de projetos legados
  (brownfield) em Python e stack Web (HTML, CSS, JS/TS e frameworks comuns)
  para o fluxo de desenvolvimento guiado por especificações (SDD). Mapeia
  regras de negócio com evidência arquivo:linha e índice de confiança, cria
  testes de caracterização sem alterar código de produção e gera AGENTS.md,
  docs/spec.md, docs/tasks.md e docs/decisions.md prontos para handoff à
  sdd-pipeline. Use quando o usuário quiser migrar, adaptar ou introduzir IA
  e SDD em um projeto antigo sem especificação ou documentação viva.
---

# SDD Onboarding (Brownfield Reverse-Spec)

O **SDD Onboarding** atua como **Fase 0** para trazer projetos legados (*brownfield*) — originalmente construídos sem especificação executável nem rede de testes estruturada — para um fluxo de engenharia guiado por agentes e especificações (`sdd-pipeline`).

O protocolo combina descoberta somente-leitura, extração rastreável de regras de negócio com índice de confiança, testes de caracterização e geração direta dos artefatos canônicos de SDD, com lentes específicas para **Python** e **stack Web (HTML, CSS, JS/TS e frameworks comuns)**.

```mermaid
flowchart TD
    A["1. RECON (Inventario Deterministico)"] --> B["2. SCOPE (Completo vs. Strangler Fig)"]
    B --> C["3. EXTRACT (Contratos, Evidencia e Confianca)"]
    C --> D["4. PIN (Validacao Humana e Caracterizacao)"]
    D --> E["5. BOOTSTRAP (Artefatos SDD e Handoff)"]
    E -.->|"Handoff limpo"| F["sdd-pipeline (PLAN -> IMPROVE)"]
```

---

## Quando Usar

- Introduzir desenvolvimento guiado por especificações (SDD) e agentes de IA em um projeto existente sem `docs/spec.md`, `docs/tasks.md` ou `AGENTS.md`.
- Mapear regras de negócio implícitas, fluxos ponta a ponta, endpoints, scripts e interações Web de um repositório legado antes de evoluí-lo ou refatorá-lo.
- Congelar o comportamento atual de módulos críticos com testes de caracterização para criar rede de segurança antes de alterações.
- Adotar SDD de forma incremental (*Strangler Fig*) em um repositório antigo grande, trazendo um módulo prioritário por vez.

## Quando Não Usar

- O repositório **já possui** `docs/spec.md`, `docs/tasks.md` e `AGENTS.md` válidos e o usuário quer executar a próxima fatia vertical de entrega — use diretamente `sdd-pipeline`.
- Projeto novo (*greenfield*) começando do zero — alinhe a especificação (opcionalmente com `grill-me`) e inicie direto na `sdd-pipeline`.
- Pergunta puramente conceitual ou correção pontual de uma linha sem objetivo de onboarding SDD.

---

## Artefatos Gerados para Handoff

Todos os artefatos são versionados no próprio repositório e seguem exatamente o contrato consumido pela `sdd-pipeline`:

| Arquivo | Papel | Conteúdo no Onboarding Brownfield |
| :--- | :--- | :--- |
| `AGENTS.md` | Constituição | Stack real detectada, comandos determinísticos efetivamente executados, zonas frágeis do legado e regras preventivas. |
| `docs/spec.md` | Contrato (Spec) | Mapa do sistema, escopo ativo, contratos extraídos com referência `arquivo:linha` e tags `[ALTA]`/`[MEDIA]`/`[BAIXA]`, além de `## Lacunas e Ambiguidades`. |
| `docs/tasks.md` | Backlog (Plano) | Fatias verticais ordenadas em checklist `[ ]`: primeiro estabilização e testes de caracterização, depois refatorações ou novas features. |
| `docs/decisions.md` | Histórico | Decisões arquiteturais herdadas do legado, restrições descobertas e escolha de escopo (completo vs. incremental). |

> **Resolução de `<skill_dir>`:** nos comandos da CLI abaixo, resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado (ex.: `skills/sdd-onboarding` ou `~/.agents/skills/sdd-onboarding`), sem depender do diretório de trabalho atual (CWD) do projeto alvo.

---

## Protocolo Detalhado das 5 Fases

### 1. RECON (Reconhecimento Determinístico — Somente Leitura)
1. **Inventário Estático:**
   - Execute `uv run python <skill_dir>/scripts/sdd_onboarding_cli.py inventory .` para coletar fatos objetivos sem depender de suposições: stacks (`python`, `web`), frameworks (FastAPI, Flask, Django, Streamlit, React, Next.js, Vue, Vite, Tailwind, Express, etc.), entrypoints, diretórios por volume, *hotspots*, testes existentes e artefatos SDD prévios.
2. **Verificação Empírica de Comandos:**
   - Execute os comandos candidatos de teste, lint, checagem de tipos e build retornados pelo inventário (quando seguros e não destrutivos) e registre seus **exit codes reais**.
   - Se a suíte atual estiver quebrada ou ausente, documente o fato como estado inicial sem tentar consertar código de produção nesta fase.

### 2. SCOPE (Delimitação de Escopo — Completo vs. Strangler Fig)
1. **Avaliação de Volume:**
   - Use o campo `Modo recomendado` do inventário (`completo` até ~25 arquivos / ~4.000 linhas; `incremental` acima disso ou em projetos fullstack Python + Web extensos).
2. **Seleção do Escopo Ativo:**
   - No modo **incremental (*Strangler Fig*)**, escolha com o usuário **1 módulo ou fluxo prioritário** (onde haverá mudança próxima ou maior risco de negócio). Quando houver múltiplos módulos candidatos ou trade-offs de priorização não resolvidos pelo código, acione `grill-me` para fechar a decisão de escopo antes de escavar o repositório. O restante entra apenas no mapa de alto nível em `docs/spec.md`.
   - Consulte os critérios completos em [references/characterization-testing.md](references/characterization-testing.md).

### 3. EXTRACT (Extração de Contratos com Evidência e Confiança)
1. **Leitura Estruturada sem Edição:**
   - Percorra o fluxo ponta a ponta do escopo ativo (entrypoint -> regra de negócio -> persistência/renderização) sem modificar arquivos de produção.
   - Aplique as lentes de **Python** (rotas, schemas, CLI, variáveis de ambiente, efeitos colaterais, exceções amplas) e **Web** (páginas HTML, manipulação de DOM, chamadas `fetch`/API, estado cliente, seletores críticos, CSS/layout acoplado) descritas em [references/extraction-rubric.md](references/extraction-rubric.md).
2. **Rastreabilidade e Índice de Confiança Obrigatórios:**
   - Toda regra extraída deve apontar para `` `caminho/arquivo:linha` `` (ou intervalo `` `caminho/arquivo:inicio-fim` ``) e receber uma tag explícita:
     - `[ALTA]`: comprovado no código e coberto por teste automatizado passando.
     - `[MEDIA]`: comprovado no código, mas sem cobertura de teste.
     - `[BAIXA]`: ambiguidade, regra implícita, código morto aparente ou possível bug histórico.
   - Todo item `[BAIXA]` deve aparecer também na tabela `## Lacunas e Ambiguidades` de `docs/spec.md`.

### 4. PIN (Validação Humana via `grill-me` e Testes de Caracterização)
1. **Fechamento de Lacunas Não Resolvíveis pelo Código (`grill-me`):**
   - Sempre que a leitura do código deixar dúvidas de negócio, regras implícitas, contradições ou itens `[BAIXA]` (e `[MEDIA]` de alto risco) que **não possam ser sanados apenas analisando o repositório**, **invoque a skill `grill-me`** para entrevistar o usuário em árvore de decisões.
   - Respeite a separação *Fatos vs. Decisões* do `grill-me`: apure tudo o que está no código antes de abrir a entrevista e leve às rodadas apenas decisões que pertencem ao usuário (regra intencional vs. bug histórico, prioridade de módulos, critérios de aceite).
   - Ao encerrar o `grill-me`, incorpore cada decisão do *Resumo de Entendimento Compartilhado* diretamente em `docs/spec.md` (atualizando o status da lacuna) e em `docs/decisions.md`.
2. **Rede de Segurança (Testes de Caracterização):**
   - Escreva testes de caracterização cobrindo o comportamento observável atual do módulo-alvo **sem editar o código de produção** (`pytest` + `pytest-mock` em Python; Vitest/Jest/Testing Library/Playwright na stack Web).
   - Siga as receitas e limites de isolamento em [references/characterization-testing.md](references/characterization-testing.md). Se um trecho legado for intestável sem edição, registre a barreira como primeira fatia `[ ]` em `docs/tasks.md`.

### 5. BOOTSTRAP & HANDOFF (Geração dos Artefatos SDD)
1. **Escrita dos Artefatos Canônicos:**
   - Gere ou atualize `AGENTS.md`, `docs/spec.md`, `docs/tasks.md` e `docs/decisions.md` seguindo os templates de [references/extraction-rubric.md](references/extraction-rubric.md).
   - Em `docs/tasks.md`, ordene **estabilização e cobertura de itens `[MEDIA]`/`[BAIXA]` antes de novas features ou refatorações**.
2. **Portão Determinístico de Handoff:**
   - Execute `uv run python <skill_dir>/scripts/sdd_onboarding_cli.py verify-traceability .` para garantir que todas as referências `arquivo:linha` existem e estão dentro dos limites reais de cada arquivo.
   - Execute `uv run python <skill_dir>/scripts/sdd_onboarding_cli.py handoff-check .` e confirme `exit code 0`.
   - Se qualquer portão retornar `exit code != 0`, corrija os artefatos de documentação antes de encerrar o onboarding.
3. **Commit de Baseline e Passagem de Bastão:**
   - Organize o commit de baseline do onboarding (artefatos SDD + testes de caracterização, compondo com `git-commit-flow` quando disponível e **nunca executando `git push` automaticamente**) para que o working tree esteja limpo antes da primeira execução de `diff-guard` na `sdd-pipeline`.
   - Encerre entregando o resumo do estado congelado e indicando a primeira fatia `[ ]` pronta para ser executada pela `sdd-pipeline`.

---

## Regras Inegociáveis

- **Zero edição de código de produção durante o onboarding:** nas fases 1 a 4, não refatore nem "limpe" código legado. Alterações de produção acontecem depois, em fatias atômicas com TDD dentro da `sdd-pipeline`.
- **Nenhuma regra sem evidência:** toda afirmação contratual em `docs/spec.md` precisa de referência `arquivo:linha` verificável ou marcação explícita como lacuna `[BAIXA]`.
- **Comandos reais em `AGENTS.md`:** nunca documente comandos de teste, lint ou build como funcionais sem executá-los e observar o `exit code` real.
- **Incrementalismo em repositórios grandes:** nunca tente especificar dezenas de módulos de uma só vez; fatiar por domínio evita perda de contexto e especificações superficiais.

---

## Fronteiras e Composições Opcionais

| Fase | Recurso Autocontido da Skill | Composição Opcional (Skills Irmãs) |
| :--- | :--- | :--- |
| **1. RECON** | `scripts/sdd_onboarding_cli.py` (`inventory`) | — |
| **2. SCOPE** | `references/characterization-testing.md` (critérios Strangler Fig) | `grill-me` (fechar escolha de módulo/prioridade quando houver trade-offs em aberto) |
| **3. EXTRACT** | `references/extraction-rubric.md` (lentes Python/Web e rubrica de confiança) | — |
| **4. PIN** | `references/characterization-testing.md` (receitas pytest / Web) | `grill-me` (obrigatório quando houver lacunas `[BAIXA]` ou dúvidas não resolvíveis apenas analisando o código) |
| **5. BOOTSTRAP** | `scripts/sdd_onboarding_cli.py` (`verify-traceability`, `handoff-check`) | `git-commit-flow` (commit de baseline antes da primeira fatia), `sdd-pipeline` (assume a execução das fatias em `docs/tasks.md`); `python-quality-audit`, `api-impl-modularization`, `data-project-architecture` e `web-ui-craft` entram apenas nas fatias posteriores dentro da `sdd-pipeline`. |

---

## Formato de Saída

Ao concluir o onboarding, entregue um resumo objetivo contendo:

```markdown
### Onboarding SDD Concluído
- **Stack detectada:** <Python / Web / frameworks>
- **Modo aplicado:** <completo | incremental (módulo X)>
- **Artefatos gerados:** `AGENTS.md`, `docs/spec.md`, `docs/tasks.md`, `docs/decisions.md`
- **Testes de caracterização adicionados:** <lista de arquivos ou "Barreira registrada em docs/tasks.md">

### Evidências dos Portões (Fase 5)
| Portão | Comando Executado | Exit Code | Evidência Objetiva |
| :--- | :--- | :---: | :--- |
| Inventário | `uv run python <skill_dir>/scripts/sdd_onboarding_cli.py inventory .` | `0` | `<arquivos/linhas/stacks>` |
| Rastreabilidade | `uv run python <skill_dir>/scripts/sdd_onboarding_cli.py verify-traceability .` | `0` | `<N/N refs válidas; ALTA/MEDIA/BAIXA>` |
| Handoff SDD | `uv run python <skill_dir>/scripts/sdd_onboarding_cli.py handoff-check .` | `0` | `<artefatos OK e N tarefas pendentes>` |
| Testes Atuais | `<comando real ou N/A>` | `<code real>` | `<passed/failed real>` |

### Lacunas Abertas e Próximo Passo
- **Lacunas `[BAIXA]` pendentes:** <lista de IDs `LAC-XX` ou "Nenhuma">
- **Próxima fatia pronta para `sdd-pipeline`:** `<primeiro item [ ] de docs/tasks.md>`
```
