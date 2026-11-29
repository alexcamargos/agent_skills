# API vs. Impl Modularization

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **API vs. Impl Modularization** aplica separação física estrita entre contratos de API e implementações concretas, concentra o wiring de dependências em um Composition Root único e configura validação automática de fronteiras de importação em CI/CD.

---

## Principais características

- **Isolamento físico entre contrato e implementação:** separa `api/` (`Protocol`, ABCs, interfaces e tipos de domínio) de `impl/` (adapters concretos, persistência e serviços).
- **Fronteiras não transitivas:** proíbe `api -> impl` (`MOD-001`), `api -> api` (`MOD-002`), `impl -> impl` (`MOD-003`) e acesso a `impl/` fora do Composition Root (`MOD-004`).
- **Composition Root exclusivo:** centraliza instanciação e injeção de dependências em `bootstrap.py` (ou módulo dedicado equivalente).
- **Enforcement automatizado em CI/CD:** cobre `import-linter` e `tach` em Python, `dependency-cruiser` e `eslint-plugin-boundaries` em JS/TS e `ArchUnit` na JVM.
- **CLI determinística autocontida:** script em Python 3.10+ (somente biblioteca padrão) com subcomandos `audit`, `scaffold` e `config`.

---

## Estrutura da skill

```text
skills/api-impl-modularization/
├── SKILL.md                                     # Especificacao operacional principal
├── README.md                                    # Visao geral, regras e uso
├── evals.json                                   # Suite comportamental de avaliacao
├── references/
│   ├── fronteiras-e-composition-root.md         # Regras de isolamento, DI e antipadroes
│   └── enforcement-ci-cd.md                     # Receitas de import-linter, tach, depcruise e ArchUnit
├── examples/
│   └── refatoracao-api-impl-python.md           # Exemplo antes/depois completo em Python
└── scripts/
    ├── __init__.py
    └── boundary_cli.py                          # CLI deterministica (audit, scaffold, config)
```

---

## Como usar

### Via agente ou LLM

Ative a skill ao desenhar, revisar ou refatorar pacotes, serviços backend ou pipelines multi-módulo:

```text
Estruture este servico Python com api/, impl/, bootstrap.py e import-linter no pyproject.toml.
Audite as fronteiras de importacao deste repositorio e elimine os acoplamentos impl -> impl.
Gere a configuracao de tach ou dependency-cruiser para bloquear violacoes no CI.
```

### Ferramenta determinística via CLI

O script [`scripts/boundary_cli.py`](scripts/boundary_cli.py) usa apenas a biblioteca padrão do Python 3.10+ e pode ser executado diretamente com `uv run` (substitua `<skill_dir>` pelo diretório onde a skill está instalada, como `~/.agents/skills/api-impl-modularization` ou `skills/api-impl-modularization` na raiz deste repositório):

```bash
# 1. Pre-visualizar scaffolding de um novo servico modular
uv run python <skill_dir>/scripts/boundary_cli.py scaffold \
  --name "billing-service" \
  --output "./billing-service" \
  --enforcer import-linter \
  --dry-run

# 2. Criar o projeto completo com api/, impl/, bootstrap.py e import-linter
uv run python <skill_dir>/scripts/boundary_cli.py scaffold \
  --name "billing-service" \
  --output "./billing-service" \
  --enforcer import-linter

# 3. Auditar fronteiras AST de um repositorio existente (saida humana ou JSON)
uv run python <skill_dir>/scripts/boundary_cli.py audit /caminho/do/repo
uv run python <skill_dir>/scripts/boundary_cli.py audit /caminho/do/repo --json

# 4. Gerar configuracao de enforcement para Python, JS/TS ou JVM
uv run python <skill_dir>/scripts/boundary_cli.py config \
  --tool tach --package billing_service
```

### Códigos de saída da CLI

- `0`: operação concluída com sucesso (auditoria sem erros bloqueantes).
- `1`: violação bloqueante (`MOD-001`..`MOD-004` ou erro de sintaxe) encontrada no `audit`.
- `2`: erro de uso, argumentos inválidos ou caminho inexistente.
