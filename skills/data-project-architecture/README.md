# Data Project Architecture

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **Data Project Architecture** define o padrão canônico de engenharia para projetos analíticos, pipelines de ingestão e repositórios de machine learning, combinando a arquitetura Medallion (`raw -> interim -> processed`), particionamento por contexto, topologia Cookiecutter Data Science (CCDS v2) adaptada ao `src/` layout, empacotamento unificado com Astral `uv`, higiene de ambiente volátil (`scratch/`) e práticas verificáveis de reprodutibilidade em relatórios e experimentos.

---

## Principais características

- **Hierarquia explícita de precedência:** prioriza as regras nucleares de arquitetura Medallion + `src/<package_name>/` + `uv` sobre os padrões genéricos do CCDS v2, e estes sobre diretrizes de comunicação científica adaptadas a `reports/`.
- **Segregação rigorosa do ciclo de vida de dados:** fluxo estritamente unidirecional `data/raw/` (Bronze imutável com manifesto SHA-256) -> `data/interim/` (Silver) -> `data/processed/` (Gold) + `data/external/`.
- **Modularização de pipelines via CLI:** toda lógica de coleta, normalização, atributos e modelagem vive em `src/<package_name>/` e é exposta em `[project.scripts]` no `pyproject.toml`, sem scripts soltos na raiz.
- **Reprodutibilidade e rastreabilidade:** cobre registro de experimentos (`EXPERIMENTS.md`), calibração honesta de métricas, figuras vetoriais/acessíveis em `reports/figures/` e governança de fontes e licenças em `references/`.
- **CLI determinística autocontida:** script em Python 3.10+ (somente biblioteca padrão) com subcomandos `scaffold`, `audit` e `manifest`.

---

## Estrutura da skill

```text
skills/data-project-architecture/
├── SKILL.md                                     # Especificacao operacional principal
├── README.md                                    # Visao geral, arquitetura e uso
├── evals.json                                   # Suite comportamental de avaliacao
├── references/
│   ├── ccds-v2-e-precedencia.md                 # Matriz de conflitos e integracao CCDS v2
│   ├── particionamento-e-linhagem.md            # Camadas Medallion, SHA-256 e migracao
│   └── reprodutibilidade-e-relatorios.md        # EXPERIMENTS.md, figuras, licencas e fontes
├── examples/
│   └── projeto-referencia-e-migracao.md         # pyproject.toml, config.py, .gitignore e migracao
└── scripts/
    ├── __init__.py
    └── data_arch_cli.py                         # CLI deterministica (scaffold, audit, manifest)
```

---

## Como usar

### Via agente ou LLM

Ative a skill ao iniciar, revisar ou refatorar projetos de dados e machine learning:

```text
Crie a estrutura inicial de um projeto de analise eleitoral seguindo data-project-architecture.
Audite este repositorio de ML contra Medallion e CCDS v2 e liste os erros bloqueantes.
Monte um plano de migracao para organizar nossos notebooks e scripts soltos em src/ com uv.
```

### Ferramenta determinística via CLI

O script [`scripts/data_arch_cli.py`](scripts/data_arch_cli.py) usa apenas a biblioteca padrão do Python 3.10+ e pode ser executado diretamente com `uv run` (substitua `<skill_dir>` pelo diretório onde a skill está instalada, como `~/.agents/skills/data-project-architecture` ou `skills/data-project-architecture` na raiz deste repositório):

```bash
# 1. Pre-visualizar scaffolding de um novo projeto
uv run python <skill_dir>/scripts/data_arch_cli.py scaffold \
  --name "meu-projeto-dados" \
  --output "./meu-projeto-dados" \
  --dry-run

# 2. Criar o projeto completo no layout canonico Medallion + src/ + uv
uv run python <skill_dir>/scripts/data_arch_cli.py scaffold \
  --name "meu-projeto-dados" \
  --description "Pipeline analitico Medallion" \
  --output "./meu-projeto-dados"

# 3. Auditar um repositorio existente (saida humana ou JSON)
uv run python <skill_dir>/scripts/data_arch_cli.py audit /caminho/do/repo
uv run python <skill_dir>/scripts/data_arch_cli.py audit /caminho/do/repo --json

# 4. Gerar e verificar manifesto SHA-256 da camada Bronze (data/raw/)
uv run python <skill_dir>/scripts/data_arch_cli.py manifest create \
  data/raw --output data/raw/manifest.sha256.json

uv run python <skill_dir>/scripts/data_arch_cli.py manifest verify \
  data/raw --manifest data/raw/manifest.sha256.json
```

### Códigos de saída da CLI

- `0`: operação concluída com sucesso (auditoria sem erros bloqueantes ou manifesto íntegro).
- `1`: violação bloqueante encontrada no `audit` ou divergência/arquivo ausente no `manifest verify`.
- `2`: erro de uso, argumentos inválidos ou caminho inexistente.

---

## Fontes de referência

- [Cookiecutter Data Science (v2)](https://cookiecutter-data-science.drivendata.org/)
- [DrivenData: Cookiecutter Data Science GitHub](https://github.com/drivendataorg/cookiecutter-data-science)
- [Astral uv Documentation](https://docs.astral.sh/uv/)
