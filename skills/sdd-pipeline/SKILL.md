---
name: sdd-pipeline
description: >-
  Orquestra o ciclo de desenvolvimento orientado por especificações (Plan,
  Test, Implement, Review, Verify, Remember, Improve) em fatias verticais com
  TDD estrito, portões factuais pré-edição e verificação determinística. Use
  quando o usuário pedir para implementar funcionalidades guiadas por spec,
  executar tarefas de docs/tasks.md ou conduzir entregas incrementais com
  especificação viva.
---

# Agent Spec-Driven Development (SDD Pipeline)

O **SDD Pipeline** estabelece um protocolo determinístico e autocontido de engenharia em 7 fases para desenvolvimento guiado por agentes: **Plan, Test, Implement, Review, Verify, Remember e Improve**.

A regra fundamental de contenção do SDD é o fatiamento vertical: **nunca implemente o sistema inteiro de uma vez só**. Cada iteração consome exatamente uma fatia atômica e testável definida em `docs/tasks.md`.

```mermaid
flowchart TD
    A["1. PLAN (Alinhamento, Impacto & Fatiamento)"] --> B["2. TEST (Red Phase - Falha Comprovada)"]
    B --> C["3. IMPLEMENT (Green & Refactor)"]
    C --> D["4. REVIEW (Diff Guard, Seguranca & Saude)"]
    D --> E["5. VERIFY (Portao Deterministico)"]
    E --> F["6. REMEMBER (Documentacao Viva & Decisoes)"]
    F --> G["7. IMPROVE (Meta-Aprendizado & Commit Atomico)"]
    G -.->|"Proxima fatia vertical"| A
```

---

## Quando Usar

- Implementar uma nova funcionalidade, endpoint ou módulo guiado por `docs/spec.md` e `docs/tasks.md`.
- Auditar lacunas em `docs/spec.md` e quebrar um escopo em fatias verticais atômicas antes de codificar.
- Conduzir entregas incrementais com TDD estrito, revisão de segurança no diff, portões de verificação e manutenção da especificação viva.

## Quando Não Usar

- Repositórios legados (*brownfield*) que ainda não possuem `docs/spec.md`, `docs/tasks.md` ou `AGENTS.md` — execute primeiro `sdd-onboarding` para mapear o comportamento atual, congelar testes de caracterização e gerar os artefatos iniciais de handoff.
- Perguntas puramente conceituais que não envolvem planejamento, alteração de código ou execução de tarefas no repositório.
- Ajustes cosméticos triviais de uma linha fora de fluxo orientado a especificação quando o usuário pediu apenas uma edição pontual.

---

## Estrutura de Artefatos Mandatórios

O pipeline opera sobre documentos vivos versionados no próprio repositório (sem dependência de cofres externos ou plugins terceiros):

| Arquivo | Papel | Responsabilidade |
| :--- | :--- | :--- |
| `docs/spec.md` | Contrato (Spec) | Fonte única da verdade para regras de negócio, contratos de API/CLI, schemas e casos de borda. |
| `docs/tasks.md` | Status (Plano) | Mapa linear de fatias verticais ordenadas em checklist `[ ]` / `[x]`. |
| `AGENTS.md` | Constituição (Regras) | Convenções de código, comandos determinísticos de teste/lint/tipo e regras preventivas do projeto. |
| `docs/decisions.md` *(opcional)* | Histórico (Decisões) | Registro compacto de decisões arquiteturais e remoções intencionais (ou bloco `## Histórico de Decisões` em `docs/tasks.md`). |

> **Resolução de `<skill_dir>`:** nos comandos da CLI abaixo, resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado (ex.: `skills/sdd-pipeline` ou `~/.agents/skills/sdd-pipeline`), sem depender do diretório de trabalho atual (CWD) do projeto alvo.

---

## Protocolo Detalhado das 7 Fases

