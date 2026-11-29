# Enforcement Automatizado de Fronteiras em CI/CD

## Sumário

- [Estratégia de Gate no Pipeline](#estratégia-de-gate-no-pipeline)
- [Python com import-linter](#python-com-import-linter)
- [Python com tach](#python-com-tach)
- [JavaScript e TypeScript com dependency-cruiser](#javascript-e-typescript-com-dependency-cruiser)
- [JavaScript e TypeScript com eslint-plugin-boundaries](#javascript-e-typescript-com-eslint-plugin-boundaries)
- [Java e Kotlin com ArchUnit](#java-e-kotlin-com-archunit)
- [Integração no GitHub Actions](#integração-no-github-actions)

---

## Estratégia de Gate no Pipeline

Regras arquiteturais documentadas apenas em Markdown degradam sob pressão de entrega. O papel da ferramenta de enforcement é transformar cada regra de fronteira em erro de build local e em Pull Requests.

Toda configuração deve cobrir simultaneamente três garantias:

1. **API não importa Impl** (`api -x-> impl`).
2. **Módulos de API são independentes entre si** (`api.a -x-> api.b`).
3. **Módulos de Impl são independentes entre si** (`impl.x -x-> impl.y`) e não são importados fora do Composition Root.

---

## Python com import-linter

O `import-linter` lê a configuração diretamente de `pyproject.toml` e valida o grafo de imports com um único comando via `uv`.

### Instalação (dev dependency)

```bash
uv add --dev import-linter
```

### Configuração em `pyproject.toml`

```toml
[tool.importlinter]
root_package = "billing_service"
include_external_packages = false

[[tool.importlinter.contracts]]
name = "API nao pode importar implementacoes"
type = "forbidden"
source_modules = [
    "billing_service.api",
]
forbidden_modules = [
    "billing_service.impl",
]

[[tool.importlinter.contracts]]
name = "Modulos de API devem ser independentes entre si"
type = "independence"
modules = [
    "billing_service.api.repository",
    "billing_service.api.notifier",
    "billing_service.api.service",
]

[[tool.importlinter.contracts]]
name = "Modulos de Impl devem ser independentes entre si"
type = "independence"
modules = [
    "billing_service.impl.postgres_repository",
    "billing_service.impl.smtp_notifier",
    "billing_service.impl.order_service",
]

[[tool.importlinter.contracts]]
name = "Somente o Composition Root pode importar implementacoes"
type = "forbidden"
source_modules = [
    "billing_service.cli",
]
forbidden_modules = [
    "billing_service.impl",
]
```

### Execução

```bash
uv run lint-imports
```

> Ao adicionar um novo módulo em `api/` ou `impl/`, inclua-o na lista `modules` do contrato `independence` (ou complemente com `boundary_cli.py audit`, que descobre arquivos automaticamente sem precisar listar cada módulo manualmente).

---

## Python com tach

O `tach` é escrito em Rust, executa em milissegundos em monorepos grandes e permite declarar explicitamente `depends_on` por módulo em `tach.toml`.

### Instalação

```bash
uv add --dev tach
```

### Configuração em `tach.toml`

```toml
source_roots = ["src"]
exact = true

[[modules]]
path = "billing_service.api.repository"
depends_on = []

[[modules]]
path = "billing_service.api.notifier"
depends_on = []

[[modules]]
path = "billing_service.api.service"
depends_on = []

[[modules]]
path = "billing_service.impl.postgres_repository"
depends_on = [
    { path = "billing_service.api.repository" },
]

[[modules]]
path = "billing_service.impl.smtp_notifier"
depends_on = [
    { path = "billing_service.api.notifier" },
]

[[modules]]
path = "billing_service.impl.order_service"
depends_on = [
    { path = "billing_service.api.repository" },
    { path = "billing_service.api.notifier" },
    { path = "billing_service.api.service" },
]

[[modules]]
path = "billing_service.bootstrap"
depends_on = [
    { path = "billing_service.api.repository" },
    { path = "billing_service.api.notifier" },
    { path = "billing_service.api.service" },
    { path = "billing_service.impl.postgres_repository" },
    { path = "billing_service.impl.smtp_notifier" },
    { path = "billing_service.impl.order_service" },
]

[[modules]]
path = "billing_service.cli"
depends_on = [
    { path = "billing_service.bootstrap" },
    { path = "billing_service.api.service" },
]
```

### Execução

```bash
uv run tach check
```

---

## JavaScript e TypeScript com dependency-cruiser

O `dependency-cruiser` valida imports estáticos, relativos e path aliases em projetos Node.js/TypeScript.

### Arquivo `.dependency-cruiser.cjs`

```javascript
/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    {
      name: "api-no-impl-imports",
      severity: "error",
      from: { path: "^src/api/" },
      to: { path: "^src/impl/" },
    },
    {
      name: "api-no-cross-api-imports",
      severity: "error",
      from: { path: "^src/api/([^/]+)" },
      to: { path: "^src/api/", pathNot: "^src/api/$1" },
    },
    {
      name: "impl-no-cross-impl-imports",
      severity: "error",
      from: { path: "^src/impl/([^/]+)" },
      to: { path: "^src/impl/", pathNot: "^src/impl/$1" },
    },
    {
      name: "only-composition-root-imports-impl",
      severity: "error",
      from: { pathNot: "^src/((bootstrap|main|index)(\\.|/)|impl/)" },
      to: { path: "^src/impl/" },
    },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    tsPreCompilationDeps: true,
  },
};
```

### Execução

```bash
npx depcruise src --config .dependency-cruiser.cjs
```

---

## JavaScript e TypeScript com eslint-plugin-boundaries

Para times que preferem feedback em tempo real no editor junto ao ESLint:

```javascript
// eslint.config.mjs (trecho essencial)
import boundaries from "eslint-plugin-boundaries";

export default [
  {
    plugins: { boundaries },
    settings: {
      "boundaries/elements": [
        { type: "api", pattern: "src/api/*", capture: ["module"] },
        { type: "impl", pattern: "src/impl/*", capture: ["module"] },
        { type: "bootstrap", pattern: "src/bootstrap*" },
        { type: "entry", pattern: "src/{cli,main}*" },
      ],
    },
    rules: {
      "boundaries/element-types": [
        "error",
        {
          default: "disallow",
          rules: [
            { from: "api", allow: [] },
            { from: "impl", allow: ["api"] },
            { from: "bootstrap", allow: ["api", "impl"] },
            { from: "entry", allow: ["bootstrap", "api"] },
          ],
        },
      ],
    },
  },
];
```

---

## Java e Kotlin com ArchUnit

Em serviços JVM, execute as regras de arquitetura dentro da própria suíte JUnit 5:

```java
import com.tngtech.archunit.core.importer.ImportOption;
import com.tngtech.archunit.junit.AnalyzeClasses;
import com.tngtech.archunit.junit.ArchTest;
import com.tngtech.archunit.lang.ArchRule;

import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;
import static com.tngtech.archunit.library.dependencies.SlicesRuleDefinition.slices;

@AnalyzeClasses(
    packages = "com.acme.billing",
    importOptions = ImportOption.DoNotIncludeTests.class
)
class ModularizationArchitectureTest {

    @ArchTest
    static final ArchRule apiMustNotDependOnImpl =
        noClasses().that().resideInAPackage("..api..")
            .should().dependOnClassesThat().resideInAPackage("..impl..");

    @ArchTest
    static final ArchRule apiSlicesMustBeIndependent =
        slices().matching("com.acme.billing.api.(*)..")
            .should().notDependOnEachOther();

    @ArchTest
    static final ArchRule implSlicesMustBeIndependent =
        slices().matching("com.acme.billing.impl.(*)..")
            .should().notDependOnEachOther();

    @ArchTest
    static final ArchRule onlyBootstrapMayAccessImpl =
        noClasses().that()
            .resideOutsideOfPackages("..bootstrap..", "..impl..")
            .should().dependOnClassesThat().resideInAPackage("..impl..");
}
```

---

## Integração no GitHub Actions

Exemplo de job mínimo para projetos Python com `uv`, combinando `import-linter` (ou `tach`) com a auditoria automática de fronteiras:

```yaml
name: Architecture Boundaries

on:
  pull_request:
  push:
    branches: [main]

jobs:
  boundaries:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --all-extras
      - run: uv run ruff check .
      - run: uv run lint-imports
      - run: uv run pytest
```
