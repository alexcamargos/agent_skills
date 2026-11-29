---
name: api-impl-modularization
description: >-
  Enforces strict physical separation between API contracts and concrete
  implementations (API vs. Impl), Composition Root dependency wiring, and
  automated import-boundary checks in CI/CD (import-linter, tach,
  eslint-plugin-boundaries, dependency-cruiser, ArchUnit). Use when designing,
  scaffolding, auditing, or refactoring multi-module services, packages, or
  backend pipelines (separar API e implementacao, isolar modulos, criar
  Composition Root, configurar import-linter ou tach, quebrar acoplamento
  entre implementacoes).
---

# Strict Modularization Architecture (API vs. Impl)

Aplique este padrão ao arquitetar, criar, auditar ou refatorar serviços, bibliotecas internas e pipelines compostos por múltiplos módulos.

---

## 1. Regras Inegociáveis de Fronteira e Isolamento

1. **Separação física entre contrato e implementação:** separe explicitamente módulos de **API** (abstrações, `Protocol`, ABCs, interfaces, DTOs e tipos de contrato) de módulos de **Implementação** (`impl`, adapters concretos, persistência, clientes HTTP e infraestrutura).
2. **Isolamento de módulos de API (`api -> ∅`):** nenhum módulo em `api/` pode importar outro módulo de `api/` nem qualquer módulo de `impl/`. Cada contrato é autocontido e depende apenas da biblioteca padrão ou de tipos primitivos/estruturais do próprio módulo.
3. **Isolamento de módulos de implementação (`impl -> api`, nunca `impl -> impl`):** um módulo concreto em `impl/` não pode importar diretamente outro módulo concreto em `impl/`. Toda colaboração entre componentes concretos ocorre via contratos de `api/` recebidos por injeção de dependência, delegates ou factories.
4. **Composition Root exclusivo (`bootstrap.py` / `wiring.py` / `container.py` / `di.py`):** apenas o módulo dedicado de composição pode importar implementações concretas simultaneamente para instanciá-las e injetá-las nas dependências declaradas pelas APIs. `cli.py` e `main.py` atuam como entradas finas que chamam `bootstrap.py` (em projetos mínimos sem `bootstrap.py`, declare explicitamente `--composition-roots cli,main` na auditoria).
5. **Verificação estática no CI/CD:** toda base multi-módulo deve declarar regras automatizadas de fronteira de importação que falhem o build em caso de violação.

---

## 2. Topologia Canônica e Mapeamento de Artefatos

```text
<project_root>/
├── pyproject.toml                        # Contrato de dependencias + config import-linter / tach
├── src/<package_name>/
│   ├── __init__.py
│   ├── api/                              # Contratos isolados (sem imports entre APIs ou de impl/)
│   │   ├── __init__.py
│   │   ├── repository.py                 # Protocol / ABC + tipos de entrada e saida do dominio
│   │   ├── notifier.py                   # Protocol independente de repository.py
│   │   └── service.py                    # Contrato publico do caso de uso
│   ├── impl/                             # Implementacoes concretas (importam apenas api/ e stdlib/libs)
│   │   ├── __init__.py
│   │   ├── postgres_repository.py        # Implementa api.repository
│   │   ├── smtp_notifier.py              # Implementa api.notifier
│   │   └── order_service.py              # Recebe contratos de api/ no construtor (DI)
│   ├── bootstrap.py                      # Composition Root: unico ponto que conhece todos os impl/
│   └── cli.py                            # Ponto de entrada fino que chama bootstrap.py
└── tests/
    ├── test_order_service.py             # Testa impl usando fakes/stubs conformes aos Protocols
    └── test_architecture_boundaries.py   # Valida fronteiras localmente e no CI
```