### 1. PLAN (Alinhamento, Search-First, Contract-First e Fatiamento)
1. **Preflight de Artefatos (e Fallback para `sdd-onboarding`):**
   - Execute `uv run python <skill_dir>/scripts/sdd_gate_cli.py preflight .` e leia `docs/spec.md`, `AGENTS.md` e `docs/tasks.md`.
   - **Portão de Bootstrap Obrigatório:** se o `preflight` retornar bloqueio por ausência ou vazio de `docs/spec.md` ou `AGENTS.md` (`recommended_skill: sdd-onboarding`), **interrompa imediatamente o fluxo da `sdd-pipeline` e invoque `sdd-onboarding`** para conduzir a Fase 0 (engenharia reversa, validação de lacunas com `grill-me`, testes de caracterização e bootstrap dos artefatos). Retome a `sdd-pipeline` somente após `sdd_onboarding_cli.py handoff-check .` aprovar com `exit code 0`.
   - Se `docs/spec.md` e `AGENTS.md` já existirem mas `docs/tasks.md` ainda não existir, audite `docs/spec.md` em busca de ambiguidades de contrato (acionando `grill-me` se houver decisões em aberto) e gere `docs/tasks.md` em fatias verticais atômicas e ordenadas (uma funcionalidade ou endpoint por item `[ ]`).
2. **Seleção Atômica e Search-First:**
   - Selecione estritamente **uma única tarefa pendente** `[ ]` de `docs/tasks.md`.
   - Antes de propor código novo, pesquise o repositório e as dependências declaradas para reaproveitar utilitários, tipos e convenções já existentes.
   - Congele em `docs/spec.md` entradas, saídas, invariantes e erros esperados da fatia (Contract-First).
3. **Portão Factual Pré-Edição:**
   - Liste os arquivos que serão criados ou alterados antes de tocar no código.
   - Para cada arquivo alvo relevante, execute `uv run python <skill_dir>/scripts/sdd_gate_cli.py impact . <caminho_alvo>` para coletar consumidores/importadores, superfície pública afetada e possíveis arquivos duplicados.
   - Consulte os critérios completos em [references/gates-and-review-checklists.md](references/gates-and-review-checklists.md).
4. **Portão de Alinhamento (Gate):**
   - Caso a fatia envolva novas dependências, mudanças estruturais no banco de dados, comandos destrutivos ou ambiguidades de contrato, confirme a estratégia com o usuário antes de prosseguir (em specs com múltiplas decisões abertas, componha opcionalmente com `grill-me`).

### 2. TEST (Fase Vermelha / TDD Estrito)
1. **Escrita Orientada à Especificação:**
   - Escreva testes unitários e de integração focados em **comportamento observável**, contratos e casos de borda definidos em `docs/spec.md` para a fatia ativa.
   - Garanta isolamento total entre testes e respeite a toolchain do projeto (ex.: `pytest` com fixtures e `pytest-mock` em Python; nunca `unittest`).
   - Mantenha stubs e dados sintéticos estritamente restritos a `tests/`.
2. **Execução e Comprovação de Falha (RED):**
   - Execute a suíte de testes da fatia.
   - Confirme objetivamente que o teste **falha pelo motivo correto** (comportamento ausente ou asserção esperada), nunca por erro de sintaxe ou importação quebrada.
3. **Regra de Contenção:**
   - Proibido escrever código de produção sem teste prévio falhando.

### 3. IMPLEMENT (Fase Verde e Refatoração)
1. **Implementação Mínima (GREEN):**
   - Escreva apenas o código de produção necessário para fazer os testes da Fase 2 passarem, usando exclusivamente dados reais/empíricos em produção.
2. **Integridade de Asserções:**
   - É vedado afrouxar, comentar ou alterar asserções dos testes para forçar status verde. O código de produção se adapta ao contrato testado.
3. **Refatoração Limpa:**
   - Com todos os testes verdes, refatore mantendo tipagem estática, modularidade, tratamento específico de exceções e padrões definidos em `AGENTS.md`.
   - Em projetos Python, aplique as convenções da toolchain moderna (`uv`, `ruff` com `BLE001`/`B014`, `mypy`, docstrings Google); em arquiteturas multi-módulo ou pipelines de dados, respeite as fronteiras locais do projeto.

