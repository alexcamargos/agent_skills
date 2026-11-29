# Referência da Toolchain Astral e Receitas de Refatoração

## Sumário

- [Configuração canônica de `pyproject.toml`](#configuração-canônica-de-pyprojecttoml)
- [Migração de ferramentas legadas para a stack Astral](#migração-de-ferramentas-legadas-para-a-stack-astral)
- [Receitas de refatoração antes e depois](#receitas-de-refatoração-antes-e-depois)
- [Catálogo de regras do auditor AST (`PQA-001`..`PQA-008`)](#catálogo-de-regras-do-auditor-ast-pqa-001pqa-008)

---

## Configuração canônica de `pyproject.toml`

Use o bloco abaixo como linha de base para projetos Python 3.10+ gerenciados por `uv`:

```toml
[project]
name = "meu-pacote"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = []

[dependency-groups]
dev = [
    "mypy>=1.11.0",
    "pytest>=8.3.0",
    "pytest-cov>=5.0.0",
    "pytest-mock>=3.14.0",
    "ruff>=0.8.0",
]

[tool.ruff]
line-length = 88
target-version = "py310"

[tool.ruff.lint]
select = ["E", "F", "I", "D", "W", "UP", "B014", "BLE001"]
ignore = ["D203", "D213"]

[tool.ruff.lint.pydocstyle]
convention = "google"

[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
check_untyped_defs = true

[tool.pytest.ini_options]
minversion = "8.0"
addopts = "-ra -q"
testpaths = ["tests"]
pythonpath = ["src"]
```

Notas operacionais:
- `BLE001` bloqueia `except Exception:` e `except BaseException:`.
- `B014` bloqueia exceções redundantes ou duplicadas em uma mesma cláusula `except (OSError, FileNotFoundError):`.
- `D` com `convention = "google"` valida presença e formato das Google Style Docstrings (`D203` e `D213` são ignoradas por conflito direto com `D211` e `D212`).
- `I` ordena e separa imports em stdlib, terceiros e módulos locais.
- `UP` (pyupgrade) sinaliza tipagem legada (`Optional`, `Union`, `List`, `Dict`) e construções anteriores ao Python 3.10.

---

## Migração de ferramentas legadas para a stack Astral

| Responsabilidade | Legado (sinalizar e remover) | Padrão Astral / Projeto |
| :--- | :--- | :--- |
| Gestão de ambiente e dependências | `pip install`, `venv`, `requirements.txt` | `uv sync`, `uv add`, `pyproject.toml`, `uv.lock` |
| Lint estático e imports | `flake8`, `isort`, `pydocstyle` | `uv run ruff check .` |
| Formatação de código | `black`, `autopep8` | `uv run ruff format --check .` / `uv run ruff format .` |
| Checagem estática de tipos | Ausente ou execução global fora do venv | `uv run mypy src tests` (ou `uv run ty check`) |
| Testes e mocks | `unittest`, `unittest.TestCase`, `unittest.mock` | `uv run pytest --cov` + fixture `mocker` (`pytest-mock`) |

---

## Receitas de refatoração antes e depois

### 1. Exceções amplas e blocos silenciados

**Antes (reprovado por `BLE001`, `PQA-003` e `PQA-004`):**

```python
def load_config(path: Path) -> dict[str, str]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}
```

**Depois (exceções específicas, log contextual e propagação explícita):**

```python
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class ConfigLoadError(RuntimeError):
    """Falha ao ler ou decodificar arquivo de configuracao."""


def load_config(path: Path) -> dict[str, str]:
    """Carrega configuracao JSON a partir do caminho informado.

    Args:
        path: Caminho do arquivo JSON de configuracao.

    Returns:
        Dicionario com pares chave-valor carregados.

    Raises:
        ConfigLoadError: Se o arquivo nao existir ou contiver JSON invalido.
    """
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, json.JSONDecodeError) as err:
        logger.exception("Falha ao carregar configuracao em %s", path)
        raise ConfigLoadError(f"Configuracao invalida em {path}: {err}") from err
    return data
```

### 2. Google Style Docstrings sem seções vazias nem `None.`

**Antes (reprovado por `PQA-006`):**

```python
def reset_cache(cache: dict[str, str]) -> None:
    """Limpa o cache em memoria.

    Args:
        cache: Mapa de entradas em memoria.

    Returns:
        None.

    Raises:
        None.
    """
    cache.clear()
```

**Depois (apenas seções aplicáveis):**

```python
def reset_cache(cache: dict[str, str]) -> None:
    """Limpa o cache em memoria.

    Args:
        cache: Mapa de entradas em memoria.
    """
    cache.clear()
```

### 3. Tipagem moderna Python 3.10+ e `dataclasses`

**Antes (reprovado por `PQA-007` e `UP`):**

```python
from typing import Dict, List, Optional


def filter_active(items: List[Dict[str, str]], tag: Optional[str] = None) -> List[str]:
    ...
```

**Depois:**

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Item:
    """Registro imutavel de item auditado."""

    name: str
    tag: str
    active: bool = True


def filter_active(items: list[Item], tag: str | None = None) -> list[str]:
    """Retorna nomes dos itens ativos filtrados opcionalmente por tag.

    Args:
        items: Colecao de itens cadastrados.
        tag: Tag opcional para filtragem exata.

    Returns:
        Lista com os nomes dos itens selecionados.
    """
    return [
        item.name
        for item in items
        if item.active and (tag is None or item.tag == tag)
    ]
```

### 4. Migração de `unittest` para `pytest` e `pytest-mock`

**Antes (reprovado por `PQA-005`):**

```python
import unittest
from unittest.mock import patch


class TestFetcher(unittest.TestCase):
    @patch("app.client.fetch_remote", return_value={"ok": True})
    def test_sync(self, mock_fetch):
        self.assertTrue(run_sync())
        mock_fetch.assert_called_once()
```

**Depois:**

```python
from pytest_mock import MockerFixture


def test_sync(mocker: MockerFixture) -> None:
    """Garante que run_sync delega a leitura para fetch_remote."""
    mock_fetch = mocker.patch(
        "app.client.fetch_remote",
        return_value={"ok": True},
    )
    assert run_sync() is True
    mock_fetch.assert_called_once()
```

---

## Catálogo de regras do auditor AST (`PQA-001`..`PQA-008`)

| Código | Severidade | O que detecta |
| :--- | :--- | :--- |
| `PQA-001` | Alta | Ausência de `pyproject.toml`, `BLE001`, `B014` ou `pydocstyle.convention = "google"` no Ruff. |
| `PQA-002` | Média | Artefatos de toolchain legada (`.flake8`, `.isort.cfg`, `requirements.txt` sem `pyproject.toml`). |
| `PQA-003` | Crítica | Cláusula `except:`, `except Exception` ou `except BaseException`. |
| `PQA-004` | Crítica | Bloco `except` silenciado com apenas `pass` ou `...` sem log nem repropagação. |
| `PQA-005` | Alta | Uso de `unittest`, `unittest.TestCase` ou `unittest.mock` em vez de `pytest` + `pytest-mock`. |
| `PQA-006` | Média | Seção vazia (`Args:`, `Returns:`, `Raises:`) ou placeholder `None.` em Google Style Docstring. |
| `PQA-007` | Baixa | Imports legados de `typing` (`Optional`, `Union`, `List`, `Dict`, `Tuple`, `Set`, `FrozenSet`). |
| `PQA-008` | Crítica | Erro de sintaxe Python que impede análise AST do arquivo. |