| Artefato ou responsabilidade | Destino canônico | Imports internos permitidos |
| :--- | :--- | :--- |
| `Protocol`, `ABC`, interfaces, tipos e exceções de contrato | `src/<pkg>/api/<contrato>.py` | Apenas biblioteca padrão e tipos do próprio arquivo |
| Adapters concretos (DB, HTTP, filas, storage) | `src/<pkg>/impl/<adapter>.py` | Apenas `api/<contrato>` correspondente |
| Regras de negócio / orquestradores de caso de uso | `src/<pkg>/impl/<servico>.py` | Apenas contratos em `api/` injetados no construtor |
| Instanciação e conexão de implementações concretas | `src/<pkg>/bootstrap.py` (ou `wiring.py` / `di.py`) | `api/` e `impl/` (Composition Root) |
| Entrada CLI, ASGI/WSGI ou handler HTTP | `src/<pkg>/cli.py` ou `main.py` | Apenas `bootstrap` e contratos de `api/` |
| Configuração estática de fronteiras | `pyproject.toml`, `tach.toml`, `.dependency-cruiser.cjs` ou testes `ArchUnit` | Executada no CI/CD como gate bloqueante |

---

## 3. Workflow Operacional

```mermaid
flowchart LR
    A["Entrada: Novo Modulo, Auditoria ou Refatoracao"] --> B["1. Classificar Cenario"]
    B --> C["2. Executar boundary_cli.py ou Mapear Fronteiras"]
    C --> D["3. Isolar api/, impl/ e Composition Root"]
    D --> E["4. Configurar Gate Estatico em CI/CD"]
    E --> F["5. Validar com boundary_cli audit e Testes"]
```

### Cenário A: Estruturar serviço ou pacote multi-módulo (Scaffolding)

> **Resolução de caminho da CLI:** nos comandos abaixo, resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado (ex.: `~/.agents/skills/api-impl-modularization`), sem depender do diretório de trabalho atual (CWD) do projeto alvo.

1. Confirme o escopo: aplique o padrão a serviços, pacotes internos e pipelines multi-módulo; não fraccione scripts descartáveis em `scratch/` ou utilitários de arquivo único.
2. Gere a estrutura inicial via CLI determinística da skill:
   ```bash
   uv run python <skill_dir>/scripts/boundary_cli.py scaffold \
     --name "billing-service" \
     --output "./billing-service" \
     --enforcer import-linter
   ```
   Use `--dry-run` antes quando quiser pré-visualizar os arquivos que serão gerados.
3. Implemente cada contrato de forma autocontida em `api/` e injete dependências nos construtores de `impl/`.
4. Conecte tudo em `bootstrap.py` e valide com `boundary_cli.py audit` e `uv run pytest`.

### Cenário B: Auditar fronteiras de um repositório existente

1. Execute o auditor AST determinístico sobre o diretório alvo:
   ```bash
   uv run python <skill_dir>/scripts/boundary_cli.py audit /caminho/do/repo
   uv run python <skill_dir>/scripts/boundary_cli.py audit /caminho/do/repo --json
   ```
2. Classifique os achados por regra:
   - **`MOD-001` (`error`):** módulo em `api/` importa módulo em `impl/`.
   - **`MOD-002` (`error`):** módulo em `api/` importa outro módulo em `api/`.
   - **`MOD-003` (`error`):** módulo em `impl/` importa diretamente outro módulo em `impl/`.
   - **`MOD-004` (`error`):** módulo fora do Composition Root importa implementações concretas de `impl/` diretamente.
   - **`MOD-005` (`warning`):** ausência de configuração de enforcement estático (`import-linter`, `tach`, `dependency-cruiser`, `eslint-plugin-boundaries` ou `ArchUnit`).
   - **`MOD-006` (`warning`):** ausência de Composition Root dedicado (`bootstrap.py`, `wiring.py`, `container.py`, `di.py` ou `composition_root.py`) quando existem módulos em `impl/`. Use `--composition-roots` para autorizar explicitamente `cli.py`/`main.py` em projetos mínimos.
3. Priorize todas as violações `error` antes de endurecer o gate no CI.

### Cenário C: Refatorar acoplamento existente (`impl -> impl` ou `api -> api`)

1. Rode `boundary_cli.py audit` para listar todas as arestas ilegais.
2. Para cada violação `impl A -> impl B`:
   - Extraia a superfície mínima necessária de `B` para um contrato em `api/<b_contract>.py`.
   - Faça `B` satisfazer o contrato (estruturalmente via `Protocol` ou herdando de `ABC`).
   - Altere `A` para receber o contrato via construtor, factory ou delegate — nunca instancie `B` dentro de `A`.
   - Mova a instanciação de `A(dep=B(...))` para `bootstrap.py`.
