# Agent Skills

Catálogo curado de skills para LLMs e agentes autônomos, acompanhado de ferramental próprio para validação de contrato, testes de integração entre skills e auditoria de segurança.

As skills são agnósticas de modelo ou harness e cobrem engenharia de software, arquitetura de dados e ML, escrita técnica e acadêmica em português do Brasil, raciocínio analítico, verificação factual e interface web.

## Catálogo de Skills

A organização por área abaixo existe apenas para consulta. Em disco, o repositório adota estritamente uma topologia plana (`skills/<nome-da-skill>/`).

### Engenharia de Software e Entrega

| Skill | Escopo | Scripts |
| :--- | :--- | :---: |
| [`api-impl-modularization`](./skills/api-impl-modularization/SKILL.md) | Separação física `api/` vs. `impl/`, Composition Root e validação estática de fronteiras em CI (`import-linter`, `tach`, etc.). | Sim |
| [`git-commit-flow`](./skills/git-commit-flow/SKILL.md) | Inspeção de diff, higiene de staging, agrupamento atômico e Conventional Commits v1.0.0 em português do Brasil. | Não |
| [`python-performance-optimization`](./skills/python-performance-optimization/SKILL.md) | Profiling e otimização de CPU, memória, I/O e banco em Python 3.10+ (`cProfile`, `tracemalloc`, `py-spy`, `pytest-benchmark`) sob `uv`. | Sim |
| [`python-quality-audit`](./skills/python-quality-audit/SKILL.md) | Auditoria e refatoração Python 3.10+ com `uv`, Ruff (`BLE001`, `B014`), tipagem estática e `pytest`/`pytest-mock`. | Sim |
| [`sdd-onboarding`](./skills/sdd-onboarding/SKILL.md) | Engenharia reversa segura e onboarding de projetos legados (Python e stack Web) para SDD com rastreabilidade, caracterização e handoff. | Sim |
| [`sdd-pipeline`](./skills/sdd-pipeline/SKILL.md) | Desenvolvimento orientado por especificações (Plan, Test, Implement, Review, Verify, Remember, Improve) com TDD estrito. | Sim |

### Dados e Machine Learning

| Skill | Escopo | Scripts |
| :--- | :--- | :---: |
| [`data-project-architecture`](./skills/data-project-architecture/SKILL.md) | Arquitetura Medallion (`raw -> interim -> processed`), topologia CCDS v2 com `src/`, empacotamento `uv` e reprodutibilidade. | Sim |
| [`ml-modeling-lifecycle`](./skills/ml-modeling-lifecycle/SKILL.md) | Contratos de dados, EDA direcionada a hipótese, prevenção de target leakage, pipelines, calibração e promoção de modelos. | Não |

### Escrita Técnica e Acadêmica

| Skill | Escopo | Scripts |
| :--- | :--- | :---: |
| [`asd-ste100-ptbr`](./skills/asd-ste100-ptbr/SKILL.md) | Português Técnico Simplificado inspirado na norma ASD-STE100 para respostas diretas e documentação sem ambiguidade. | Sim |
| [`fluxo-editorial`](./skills/fluxo-editorial/SKILL.md) | Orquestração de voz autoral, roteamento de canal ideal, adaptação formal (blog, LinkedIn, comentário estratégico e e-mail executivo), derivação multi-canal e refinamento via `humanizer`. | Sim |
| [`humanizer`](./skills/humanizer/SKILL.md) | Reescrita de textos gerados por IA em prosa natural, preservando fatos e métricas. | Não |
| [`scientific-writing`](./skills/scientific-writing/SKILL.md) | Redação e revisão técnico-científica (TCC, dissertação, tese e artigo) com rigor metodológico e fidelidade às fontes. | Sim |

### Raciocínio, Pesquisa e Deliberação

