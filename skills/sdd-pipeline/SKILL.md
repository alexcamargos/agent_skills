---
name: sdd-pipeline
description: >-
  Orquestra o ciclo de desenvolvimento orientado por especificações (Plan,
  Test, Implement, Review, Verify, Remember, Improve) em fatias verticais com
  TDD estrito e portões determinísticos. Use quando o usuário pedir para
  implementar funcionalidades guiadas por spec, executar tarefas de docs/tasks.md
  ou conduzir entregas incrementais com especificação viva.
---

# Agent Spec-Driven Development (SDD Pipeline)

O **SDD Pipeline** estabelece um protocolo determinístico de engenharia em 7 fases para desenvolvimento guiado por agentes: **Plan, Test, Implement, Review, Verify, Remember e Improve**.

A regra fundamental de contenção do SDD é o fatiamento vertical: **nunca implemente o sistema inteiro de uma vez só**. Cada iteração consome exatamente uma fatia atômica e testável definida em `docs/tasks.md`.

```mermaid
flowchart TD
    A["1. PLAN (Alinhamento & Fatiamento)"] --> B["2. TEST (Red Phase - Falha Comprovada)"]
    B --> C["3. IMPLEMENT (Green & Refactor)"]
    C --> D["4. REVIEW (Auditoria Cruzada & Diff)"]
    D --> E["5. VERIFY (Portao Deterministico)"]
    E --> F["6. REMEMBER (Sincronizacao de Estado)"]
    F --> G["7. IMPROVE (Meta-Aprendizado & Regras)"]
    G -.->|"Proxima fatia vertical"| A
```

---

## Estrutura de Artefatos Mandatórios

O pipeline requer três documentos vivos no repositório:

| Arquivo | Finalidade | Responsabilidade |
| :--- | :--- | :--- |
| `docs/spec.md` | Especificação funcional, requisitos técnicos, contratos de API e modelos de dados. | Fonte única da verdade das regras de negócio. |
| `docs/tasks.md` | Fatias verticais ordenadas em formato de checklist `[ ]` / `[x]`. | Mapa linear de execução do MVP. |
| `AGENTS.md` | Regras do projeto, comandos de validação, convenções de código e restrições. | Contexto do agente e comandos determinísticos de teste/lint/tipo. |

---

## Protocolo Detalhado das 7 Fases

### 1. PLAN (Alinhamento e Fatiamento Vertical)
1. **Inspeção de Contratos:**
   - Leia `docs/spec.md`, `AGENTS.md` e `docs/tasks.md`.
   - Se `docs/tasks.md` não existir, audite `docs/spec.md` em busca de ambiguidades, preencha as lacunas técnicas e gere as tarefas em fatias atômicas e ordenadas (uma funcionalidade ou endpoint por tarefa).
2. **Seleção Atômica:**
   - Selecione estritamente **uma única tarefa pendente** `[ ]` do checklist.
   - Liste os arquivos que serão criados e alterados antes de tocar no código.
3. **Portão de Alinhamento (Gate):**
   - Caso a fatia envolva novas dependências, mudanças estruturais no banco de dados ou ambiguidades de contrato, confirme a estratégia com o usuário antes de prosseguir.

### 2. TEST (Fase Vermelha / TDD Estrito)
1. **Escrita Orientada à Especificação:**
   - Escreva testes unitários e de integração baseados nos contratos e casos de borda definidos no `docs/spec.md` para a tarefa ativa.
   - Respeite as ferramentas padrão do projeto (ex.: `pytest` com fixtures e `pytest-mock` para Python).
2. **Execução e Comprovação de Falha:**
   - Execute a suíte de testes da tarefa.
   - Confirme visualmente que o teste **falha pelo motivo correto** (ausência de implementação ou erro de asserção esperado), e não por erros de sintaxe ou importação quebrada.
3. **Regra de Contenção:**
   - Proibido escrever código de produção sem um teste prévio falhando.

### 3. IMPLEMENT (Fase Verde e Refatoração)
1. **Implementação Mínima:**
   - Escreva apenas o código de produção necessário para fazer os testes da Fase 2 passarem.
2. **Integridade de Asserções:**
   - É vedado afrouxar, comentar ou alterar asserções dos testes para forçar status verde. O código de produção deve se adaptar ao teste, e não o inverso.