3. Para cada violação `api A -> api B`:
   - Substitua a referência cruzada por tipos primitivos/estruturais locais (ex.: `str`, `UUID`, `TypedDict`, `@dataclass` local ou `Protocol` próprio) para manter cada contrato independente.
4. Consulte o passo a passo detalhado em [`references/fronteiras-e-composition-root.md`](references/fronteiras-e-composition-root.md) e o exemplo completo em [`examples/refatoracao-api-impl-python.md`](examples/refatoracao-api-impl-python.md).

### Cenário D: Configurar enforcement automatizado em CI/CD

1. Gere o bloco pronto para a stack do projeto via CLI:
   ```bash
   # Python (import-linter ou tach)
   uv run python <skill_dir>/scripts/boundary_cli.py config \
     --tool import-linter --package billing_service

   uv run python <skill_dir>/scripts/boundary_cli.py config \
     --tool tach --package billing_service

   # JS/TS (dependency-cruiser ou eslint-boundaries) e JVM (archunit)
   uv run python <skill_dir>/scripts/boundary_cli.py config \
     --tool dependency-cruiser --package billing
   uv run python <skill_dir>/scripts/boundary_cli.py config \
     --tool archunit --package com.acme.billing
   ```
2. Inclua o comando de validação no workflow de CI para falhar o build em qualquer PR que quebre uma fronteira. Veja o guia completo de pipelines em [`references/enforcement-ci-cd.md`](references/enforcement-ci-cd.md).

---

## 4. Escopo e Limites

**Aplicar por padrão:** serviços backend, pacotes Python/TS/JVM com múltiplos módulos, bibliotecas internas, adapters de integração e pipelines de dados multi-módulo.

**Não fracionar artificialmente:** scripts descartáveis em `scratch/`, protótipos exploratórios em notebooks ou utilitários autocontidos de arquivo único.

**Relação com outras skills:** em projetos analíticos ou de ML, combine esta skill com `data-project-architecture` — a camada de diretórios Medallion/CCDS v2 organiza o repositório (`data/`, `src/<pkg>/`, `tests/`), enquanto `api-impl-modularization` governa as fronteiras internas entre `api/`, `impl/` e `bootstrap.py` dentro de `src/<pkg>/`.

---

## 5. Checklist de Validação

Antes de aprovar um desenho, PR ou refatoração, confirme:

- [ ] Nenhum arquivo em `api/` importa módulos de `impl/` ou outros módulos de `api/`.
- [ ] Nenhum arquivo em `impl/` importa diretamente outro módulo concreto de `impl/`.
- [ ] Toda instanciação e conexão entre componentes concretos ocorre apenas no Composition Root dedicado (`bootstrap.py`, `wiring.py`, `container.py`, `di.py` ou outro módulo declarado explicitamente via `--composition-roots`).
- [ ] Os testes unitários de `impl/` usam fakes/stubs conformes aos contratos de `api/` sem depender de outras implementações concretas.
- [ ] A ferramenta estática de fronteiras (`import-linter`, `tach`, `eslint-plugin-boundaries`, `dependency-cruiser` ou `ArchUnit`) está configurada e passa sem violações localmente e no CI.

---

## 6. Recursos de Apoio

- [`references/fronteiras-e-composition-root.md`](references/fronteiras-e-composition-root.md): regras detalhadas de isolamento, `Protocol` vs. `ABC`, factories/delegates, Composition Root e padrões de refatoração.
- [`references/enforcement-ci-cd.md`](references/enforcement-ci-cd.md): receitas prontas de `import-linter`, `tach`, `eslint-plugin-boundaries`, `dependency-cruiser`, `ArchUnit` e jobs de CI no GitHub Actions.
- [`examples/refatoracao-api-impl-python.md`](examples/refatoracao-api-impl-python.md): caso prático completo de migração de código acoplado para `api/` + `impl/` + `bootstrap.py` com `pyproject.toml` validado.
- [`scripts/boundary_cli.py`](scripts/boundary_cli.py): CLI determinística autocontida (Python 3.10+ stdlib) com subcomandos `audit`, `scaffold` e `config`.
