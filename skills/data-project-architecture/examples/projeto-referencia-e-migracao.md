# Projeto de Referência e Plano de Migração

## Sumário

- [Configuração Canônica em pyproject.toml](#configuração-canônica-em-pyprojecttoml)
- [Definição Centralizada de Caminhos em config.py](#definição-centralizada-de-caminhos-em-configpy)
- [Modelo de .gitignore para Projetos de Dados](#modelo-de-gitignore-para-projetos-de-dados)
- [Exemplo de Migração de Repositório Legado](#exemplo-de-migração-de-repositório-legado)

---

## Configuração Canônica em `pyproject.toml`

Exemplo mínimo de configuração unificada com `src/` layout, Astral `uv`, Ruff com checagem estrita de exceções e `pytest`:

```toml
[project]
name = "eleicoes-analytics"
version = "0.1.0"
description = "Pipeline analitico Medallion para dados eleitorais"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
    "polars>=1.0.0",
    "duckdb>=1.1.0",
    "python-dotenv>=1.0.1",
]

[dependency-groups]
dev = [
    "mypy>=1.11.0",
    "pytest>=8.3.0",
    "pytest-cov>=5.0.0",
    "pytest-mock>=3.14.0",
    "ruff>=0.6.0",
]

[project.scripts]
eleicoes = "eleicoes_analytics.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/eleicoes_analytics"]

[tool.ruff]
line-length = 88
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "D", "W", "UP", "BLE001", "B014"]
ignore = ["D203", "D213"]

[tool.ruff.lint.pydocstyle]
convention = "google"

[tool.mypy]
python_version = "3.11"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true

[tool.pytest.ini_options]
minversion = "8.0"
addopts = "-ra -q"
testpaths = ["tests"]
pythonpath = ["src"]
```

---

## Definição Centralizada de Caminhos em `config.py`

Todos os módulos importam diretórios a partir de `src/<package_name>/config.py`, sem caminhos absolutos de máquina local nem manipulações de `sys.path`:

```python
"""Caminhos e constantes centrais do projeto."""

from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJ_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
INTERIM_DATA_DIR = DATA_DIR / "interim"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
EXTERNAL_DATA_DIR = DATA_DIR / "external"

MODELS_DIR = PROJ_ROOT / "models"
REPORTS_DIR = PROJ_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
REFERENCES_DIR = PROJ_ROOT / "references"

DEFAULT_RANDOM_SEED = 42


def raw_partition_dir(source: str, vintage: str) -> Path:
    """Retorna o diretorio particionado na camada Bronze.

    Args:
        source: Identificador da fonte primaria (ex.: 'tse', 'ibge').
        vintage: Safra, ano ou recorte temporal (ex.: '2026_1t').

    Returns:
        Caminho fisico do diretorio de entrada bruta particionado.
    """
    return RAW_DATA_DIR / source / vintage
```

---

## Modelo de `.gitignore` para Projetos de Dados

```gitignore
# Camadas de dados (imutaveis e reproduziveis)
data/

# Ambiente volatil descartavel
scratch/

# Segredos e configuracoes locais
.env
.env.*
!.env.example

# Artefatos binarios pesados de dados e modelos
*.parquet
*.duckdb
*.duckdb.wal
*.feather
*.arrow
*.npy
*.npz
*.pkl
*.joblib
*.pt
*.pth
*.ckpt
*.onnx
*.zip
*.tar.gz

# Ambientes virtuais e caches
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.mypy_cache/
.ipynb_checkpoints/
```

---

## Exemplo de Migração de Repositório Legado

### Estado anterior (antipadrões típicos)

```text
projeto-legado/
├── baixar_dados.py            # Script solto na raiz com caminho C:/Users/dev/...
├── limpar_e_treinar.py        # Mistura ingestao, features e treino no mesmo arquivo
├── dados_finais.csv           # Dado versionado na raiz sem safra nem linhagem
├── Untitled.ipynb             # Notebook com sys.path.append("..") e codigo duplicado
├── requirements.txt           # Sem lockfile nem empacotamento
└── .env                       # Credenciais expostas no repositorio
```

### Mapa de migração proposto (antes de executar `git mv`)

| Origem | Destino Canônico | Ação |
| :--- | :--- | :--- |
| `baixar_dados.py` | `src/meu_projeto/ingestion/download.py` | Converter em função pura + subcomando CLI `meu-projeto ingest` e remover caminhos absolutos |
| `limpar_e_treinar.py` | `src/meu_projeto/features/build.py` e `src/meu_projeto/models/train.py` | Separar camadas Silver/Gold do treino e ler caminhos via `config.py` |
| `dados_finais.csv` | `data/raw/<fonte>/<ano>/...` (se bruto) ou removido do Git e recriado em `data/processed/` | Retirar do versionamento (`git rm --cached`), adicionar `data/` ao `.gitignore` e gerar manifesto SHA-256 |
| `Untitled.ipynb` | `notebooks/1.0-eda-inicial.ipynb` | Remover `sys.path.append`, importar do pacote e mover funções reutilizadas para `src/` |
| `requirements.txt` | `pyproject.toml` + `uv.lock` | Migrar dependências com `uv init` / `uv add` e remover `requirements.txt` redundante |
| `.env` | `.env` (ignorado) + `.env.example` (versionado) | Remover do histórico/índice, rotacionar credenciais expostas e documentar apenas os nomes das chaves em `.env.example` |