3. **Refatoração Limpa:**
   - Com todos os testes verdes, refatore o código aplicando os padrões de arquitetura e qualidade definidos no `AGENTS.md` e regras do repositório.

### 4. REVIEW (Auditoria Cruzada e Análise de Diff)
1. **Inspeção de `git diff`:**
   - Examine a diferença exata gerada na fatia.
2. **Checklist de Verificação:**
   - **Contratos:** O código adere estritamente às tipagens e schemas de `docs/spec.md`?
   - **Higiene:** Não há chaves de API, senhas, tokens, dados mockados em produção ou imports não utilizados?
   - **Bordas e Falhas:** Exceções conhecidas recebem tratamento adequado?
   - **Escopo:** Mudou apenas o necessário para a fatia atual?

### 5. VERIFY (Portão Determinístico)
Execute rigorosamente os comandos de verificação configurados no `AGENTS.md` ou ambiente do projeto:
1. **Testes e Cobertura:** Suíte completa com medição de cobertura mínima.
2. **Linters e Formatadores:** Validação sem avisos impeditivos (ex.: `ruff check`, `flake8`, `eslint`).
3. **Checagem Estática de Tipos:** Validador de tipos sem erros (ex.: `mypy --strict`, `tsc --noEmit`).
- **Critério de Saída (Gate):** Se qualquer comando falhar (código de saída != 0), o avanço é bloqueado. Retorne imediatamente à Fase 3 para correção.

### 6. REMEMBER (Sincronização de Estado e Especificação Viva)
1. **Atualização do Checklist:**
   - Marque a fatia como concluída `[x]` no `docs/tasks.md`.
2. **Manutenção da Especificação Viva:**
   - Caso decisões técnicas ou detalhes de contrato tenham sido refinados durante a implementação, atualize `docs/spec.md` no mesmo passo.
3. **Histórico de Decisões:**
   - Registre decisões arquiteturais relevantes no histórico de tarefas ou changelog técnico.

### 7. IMPROVE (Meta-Aprendizado Contínuo)
1. **Análise de Fricção:**
   - Avalie o ciclo concluído: houve erros reincidentes de tipagem, falhas de import, ambiguidades de convenção ou loops de depuração?
2. **Extração de Padrões:**
   - Sintetize a lição aprendida em uma instrução clara e concisa.
   - Registre a nova regra preventiva em `AGENTS.md` ou nas regras do agente do projeto para blindar as próximas fatias contra o mesmo erro.
3. **Higiene de Contexto e Commit:**
   - Faça ou sugira o commit atômico da fatia seguindo a convenção de commits semânticos.
   - Limpe ou renove o contexto operacional antes de iniciar o `PLAN` da próxima fatia em `docs/tasks.md`.

---

## Matriz de Integração com Práticas ECC (Everything Claude Code)

Para acelerar e elevar a precisão de cada fase, o pipeline conecta-se diretamente aos padrões consolidados do ECC:

| Fase SDD | Prática ECC Correspondente | Ação Prática |
| :--- | :--- | :--- |
| **1. PLAN** | `plan-canvas`, `search-first`, `contract-first` | Decomposição atômica antes de codificar; consulta a referências antes de reinventar código; congelamento dos contratos de entrada e saída. |
| **2. TEST** | `tdd-workflow`, `python-testing` | Ciclo Red-Green estrito com testes automatizados e proibição de mocks em dados analíticos reais. |
| **3. IMPLEMENT** | `backend-patterns`, `python-patterns` | Código modular, tipado estaticamente, com docstrings completas e tratamento limpo de exceções. |
| **4. REVIEW** | `codehealth-mcp`, `security-review`, `gateguard` | Auditoria de segurança, checagem de débito técnico no diff e conferência de schemas. |
| **5. VERIFY** | `verification-loop` | Bateria inegociável de testes, lint e tipagem antes de qualquer liberação de código. |
| **6. REMEMBER** | `unified-memory`, `living-docs-governance` | Manutenção da especificação viva e documentação contínua de contratos técnicos. |
| **7. IMPROVE** | `continuous-learning-v2`, `growth-log`, `rules-distill` | Destilação de atritos em novas regras do agente para evolução contínua do fluxo de trabalho. |
