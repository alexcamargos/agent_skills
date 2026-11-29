# Python Quality Audit

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **Python Quality Audit** estabelece um roteiro executável de auditoria técnica e refatoração para projetos Python 3.10+, alinhado à toolchain moderna da Astral (`uv`, `ruff`, tipagem estática) e a testes exclusivos com `pytest` e `pytest-mock`.

---

## Principais Características

- **Toolchain Astral exclusiva:** opera via `uv` (`uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`, `uv run pytest --cov`), sinalizando ferramentas legadas (`pip`, `flake8`, `black`, `isort`).
- **Padrão Python 3.10+:** exige PEP 8, type hints modernos (`X | None`, `list[...]`, `dict[...]`), `dataclasses` e imports agrupados (stdlib, terceiros, locais).
- **Google Style Docstrings limpas:** valida cobertura em módulos, classes, métodos e funções, eliminando seções vazias e placeholders `None.`.
- **Exceções estritas:** detecta `except:`, `except Exception`, `except BaseException` e blocos silenciados (`pass`), exigindo `BLE001` e `B014` em `pyproject.toml`.
- **Testes somente em `pytest`:** identifica e guia a migração de qualquer `unittest`, `unittest.TestCase` ou `unittest.mock` para funções `pytest`, fixtures nativas e `mocker` (`pytest-mock`).
- **CLI determinística autocontida:** script em biblioteca padrão Python 3.10+ com subcomandos `audit` e `config`.

---

## Estrutura da Skill

```text
skills/python-quality-audit/
├── SKILL.md                                       # Roteiro executavel de auditoria e refatoracao
├── README.md                                      # Visao geral, escopo e comandos da CLI
├── evals.json                                     # Suite comportamental de avaliacao
├── references/
│   └── astral-toolchain-and-refactoring.md        # Receita pyproject.toml e exemplos antes/depois
└── scripts/
    ├── __init__.py
    └── quality_audit_cli.py                       # CLI AST deterministica (audit e config)
```

---

## Como Usar

### Via agente ou LLM

Acione a skill ao auditar ou refatorar código Python 3.10+ ou ao padronizar `pyproject.toml` e testes:

```text
Audite a qualidade deste repositorio Python com uv, ruff (BLE001 e B014), mypy e pytest --cov,
entregando tabela de achados por severidade e plano de correcao.
```

```text
Migre os testes de tests/test_sync.py de unittest.TestCase e unittest.mock para pytest com mocker
e elimine os blocos except Exception silenciados em src/sync/.
```

### Ferramenta determinística via CLI

O script [`scripts/quality_audit_cli.py`](scripts/quality_audit_cli.py) utiliza apenas a biblioteca padrão do Python 3.10+ e pode ser executado diretamente via `uv run` (substitua `<skill_dir>` pelo diretório onde a skill está instalada, como `skills/python-quality-audit` na raiz deste repositório):

```bash
# 1. Auditar um repositorio Python (saida tabular ou JSON)
uv run python <skill_dir>/scripts/quality_audit_cli.py audit /caminho/do/repo
uv run python <skill_dir>/scripts/quality_audit_cli.py audit /caminho/do/repo --json

# 2. Gerar bloco canonico de configuracao para pyproject.toml
uv run python <skill_dir>/scripts/quality_audit_cli.py config --target-version py310
```

### Códigos de saída da CLI

- `0`: auditoria aprovada (sem achados críticos ou altos) ou configuração emitida com sucesso.
- `1`: achados bloqueantes (`critical` ou `high`) detectados em `audit`.
- `2`: erro de uso, argumentos inválidos ou caminho inexistente.
