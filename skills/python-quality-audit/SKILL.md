---
name: python-quality-audit
description: >-
  Executes a structured quality audit and refactoring workflow for Python 3.10+
  projects using Astral's modern toolchain (uv, ruff, static typing) and pytest.
  Use when auditing code quality, configuring pyproject.toml with Ruff BLE001
  and B014, enforcing Google Style Docstrings, eliminating broad or silenced
  exception handlers, or migrating legacy pip/flake8/black/unittest setups to
  uv, ruff, mypy, pytest, and pytest-mock.
---

# Auditoria e Refatoração de Qualidade Python

Este roteiro executável padroniza a auditoria técnica e a refatoração de bases Python 3.10+ sobre a toolchain moderna da Astral (`uv`, `ruff` e checagem estática de tipos) combinada com `pytest` e `pytest-mock`. O foco é detectar desvios concretos com evidência de arquivo e linha, eliminar padrões legados (`pip`, `flake8`, `black`, `unittest`) e validar a correção por portões determinísticos.

---

## Quando Usar

- Auditar a qualidade de um repositório, pacote, serviço ou PR escrito em Python 3.10+.
- Migrar fluxos legados (`pip`, `requirements.txt`, `flake8`, `black`, `isort`, `unittest`) para `uv`, `ruff`, `mypy`, `pytest` e `pytest-mock`.
- Revisar e endurecer `pyproject.toml` para exigir `BLE001`, `B014` e docstrings Google no Ruff.
- Inspecionar e refatorar blocos `except:` / `except Exception` / `except BaseException`, falhas silenciadas (`pass`), docstrings incompletas ou com placeholders `None.` e testes acoplados a `unittest.TestCase` ou `unittest.mock`.

**Quando não usar:** dúvidas puramente conceituais sobre sintaxe Python, código em outras linguagens, profiling e otimização de CPU/memória/I/O em runtime (use `python-performance-optimization`) ou criação de arquitetura de diretórios de dados/fronteiras modulares sem auditoria de qualidade de código. Esta skill é a fonte canônica de qualidade Python/AST (`pyproject.toml`, Ruff, `mypy`, exceções e `pytest`); para fronteiras `api/` vs. `impl/`, combine com `api-impl-modularization`; para Medallion/CCDS v2, combine com `data-project-architecture`; para otimização de desempenho orientada a profiler, combine com `python-performance-optimization`.

---

## Metodologia Passo a Passo

> **Resolução de caminho da CLI:** nos comandos abaixo, resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado (ex.: `skills/python-quality-audit` ou `~/.agents/skills/python-quality-audit`), sem depender do diretório de trabalho atual (CWD) do projeto alvo.

### 1. Inventariar o ambiente e o `pyproject.toml`

1. Confirme a presença de `pyproject.toml` e `uv.lock`, além de `requires-python = ">=3.10"` (ou superior).
2. Verifique se existem artefatos legados que conflitam com a toolchain Astral (`.flake8`, `.isort.cfg`, seções `[flake8]` em `setup.cfg`, instalação via `pip install` em scripts/CI ou `requirements.txt` sem `pyproject.toml`).
3. Confira se `[tool.ruff.lint]` declara explicitamente `BLE001`, `B014`, `D`, `I`, `UP`, `E`, `F` e `W`, e se `[tool.ruff.lint.pydocstyle]` define `convention = "google"`.
4. Para gerar um bloco canônico de configuração pronto para `pyproject.toml`, execute:
   ```bash
   uv run python <skill_dir>/scripts/quality_audit_cli.py config --target-version py310
   ```

### 2. Executar a bateria determinística via `uv`

Execute todos os comandos exclusivamente via `uv run` (nunca `pip` ou executáveis globais sem isolamento) e registre o código de saída de cada etapa:

```bash
# 1. Lint estatico (PEP 8, imports, docstrings Google, BLE001, B014, pyupgrade)
uv run ruff check .

# 2. Verificacao de formatacao sem alterar arquivos
uv run ruff format --check .

# 3. Checagem estatica de tipos (ou Astral ty, se adotado no projeto)
uv run mypy src tests

# 4. Suite de testes e cobertura
uv run pytest --cov

# 5. Auditoria AST deterministica complementar da skill
uv run python <skill_dir>/scripts/quality_audit_cli.py audit . --json
```