### 4. REVIEW (Auditoria de Diff, Segurança e Saúde Estrutural)
1. **Portão Automatizado de Diff:**
   - Execute `uv run python <skill_dir>/scripts/sdd_gate_cli.py diff-guard .` e inspecione `git diff`.
2. **Checklist Obrigatório:**
   - **Contratos e Escopo:** aderência estrita a `docs/spec.md` e alterações restritas à fatia atual.
   - **Segurança:** ausência de segredos, credenciais, `.env`, injeção SQL/comando, falha de validação de entrada ou exposição de dados sensíveis.
   - **Saúde Estrutural Local:** ausência de `except:`/`except Exception`, funções excessivamente longas (> 60 linhas), aninhamento profundo (> 4 níveis) ou resíduos de depuração (`breakpoint()`, `pdb`, `console.log`).
   - **Detalhes completos:** [references/gates-and-review-checklists.md](references/gates-and-review-checklists.md).

### 5. VERIFY (Portão Determinístico)
Execute rigorosamente os comandos configurados em `AGENTS.md` (ou na stack do repositório) nesta ordem:
1. **Build / Sintaxe:** compilação ou checagem de importação limpa (quando aplicável).
2. **Checagem Estática de Tipos:** validador sem erros (ex.: `uv run mypy src tests`, `tsc --noEmit`).
3. **Linters e Formatadores:** validação limpa (ex.: `uv run ruff check . && uv run ruff format --check .`, `eslint`).
4. **Suíte Completa de Testes e Cobertura:** execução total com verificação do limiar configurado (referência padrão: ≥ 80% na fatia).
5. **Portão de Diff e Higiene:** `uv run python <skill_dir>/scripts/sdd_gate_cli.py diff-guard .`.
- **Critério de Saída (Gate):** registre todos os comandos e códigos de saída na tabela de evidência. Se qualquer portão retornar `exit code != 0`, o avanço é bloqueado e o fluxo retorna imediatamente à Fase 3 (`IMPLEMENT`).

### 6. REMEMBER (Sincronização de Documentação Viva e Decisões)
1. **Atualização do Status:**
   - Marque a fatia como concluída `[x]` em `docs/tasks.md`.
2. **Sincronização do Contrato:**
   - Se a implementação refinou contratos, bordas ou comportamentos, atualize `docs/spec.md` no mesmo ciclo.
3. **Memória Durável no Repositório:**
   - Registre decisões arquiteturais relevantes ou remoções intencionais em `docs/decisions.md` (ou na seção `## Histórico de Decisões` de `docs/tasks.md`).
   - Atualize apenas o papel afetado; siga [references/living-docs-and-improve.md](references/living-docs-and-improve.md).

### 7. IMPROVE (Meta-Aprendizado, Regras e Commit Atômico)
1. **Análise de Fricção:**
   - Avalie o ciclo concluído buscando atritos concretos (erros repetidos de tipagem, importação, contrato ou retrabalho). Se não houver fricção relevante, declare explicitamente sem inventar regras.
2. **Extração e Destilação de Padrões:**
   - Sintetize atritos reais no formato *Contexto -> Causa raiz -> Padrão preventivo* descrito em [references/living-docs-and-improve.md](references/living-docs-and-improve.md).
   - Promova a regra para `AGENTS.md` apenas se for recorrente/de alto impacto, verificável, aplicável ao projeto e não duplicada.
3. **Commit Atômico e Higiene de Contexto:**
   - Organize o commit atômico da fatia seguindo Conventional Commits (compondo com `git-commit-flow` quando disponível) e **nunca execute `git push` automaticamente** sem pedido explícito.
   - Encerre a fatia com resumo fechado antes de iniciar o `PLAN` da próxima tarefa em `docs/tasks.md`.

---

## Regras Inegociáveis

