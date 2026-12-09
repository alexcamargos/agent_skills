# Testes de Caracterização e Estratégia Incremental (Strangler Fig)

Este guia orienta a **Fase 2 (`SCOPE`)** e a **Fase 4 (`PIN`)** da skill `sdd-onboarding`, cobrindo projetos em Python e stack Web (HTML, CSS, JS/TS e frameworks comuns).

---

## 1. Quando Usar Onboarding Completo vs. Incremental

| Cenário do Repositório | Modo Recomendado | Como Fatiar |
| :--- | :--- | :--- |
| Até ~25 arquivos de código e ~4.000 linhas | **Completo** | Mapear todos os módulos principais em uma única rodada, priorizando testes de caracterização nos fluxos críticos. |
| Acima de 25 arquivos ou > 4.000 linhas (ou monorepo Python + Web) | **Incremental (*Strangler Fig*)** | Escolher **1 domínio/fluxo prioritário** (geralmente onde o usuário precisa mexer primeiro ou o maior *hotspot* de risco). Documentar o restante apenas no mapa de alto nível em `docs/spec.md`. |

Critérios para escolher o primeiro módulo no modo incremental:
1. Área onde haverá mudança de funcionalidade ou correção de bug imediata.
2. Fluxo de maior impacto no negócio (cálculo, autenticação, persistência, checkout, pipeline principal).
3. Fronteira com entradas e saídas observáveis (função pura, rota HTTP, comando CLI ou componente/página Web isolável).

---

## 2. Princípio dos Testes de Caracterização

Um **teste de caracterização** (*Golden Master* / teste de paridade) não descreve o que o código *deveria* fazer idealmente — ele congela o que o código legado **faz hoje**, com entradas e saídas observáveis, **sem alterar o código de produção**.

Regras estritas na Fase 4 (`PIN`):
1. **Não refatore para testar:** escreva o teste contra a interface pública atual (rota, CLI, função, DOM renderizado). Se um módulo é completamente intestável sem edição, registre a barreira em `docs/tasks.md` como a primeira fatia da `sdd-pipeline` em vez de editar produção durante o onboarding.
2. **Isolamento de efeitos colaterais:** use `tmp_path` e `pytest-mock` (`mocker`) em Python, ou mocks de `fetch`/storage em JS/TS, estritamente dentro de `tests/`. Nunca dispare chamadas reais de escrita em produção, e-mails ou cobranças.
3. **Bugs históricos descobertos:** não corrija silenciosamente. Documente o comportamento atual no teste (ou marque com `pytest.mark.xfail` / comentário vinculado a `LAC-XX`) e crie uma fatia explícita em `docs/tasks.md` para correção após confirmação humana.

---

## 3. Receitas Práticas por Stack

### 3.1 Python
- **Toolchain preferencial:** `pytest` (testes em função com fixtures nativas) e `pytest-mock` (`mocker`), executados via `uv run pytest`. Nunca introduza `unittest.TestCase`.
- **Scripts / Serviços / Lógica pura:**
  - Capture entradas representativas (incluindo bordas: vazio, nulo, formato inválido) e valide saída estruturada e exceções lançadas.
  - Para arquivos gerados (CSV, JSON, HTML), grave em `tmp_path` e valide schema/conteúdo determinístico.
- **APIs (FastAPI / Flask / Django):**
  - Use o cliente de teste nativo (`TestClient`, `app.test_client()`, `django.test.Client`) para fixar status HTTP, headers essenciais e contrato JSON das rotas no escopo.
- **Streamlit:**
  - Isole e caracterize primeiro as funções de transformação/serviço; para a interface, utilize `streamlit.testing.v1.AppTest` quando disponível na versão instalada.

### 3.2 Stack Web (HTML, CSS, JS/TS e Frameworks)
- **JavaScript / TypeScript puro ou módulos ES (Vitest / Jest):**
  - Caracterize funções utilitárias, validadores, formatadores, parsers e gerenciamento de estado.
  - Congele payloads enviados/recebidos de APIs mockando apenas a borda de rede (`fetch` / `axios`) no ambiente de teste.
- **Componentes (React / Vue / Svelte / Next.js):**
  - Use Testing Library (`@testing-library/react`, `@testing-library/vue`) para testar comportamento visível ao usuário (texto renderizado, submissão de formulário, estados de erro/carregamento), evitando testar detalhes internos de implementação.
- **HTML/CSS/JS clássico sem bundler (ou páginas multi-página):**
  - Se não houver runner JS instalado, priorize testes de contrato na camada de servidor/renderização ou testes E2E leves com Playwright (`@playwright/test` ou `playwright` Python) validando carregamento sem erros de console, elementos críticos visíveis e fluxo principal de formulário.
  - Caso o ambiente não permita instalar runner de browser no momento, registre o fluxo manual verificável e adicione a configuração da suíte de testes como primeira fatia `[ ]` em `docs/tasks.md`.

---

## 4. Critério de Saída da Fase 4 (`PIN`)

A Fase 4 termina quando:
1. Todos os itens `[BAIXA]` críticos do módulo no escopo foram apresentados ao usuário (resolvidos ou formalmente adiados em `docs/spec.md`).
2. Os testes de caracterização escritos passam de forma reproduzível (`exit code 0`), ou a barreira de testabilidade foi documentada explicitamente como primeira fatia em `docs/tasks.md`.
3. Os comandos de teste reais executados foram anotados com seus respectivos `exit codes` para compor o `AGENTS.md` na Fase 5.
