# Rubrica de Extração, Confiança e Templates SDD (Brownfield)

Este guia define como documentar comportamento extraído de sistemas legados sem fabricar regras, mantendo rastreabilidade verificável pela CLI `scripts/sdd_onboarding_cli.py`.

## Sumário
- [1. Índice de Confiança e Rastreabilidade](#1-índice-de-confiança-e-rastreabilidade)
- [2. Lentes de Extração por Stack](#2-lentes-de-extração-por-stack)
- [3. Templates de Artefatos para Handoff (sdd-pipeline)](#3-templates-de-artefatos-para-handoff-sdd-pipeline)

---

## 1. Índice de Confiança e Rastreabilidade

Toda afirmação contratual em `docs/spec.md` deve combinar:

1. **Evidência de código:** caminho relativo POSIX com linha ou intervalo em backticks (ex.: `` `src/billing/calc.py:42-68` `` ou `` `web/src/components/Cart.tsx:18` ``).
2. **Tag de confiança explícita:**

| Tag | Critério Objetivo | Ação Obrigatória |
| :--- | :--- | :--- |
| `[ALTA]` | Comportamento comprovado diretamente no código **e** coberto por teste automatizado que passa hoje. | Pronto para servir de contrato base na `sdd-pipeline`. |
| `[MEDIA]` | Comportamento lido diretamente no código, mas **sem teste automatizado** cobrindo o fluxo. | Priorizar teste de caracterização na Fase 4 (`PIN`) antes de refatorar. |
| `[BAIXA]` | Regra implícita, ambiguidade, código morto aparente, configuração externa não versionada ou contradição entre código e docs antigos. | Registrar na seção `## Lacunas e Ambiguidades` e validar com o usuário antes de alterar o módulo. |

> **Regra de ouro:** se não existe evidência no código nem confirmação explícita do usuário, o item **não** pode receber `[ALTA]` nem `[MEDIA]`.

---

## 2. Lentes de Extração por Stack

### Python (FastAPI, Flask, Django, Streamlit, Scripts e Serviços)
- **Contratos de entrada/saída:** rotas HTTP, schemas Pydantic/dataclasses, argumentos CLI (`argparse`/`typer`/`click`), variáveis de ambiente lidas via `os.environ` / `os.getenv`.
- **Efeitos colaterais:** escrita em banco (ORM/SQL bruto), filesystem, chamadas HTTP externas, filas, estado global ou `st.session_state` (Streamlit).
- **Riscos típicos do legado:** `except Exception:` silenciando falhas, ordem implícita de inicialização, caminhos relativos dependentes de CWD, acoplamento entre regra de negócio e camada web.

### Stack Web (HTML, CSS, JS/TS, React, Next.js, Vue, Vite, Express)
- **Contratos de interface e fluxo:** páginas/rotas, eventos de formulário, chamadas `fetch`/`axios`, contratos JSON consumidos do backend, chaves em `localStorage`/`sessionStorage`/cookies.
- **Estado e renderização:** estado global (Context/Redux/Pinia/Zustand), manipulação direta de DOM (`document.querySelector`, listeners inline), dependência de seletores CSS/IDs para comportamento JS.
- **Riscos típicos do legado:** lógica de negócio duplicada no cliente, scripts globais carregados por ordem em `<script>` no HTML, ausência de tipagem ou validação de payload.

---

## 3. Templates de Artefatos para Handoff (`sdd-pipeline`)

### 3.1 `docs/spec.md` (Brownfield)

```markdown
# Especificação do Sistema — <Nome do Projeto>

## 1. Visão Geral e Mapa de Escopo
- **Stack detectada:** <Python X.Y / FastAPI / HTML+CSS+JS / React+Vite ...>
- **Modo de onboarding:** `completo` ou `incremental (Strangler Fig)`
- **Escopo ativo nesta fase:** <módulo/fluxo especificado agora>
- **Fora do escopo atual (mapeado apenas em alto nível):** <outros módulos>

## 2. Arquitetura e Fluxos Principais
- **Entrypoints:** `<caminho:linha>`
- **Fluxo ponta a ponta:** entrada -> processamento -> persistência/renderização

## 3. Contratos Extraídos (Comportamento Atual)

### 3.1 <Nome do Módulo ou Fluxo>
- **[ALTA]** `<Regra objetiva observada>` — Evidência: `src/modulo.py:15-40` | Teste: `tests/test_modulo.py:10`
- **[MEDIA]** `<Regra observada sem teste>` — Evidência: `web/app.js:88-112`
- **[BAIXA]** `<Comportamento ambíguo ou potencial bug legado>` — Evidência: `src/modulo.py:72-85`

## 4. Lacunas e Ambiguidades
| ID | Módulo | Evidência | Pergunta / Risco | Status |
| :--- | :--- | :--- | :--- | :--- |
| LAC-01 | `<módulo>` | `src/modulo.py:72-85` | `<dúvida objetiva para o mantenedor>` | Aberta / Resolvida |
```

### 3.2 `AGENTS.md` (Constituição do Repositório Legado)

```markdown
# AGENTS.md — <Nome do Projeto>

## Stack e Arquitetura Real
- **Backend / Scripts:** <Python 3.x, gerenciador, framework>
- **Frontend / Web:** <HTML/CSS/JS/TS, bundler, framework>
- **Entrypoints:** `<lista objetiva>`

## Comandos Determinísticos Verificados (Ordem da Fase 5 `VERIFY`)
| Portão | Comando | Status Atual |
| :--- | :--- | :--- |
| Build / Sintaxe | `<comando real ou N/A>` | Passando (`exit 0`) / N/A |
| Tipos | `uv run mypy src tests` / `npx tsc --noEmit` | Passando / Pendente |
| Lint / Format | `uv run ruff check .` / `npm run lint` | Passando / Pendente |
| Testes / Cobertura | `uv run pytest` / `npm run test` | Passando (`exit 0`) / Quebrado (ver `docs/tasks.md`) |

- **Limiar de cobertura alvo (novas fatias SDD):** ≥ 80% na fatia implementada.

## Zonas Frágeis do Legado
- `<caminho>`: <motivo do risco — ex.: sem testes, estado global, lógica crítica>. **Regra:** não editar sem teste de caracterização aprovado.

## Regras Preventivas
- Seguir fatias verticais em `docs/tasks.md` usando a `sdd-pipeline`.
- Não alterar comportamento observado sem atualizar `docs/spec.md` e validar testes de caracterização.
```

### 3.3 `docs/tasks.md` (Backlog Inicial em Fatias Verticais)

Ordene sempre **estabilização antes de evolução**:

```markdown
# Plano de Fatias Verticais — <Nome do Projeto>

## Estabilização e Rede de Segurança
- [ ] Adicionar testes de caracterização para `<módulo crítico>` cobrindo itens `[MEDIA]` da spec
- [ ] Resolver lacuna `LAC-01` após confirmação de regra de negócio

## Evolução / Refatoração Guiada por Spec
- [ ] <Primeira melhoria ou nova funcionalidade em fatia atômica>
```

### 3.4 `docs/decisions.md` (Decisões Herdadas — Formato Canônico `sdd-pipeline`)

```markdown
# Histórico de Decisões — <Nome do Projeto>

### <YYYY-MM-DD> — Estratégia de Onboarding SDD
- **Contexto:** Projeto legado sem especificação executável prévia.
- **Decisão:** Adotar onboarding `<completo | incremental no módulo X>` preservando comportamento atual por testes de caracterização antes de refatorar.
- **Alternativas descartadas:** Reescrita direta sem testes de caracterização (risco de regressão silenciosa).
- **Consequência:** Módulos fora do escopo inicial permanecem congelados até terem fatia própria em `docs/tasks.md`.
```