- **Uma fatia por ciclo:** jamais avance para o próximo item `[ ]` antes de concluir `VERIFY` e `REMEMBER` da fatia ativa.
- **TDD sem atalhos:** nunca escreva código de produção antes do teste falhar e nunca enfraqueça asserções.
- **Evidência real de comandos:** nunca omita falhas nem fabrique resultados de lint, tipos ou testes.
- **Autonomia total:** esta skill funciona integralmente de forma autocontida usando apenas seus arquivos internos, Git e a toolchain padrão do projeto.

---

## Matriz de Recursos Internos e Composições Opcionais

| Fase SDD | Recurso Autocontido da Skill | Composição Opcional (Skills Irmãs Locais) |
| :--- | :--- | :--- |
| **1. PLAN** | `scripts/sdd_gate_cli.py` (`preflight`, `impact`), `references/gates-and-review-checklists.md` | `sdd-onboarding` (fallback obrigatório quando `preflight` detectar ausência de `docs/spec.md` ou `AGENTS.md`), `grill-me` (destravar specs ambíguas), `ml-modeling-lifecycle` (contrato de dados, split e baseline em ML) |
| **2. TEST** | `references/gates-and-review-checklists.md` (critérios de TDD e isolamento) | `python-quality-audit` (`pytest`/`pytest-mock`), `ml-modeling-lifecycle` (testes de contrato e prevenção de leakage) |
| **3. IMPLEMENT** | `AGENTS.md` + `docs/spec.md` do repositório alvo | `python-quality-audit`, `python-performance-optimization` (gargalos de latência/memória), `api-impl-modularization`, `data-project-architecture`, `ml-modeling-lifecycle` (pipeline encapsulado) |
| **4. REVIEW** | `scripts/sdd_gate_cli.py` (`diff-guard`), `references/gates-and-review-checklists.md` | `python-quality-audit` (auditoria AST completa), `python-performance-optimization` (`perf_profile_cli.py scan` para `PERF-001`..`PERF-007`) |
| **5. VERIFY** | `scripts/sdd_gate_cli.py` (`diff-guard`), tabela de evidência de exit codes | `python-quality-audit` (bateria Astral), `python-performance-optimization` (`perf_profile_cli.py compare` / `pytest-benchmark`), `ml-modeling-lifecycle` (portão de promoção, calibração e `EXPERIMENTS.md`) |
| **6. REMEMBER** | `references/living-docs-and-improve.md` (governança de docs vivos e decisões) | — |
| **7. IMPROVE** | `references/living-docs-and-improve.md` (padrões transferíveis e destilação) | `git-commit-flow` (higiene de stage e Conventional Commits pt-BR) |

---

## Formato de Saída

Ao concluir cada fatia vertical, entregue um resumo objetivo contendo:

```markdown
### Fatia Concluída
- **Tarefa (`docs/tasks.md`):** <título exato da fatia marcada como [x]>
- **Arquivos criados/alterados:** <lista objetiva>

### Evidências de Verificação (Fase 5)
| Portão | Comando Executado | Exit Code | Evidência Objetiva |
| :--- | :--- | :---: | :--- |
| Tipos | `<comando ou N/A>` | `0` | `<resultado real>` |
| Lint / Format | `<comando ou N/A>` | `0` | `<resultado real>` |
| Testes / Cobertura | `<comando>` | `0` | `<passed/failed e cobertura %>` |
| Diff Guard | `uv run python <skill_dir>/scripts/sdd_gate_cli.py diff-guard .` | `0` | `<contagem de achados>` |

### Documentação Viva e Melhoria Contínua (Fases 6 e 7)
- **Especificação / Decisões:** <atualizações em docs/spec.md e docs/decisions.md ou "Sem alterações de contrato">
- **Regra destilada (`AGENTS.md`):** <nova regra preventiva ou "Nenhum atrito recorrente identificado">
- **Próxima fatia (`docs/tasks.md`):** <próximo item [ ] ou "Todas as tarefas concluídas">
```