Caso `mypy` ou `pytest-cov` não estejam instalados nas dependências de desenvolvimento do projeto auditado, registre a ausência como achado de configuração (`Alta`) em vez de omitir a verificação ou recorrer a `pip install`.

### 3. Auditar padrões Python 3.10+ e organização de módulos

1. **Tipagem moderna:** substitua construções legadas de `typing` (`Optional[T]`, `Union[A, B]`, `List`, `Dict`, `Tuple`, `Set`) por sintaxe nativa (`T | None`, `A | B`, `list[...]`, `dict[...]`, `tuple[...]`, `set[...]`) e protocolos de `collections.abc`.
2. **Estruturas de dados:** prefira `@dataclass` (ou modelos validados já adotados no projeto, como Pydantic) para registros tipados em vez de dicionários anônimos com chaves mágicas.
3. **Agrupamento de imports:** organize em três blocos ordenados e separados por linha em branco — biblioteca padrão, pacotes de terceiros e módulos locais — validados por Ruff `I`.
4. **Formatação e estilo:** mantenha conformidade estrita com PEP 8, f-strings no lugar de `%` ou `.format()` simples e comprimento de linha coerente com `[tool.ruff] line-length`.

### 4. Auditar Google Style Docstrings

1. Confirme presença de docstring no estilo Google em módulos, classes, métodos e funções.
2. Inclua `Args:`, `Returns:` e `Raises:` **somente** quando houver parâmetros relevantes, retorno distinto de `None` ou exceções explicitamente lançadas.
3. Elimine imediatamente seções vazias (`Args:` sem itens) e placeholders artificiais como `Returns: None.` ou `Raises: None.`.

### 5. Auditar tratamento de exceções

1. Detecte e remova todo `except:`, `except Exception` e `except BaseException` em código de produção e testes.
2. Capture apenas exceções específicas do domínio ou da biblioteca chamada (ex.: `ValueError`, `KeyError`, `OSError`, `TimeoutError`, `ValidationError`).
3. Elimine blocos silenciados (`pass` ou `...` dentro de `except`): toda captura deve registrar contexto com `logger.warning` / `logger.exception` quando recuperável ou repropagar preservando a causa original (`raise DomainError(...) from err`).
4. Garanta `BLE001` (blind-except) e `B014` (duplicate-handler-exception) ativos em `[tool.ruff.lint] select` no `pyproject.toml`.

### 6. Auditar testes com `pytest` e `pytest-mock`

1. Sinalize como achado bloqueante qualquer uso de `unittest`, `unittest.TestCase`, `unittest.mock`, `MagicMock` ou `@patch`.
2. Converta classes `TestCase` em funções `test_*` com `assert` nativo, `@pytest.mark.parametrize` e fixtures do `pytest` (`tmp_path`, `monkeypatch`, fixtures customizadas em `conftest.py`).
3. Substitua `unittest.mock.patch` / `Mock` pela fixture `mocker` do `pytest-mock` (`mocker.patch`, `mocker.spy`, `mocker.MagicMock`).
4. Confirme que mocks e dados sintéticos existem apenas em `tests/`, preservando integridade empírica em código de produção.

### 7. Consolidar plano de correção, refatorar e revalidar

1. Ordene os achados por severidade: **Crítica** (exceções amplas/silenciadas, erro de sintaxe, testes falhando) -> **Alta** (`unittest` proibido, ausência de `BLE001`/`B014`, erros de `mypy`) -> **Média** (docstrings vazias/`None.`, artefatos legados `flake8`/`pip`) -> **Baixa** (tipagem legada `Optional`/`List`, formatação).
2. Se o usuário solicitou apenas diagnóstico, entregue o relatório completo sem alterar arquivos.
3. Se o usuário solicitou auditoria com correção, aplique as refatorações em blocos atômicos: primeiro `pyproject.toml`, depois exceções/tipagem/testes e por fim `uv run ruff format .`.
4. Reexecute a bateria completa do Passo 2 e comprove código de saída `0` em todas as verificações antes de encerrar.

---

## Regras e Boas Praticas