| Skill | Escopo | Scripts |
| :--- | :--- | :---: |
| [`analytical-reasoning-framework`](./skills/analytical-reasoning-framework/SKILL.md) | Decomposição MECE, método ACH, escada de causalidade de Pearl, vieses estatísticos e Princípio da Pirâmide. | Sim |
| [`conselho`](./skills/conselho/SKILL.md) | Deliberação entre três modelos de provedores distintos (Claude, GPT e Gemini) com revisão anônima e síntese final. | Não |
| [`fact-check`](./skills/fact-check/SKILL.md) | Verificação factual com leitura lateral, critérios CRAAP, ledger de evidências e auditoria adversarial. | Sim |
| [`grill-me`](./skills/grill-me/SKILL.md) | Entrevista estruturada em árvore de decisões para estressar planos, premissas e especificações. | Não |
| [`youtube-study`](./skills/youtube-study/SKILL.md) | Busca, validação e ranqueamento de aulas no YouTube com timestamps verificados e download local opcional. | Sim |

### Interface Web

| Skill | Escopo | Scripts |
| :--- | :--- | :---: |
| [`web-ui-craft`](./skills/web-ui-craft/SKILL.md) | Direção estética, tokens CSS, hierarquia visual, exportação limpa em PDF e auditoria priorizada de UI/UX. | Não |

## Topologia e Contrato de uma Skill

O repositório exige arquitetura plana em `skills/`, sem subpastas temáticas:

```text
skills/
├── analytical-reasoning-framework/
│   ├── SKILL.md            # obrigatório: frontmatter YAML + instruções (até 500 linhas)
│   ├── README.md           # documentação da skill e selo de auditoria
│   ├── evals.json          # obrigatório: mínimo de 3 casos positivos e 1 negativo
│   ├── references/         # (opcional) guias técnicos e checklists
│   └── scripts/            # (opcional) scripts e CLIs determinísticos
├── data-project-architecture/
│   ├── SKILL.md
│   ├── README.md
│   ├── evals.json
│   ├── examples/           # (opcional) exemplos concretos de uso
│   ├── references/
│   └── scripts/
└── git-commit-flow/
    ├── SKILL.md
    ├── README.md
    ├── evals.json
    └── references/
```

Requisitos verificados automaticamente:

- **Frontmatter canônico:** todo `SKILL.md` inicia com bloco YAML contendo `name` (igual ao nome do diretório, padrão `^[a-z0-9-]+$`, sem palavras reservadas de fornecedor) e `description`.
- **Limite de corpo e portabilidade:** o corpo de `SKILL.md` deve ter no máximo 500 linhas; links `file:///` e caminhos com barra invertida (`\`) são rejeitados.
- **Avaliações comportamentais:** cada skill inclui `evals.json` com ao menos 3 casos positivos (`should_trigger: true`) e 1 caso negativo (`should_trigger: false`).
- **Contratos cross-skill:** fronteiras bilaterais e artefatos compartilhados entre skills complementares são validados em [`tests/test_cross_skill_integration.py`](./tests/test_cross_skill_integration.py).

Para o modelo base de criação, consulte [`docs/SKILL_TEMPLATE.md`](./docs/SKILL_TEMPLATE.md). Critérios de aceite e decisões de escopo estão documentados em [`SCOPE.md`](./SCOPE.md).

## Ferramental, CLI e Validação

O pacote `agent-skills` em [`src/agent_skills/`](./src/agent_skills/) fornece a CLI `agent-skills` com dois subcomandos explícitos, gerenciados com Astral `uv`:

```bash
# Instalar dependências (incluindo dev)
uv sync --all-extras

# Validar estrutura plana, frontmatter, portabilidade e evals.json
uv run agent-skills validate

# Auditar segurança localmente e atualizar selos nos READMEs das skills
uv run agent-skills audit --mode local

# Auditar uma skill específica sem alterar seu README
uv run agent-skills audit --skill data-project-architecture --no-readme-update

# Executar linter e suíte completa de testes
uv run ruff check .
uv run pytest
```

No CI ([`.github/workflows/skill-audit.yml`](./.github/workflows/skill-audit.yml)), o pipeline executa `ruff`, `pytest`, `agent-skills validate` e `agent-skills audit --mode local` (auditoria estática local e emissão de selos nos READMEs). Os modos `--mode remote` e `--mode both` via Gen Agent Trust Hub destinam-se apenas a skills publicadas no ClawHub.