- **Exclusividade `uv`:** nunca sugira `pip install`, `python -m pip`, `flake8` ou `black`; adote `uv sync`, `uv add --dev`, `uv run ruff check .` e `uv run ruff format --check .`.
- **Evidência verificável:** todo achado na tabela deve apontar `arquivo:linha` real e o código da regra (`BLE001`, `B014`, `D103`, `PQA-003`, `mypy`, etc.). Não invente falhas nem oculte comandos que falharam ou não foram executados.
- **Sem silenciamento de linter:** não adicione `# noqa: BLE001`, `# type: ignore` genérico ou `# pragma: no cover` para mascarar problemas reais; corrija a causa raiz.
- **Integridade de asserções:** ao migrar de `unittest` para `pytest`, preserve ou fortaleça o comportamento verificado sem afrouxar asserções.
- **Consulte exemplos completos:** padrões de `pyproject.toml` e receitas antes/depois estão documentados em [`references/astral-toolchain-and-refactoring.md`](references/astral-toolchain-and-refactoring.md).

---

## Formato de Saida

Entregue o resultado da auditoria nesta estrutura objetiva:

### 1. Resumo das Ferramentas Executadas

| Ferramenta | Comando | Status (Exit Code) | Resumo Objetivo |
| :--- | :--- | :--- | :--- |
| Ruff Lint | `uv run ruff check .` | `0` / `1` | Total de erros por regra (`BLE001`, `B014`, `D`, `I`, `UP`) |
| Ruff Format | `uv run ruff format --check .` | `0` / `1` | Arquivos fora do padrão de formatação |
| Tipagem Estática | `uv run mypy src tests` | `0` / `1` / `N/A` | Total de erros de tipo ou ausência da ferramenta |
| Testes e Cobertura | `uv run pytest --cov` | `0` / `1` | Passed/failed/skipped e cobertura percentual |
| Auditor AST | `uv run python <skill_dir>/scripts/quality_audit_cli.py audit . --json` | `0` / `1` | Contagem de achados `PQA-001`..`PQA-008` |

### 2. Achados por Severidade

| Severidade | Regra | Local (`arquivo:linha`) | Evidência / Diagnóstico | Correção Recomendada |
| :--- | :--- | :--- | :--- | :--- |
| Crítica | `PQA-003` / `BLE001` | `src/app/client.py:42` | `except Exception:` com `pass` silenciando falha de I/O | Capturar `OSError` / `TimeoutError`, registrar `logger.exception` e repropagar com `from err` |
| Alta | `PQA-005` | `tests/test_client.py:12` | Uso de `unittest.TestCase` e `unittest.mock.patch` | Reescrever como função `test_*` usando fixture `mocker` (`pytest-mock`) |
| Média | `PQA-006` | `src/app/parser.py:18` | Seção `Returns: None.` em docstring Google | Remover a seção `Returns:` da função sem retorno |
| Baixa | `PQA-007` / `UP007` | `src/app/models.py:9` | Uso de `Optional[str]` em Python 3.10+ | Substituir por `str | None` |

### 3. Plano de Correção

1. **Configuração (`pyproject.toml`):** comandos `uv add --dev` necessários e ajustes em `[tool.ruff.lint]` (`BLE001`, `B014`, `D` Google), `[tool.mypy]` e `[tool.pytest.ini_options]`.
2. **Correções Bloqueantes (Crítica e Alta):** lista priorizada por arquivo com as mudanças exatas de exceções, tipagem e migração `unittest -> pytest`.
3. **Higiene e Padronização (Média e Baixa):** ajuste de docstrings Google, imports, tipagem 3.10+ e formatação via `uv run ruff format .`.
4. **Revalidação:** comandos `uv run` finais exigidos para comprovar aprovação limpa.

---

## Recursos de Apoio

- [`references/astral-toolchain-and-refactoring.md`](references/astral-toolchain-and-refactoring.md): receita completa de `pyproject.toml`, tabela de migração da toolchain legada para Astral e exemplos antes/depois de refatoração.
- [`scripts/quality_audit_cli.py`](scripts/quality_audit_cli.py): CLI determinística em biblioteca padrão Python 3.10+ com subcomandos `audit` e `config`.
