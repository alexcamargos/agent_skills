#!/usr/bin/env python3
"""CLI deterministica para scaffolding, auditoria e manifestos Medallion/CCDS v2.

Utiliza exclusivamente a biblioteca padrao do Python 3.10+.

Subcomandos:
    scaffold --name <nome> --output <dir> [--package <pkg>] [--dry-run] [--json]
    audit <repo_dir> [--json]
    manifest create <raw_dir> [--output <arquivo>] [--json]
    manifest verify <raw_dir> --manifest <arquivo> [--strict] [--json]

Codigos de saida:
    0: Sucesso (auditoria sem erros bloqueantes ou manifesto integro).
    1: Violacao bloqueante em `audit` ou divergencia em `manifest verify`.
    2: Erro de uso, argumentos invalidos ou caminho inexistente.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ALLOWED_ROOT_PY_FILES = frozenset({"conftest.py", "noxfile.py", "fabfile.py"})
GENERIC_DATA_STEMS = frozenset(
    {
        "data",
        "dados",
        "dataset",
        "base",
        "final",
        "output",
        "result",
        "results",
        "resultado",
        "resultados",
        "raw",
        "clean",
        "limpo",
        "temp",
        "tmp",
        "test",
        "teste",
    }
)
PRODUCTION_PATH_HINTS = ("api", "dashboard", "app", "serving", "web", "service")
NOTEBOOK_PREFIX_PATTERN = re.compile(r"^(?:\d+(?:\.\d+)?-|\d+_)")
ABSOLUTE_PATH_PATTERN = re.compile(
    r"""(?x)
    ['"](?:
        [A-Za-z]:[/\\](?:Users|Documents|Workspace|home|tmp)[/\\][^'"]+ |
        /(?:Users|home)/[A-Za-z0-9._-]+/[^'"]+
    )['"]
    """
)
SYS_PATH_PATTERN = re.compile(r"\bsys\.path\.(?:append|insert)\s*\(")
RAW_WRITE_PATTERN = re.compile(
    r"""(?xi)
    (?:
        open\([^)]*data[/\\]raw[^)]*['"][wax+][^'"]*['"] |
        (?:RAW_DATA_DIR|data[/\\]raw)[^\n]*\.(?:write_text|write_bytes|to_csv|to_parquet|write_parquet)
    )
    """
)
RAW_READ_REF_PATTERN = re.compile(r"(?:RAW_DATA_DIR|data[/\\]raw)", re.IGNORECASE)
UNITTEST_PATTERN = re.compile(
    r"(?:^\s*import\s+unittest\b|^\s*from\s+unittest\b)", re.MULTILINE
)
PACKAGE_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
REQUIRED_GITIGNORE_TOKENS = ("data/", "scratch/", ".env")


@dataclass(frozen=True)
class AuditFinding:
    """Apontamento individual gerado pelo auditor arquitetural.

    Attributes:
        rule_id: Codigo identificador da regra (ex.: 'ARCH-001').
        severity: Severidade do achado ('error' ou 'warning').
        message: Descricao objetiva da violacao encontrada.
        path: Caminho relativo do arquivo ou diretorio afetado.
    """

    rule_id: str
    severity: str
    message: str
    path: str = "."


@dataclass
class AuditReport:
    """Relatorio consolidado de auditoria de um repositorio de dados.

    Attributes:
        target: Caminho absoluto do repositorio auditado.
        approved: True quando nao ha achados com severidade 'error'.
        error_count: Quantidade de violacoes bloqueantes.
        warning_count: Quantidade de recomendacoes nao bloqueantes.
        findings: Lista ordenada de apontamentos detectados.
    """

    target: str
    approved: bool
    error_count: int
    warning_count: int
    findings: list[AuditFinding] = field(default_factory=list)


def normalize_package_name(project_name: str) -> str:
    """Converte um nome de projeto em identificador Python snake_case valido.

    Args:
        project_name: Nome legivel do projeto (ex.: 'analise-credito-2026').

    Returns:
        Identificador snake_case normalizado.

    Raises:
        ValueError: Se nao for possivel derivar um identificador valido.
    """
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", project_name.strip().lower()).strip("_")
    if cleaned and cleaned[0].isdigit():
        cleaned = f"pkg_{cleaned}"
    if not cleaned or not PACKAGE_NAME_PATTERN.match(cleaned):
        raise ValueError(
            f"Nao foi possivel derivar nome de pacote valido a partir de "
            f"'{project_name}'."
        )
    return cleaned


def _render_pyproject(
    project_slug: str,
    package_name: str,
    description: str,
    python_version: str,
) -> str:
    """Gera o conteudo canonico de `pyproject.toml` para uv e src/ layout.

    Args:
        project_slug: Nome distribuivel do projeto.
        package_name: Nome do pacote Python em `src/`.
        description: Descricao curta do projeto.
        python_version: Versao minima de Python (ex.: '3.11').

    Returns:
        Conteudo TOML formatado.
    """
    target_py = f"py{python_version.replace('.', '')}"
    cli_name = project_slug.replace("_", "-")
    safe_desc = description.replace('"', '\\"')
    return (
        "[project]\n"
        f'name = "{project_slug}"\n'
        'version = "0.1.0"\n'
        f'description = "{safe_desc}"\n'
        'readme = "README.md"\n'
        f'requires-python = ">={python_version}"\n'
        "dependencies = [\n"
        '    "python-dotenv>=1.0.1",\n'
        "]\n\n"
        "[dependency-groups]\n"
        "dev = [\n"
        '    "mypy>=1.11.0",\n'
        '    "pytest>=8.3.0",\n'
        '    "pytest-cov>=5.0.0",\n'
        '    "pytest-mock>=3.14.0",\n'
        '    "ruff>=0.6.0",\n'
        "]\n\n"
        "[project.scripts]\n"
        f'{cli_name} = "{package_name}.cli:main"\n\n'
        "[build-system]\n"
        'requires = ["hatchling"]\n'
        'build-backend = "hatchling.build"\n\n'
        "[tool.hatch.build.targets.wheel]\n"
        f'packages = ["src/{package_name}"]\n\n'
        "[tool.ruff]\n"
        "line-length = 88\n"
        f'target-version = "{target_py}"\n\n'
        "[tool.ruff.lint]\n"
        'select = ["E", "F", "I", "D", "W", "UP", "BLE001", "B014"]\n'
        'ignore = ["D203", "D213"]\n\n'
        "[tool.ruff.lint.pydocstyle]\n"
        'convention = "google"\n\n'
        "[tool.mypy]\n"
        f'python_version = "{python_version}"\n'
        "warn_return_any = true\n"
        "warn_unused_configs = true\n"
        "disallow_untyped_defs = true\n\n"
        "[tool.pytest.ini_options]\n"
        'minversion = "8.0"\n'
        'addopts = "-ra -q"\n'
        'testpaths = ["tests"]\n'
        'pythonpath = ["src"]\n'
    )


def _render_gitignore() -> str:
    """Retorna o conteudo padrao de `.gitignore` para projetos de dados.

    Returns:
        Conteudo de `.gitignore` cobrindo camadas de dados, scratch e segredos.
    """
    return (
        "# Camadas de dados (imutaveis e reproduziveis)\n"
        "data/\n\n"
        "# Ambiente volatil descartavel\n"
        "scratch/\n\n"
        "# Segredos e configuracoes locais\n"
        ".env\n"
        ".env.*\n"
        "!.env.example\n\n"
        "# Artefatos binarios pesados de dados e modelos\n"
        "*.parquet\n"
        "*.duckdb\n"
        "*.duckdb.wal\n"
        "*.feather\n"
        "*.arrow\n"
        "*.npy\n"
        "*.npz\n"
        "*.pkl\n"
        "*.joblib\n"
        "*.pt\n"
        "*.pth\n"
        "*.ckpt\n"
        "*.onnx\n"
        "*.zip\n"
        "*.tar.gz\n\n"
        "# Ambientes virtuais e caches\n"
        ".venv/\n"
        "__pycache__/\n"
        "*.py[cod]\n"
        ".pytest_cache/\n"
        ".ruff_cache/\n"
        ".mypy_cache/\n"
        ".ipynb_checkpoints/\n"
    )


def _render_config_py(package_name: str) -> str:
    """Gera o modulo `config.py` com caminhos centralizados.

    Args:
        package_name: Nome do pacote Python.

    Returns:
        Codigo-fonte de `config.py`.
    """
    return (
        f'"""Caminhos e constantes centrais do pacote {package_name}."""\n\n'
        "from pathlib import Path\n\n"
        "PROJ_ROOT = Path(__file__).resolve().parents[2]\n\n"
        'DATA_DIR = PROJ_ROOT / "data"\n'
        'RAW_DATA_DIR = DATA_DIR / "raw"\n'
        'INTERIM_DATA_DIR = DATA_DIR / "interim"\n'
        'PROCESSED_DATA_DIR = DATA_DIR / "processed"\n'
        'EXTERNAL_DATA_DIR = DATA_DIR / "external"\n\n'
        'MODELS_DIR = PROJ_ROOT / "models"\n'
        'REPORTS_DIR = PROJ_ROOT / "reports"\n'
        'FIGURES_DIR = REPORTS_DIR / "figures"\n'
        'REFERENCES_DIR = PROJ_ROOT / "references"\n\n'
        "DEFAULT_RANDOM_SEED = 42\n\n\n"
        "def raw_partition_dir(source: str, vintage: str) -> Path:\n"
        '    """Retorna o diretorio particionado por fonte e safra em Bronze.\n\n'
        "    Args:\n"
        "        source: Identificador da fonte primaria.\n"
        "        vintage: Ano, safra ou recorte temporal.\n\n"
        "    Returns:\n"
        "        Caminho do diretorio particionado em `data/raw/`.\n"
        '    """\n'
        "    return RAW_DATA_DIR / source / vintage\n"
    )


def _render_cli_py(package_name: str, cli_name: str) -> str:
    """Gera o ponto de entrada CLI fino do pacote.

    Args:
        package_name: Nome do pacote Python.
        cli_name: Nome do comando CLI exposto.

    Returns:
        Codigo-fonte de `cli.py`.
    """
    return (
        f'"""Interface de linha de comando do pacote {package_name}."""\n\n'
        "import argparse\n"
        "from collections.abc import Sequence\n\n"
        f"from {package_name}.config import (\n"
        "    INTERIM_DATA_DIR,\n"
        "    PROCESSED_DATA_DIR,\n"
        "    RAW_DATA_DIR,\n"
        ")\n\n\n"
        "def build_parser() -> argparse.ArgumentParser:\n"
        '    """Constroi o parser de comandos do pipeline.\n\n'
        "    Returns:\n"
        "        Instancia configurada de ArgumentParser.\n"
        '    """\n'
        "    parser = argparse.ArgumentParser(\n"
        f'        prog="{cli_name}",\n'
        '        description="Pipeline analitico Medallion.",\n'
        "    )\n"
        '    subparsers = parser.add_subparsers(dest="command", required=True)\n'
        '    subparsers.add_parser("info", help="Exibe caminhos Medallion ativos.")\n'
        "    return parser\n\n\n"
        "def main(argv: Sequence[str] | None = None) -> int:\n"
        '    """Executa a CLI do pipeline.\n\n'
        "    Args:\n"
        "        argv: Argumentos opcionais de linha de comando.\n\n"
        "    Returns:\n"
        "        Codigo de saida do processo.\n"
        '    """\n'
        "    args = build_parser().parse_args(argv)\n"
        '    if args.command == "info":\n'
        '        print(f"raw={RAW_DATA_DIR}")\n'
        '        print(f"interim={INTERIM_DATA_DIR}")\n'
        '        print(f"processed={PROCESSED_DATA_DIR}")\n'
        "        return 0\n"
        "    return 2\n\n\n"
        'if __name__ == "__main__":\n'
        "    raise SystemExit(main())\n"
    )


def _render_test_config(package_name: str) -> str:
    """Gera teste inicial em pytest validando `config.py`.

    Args:
        package_name: Nome do pacote Python.

    Returns:
        Codigo-fonte de `tests/test_config.py`.
    """
    return (
        '"""Testes basicos de configuracao e caminhos Medallion."""\n\n'
        f"from {package_name}.config import (\n"
        "    INTERIM_DATA_DIR,\n"
        "    PROCESSED_DATA_DIR,\n"
        "    PROJ_ROOT,\n"
        "    RAW_DATA_DIR,\n"
        "    raw_partition_dir,\n"
        ")\n\n\n"
        "def test_medallion_paths_are_under_project_root() -> None:\n"
        '    """Garante que as camadas Medallion derivam da raiz do projeto."""\n'
        '    assert RAW_DATA_DIR == PROJ_ROOT / "data" / "raw"\n'
        '    assert INTERIM_DATA_DIR == PROJ_ROOT / "data" / "interim"\n'
        '    assert PROCESSED_DATA_DIR == PROJ_ROOT / "data" / "processed"\n'
        '    expected = RAW_DATA_DIR / "ibge" / "2026"\n'
        '    assert raw_partition_dir("ibge", "2026") == expected\n'
    )


def build_scaffold_files(
    project_name: str,
    package_name: str | None = None,
    description: str = "Projeto analitico estruturado em arquitetura Medallion.",
    python_version: str = "3.11",
) -> dict[str, str]:
    """Constroi o mapa de arquivos relativos do scaffold canonico.

    Args:
        project_name: Nome do projeto (ex.: 'analise-vendas').
        package_name: Nome opcional do pacote em `src/`.
        description: Descricao curta para `pyproject.toml` e `README.md`.
        python_version: Versao minima de Python suportada.

    Returns:
        Dicionario mapeando caminho relativo POSIX para conteudo textual.

    Raises:
        ValueError: Se `project_name` ou `package_name` for invalido.
    """
    raw_name = project_name.strip()
    if not raw_name:
        raise ValueError("O parametro '--name' nao pode ser vazio.")

    pkg = (
        package_name.strip()
        if package_name is not None
        else normalize_package_name(raw_name)
    )
    if not PACKAGE_NAME_PATTERN.match(pkg):
        raise ValueError(
            f"Nome de pacote invalido: '{pkg}'. Use snake_case (^[a-z][a-z0-9_]*$)."
        )

    project_slug = re.sub(r"[^a-zA-Z0-9-]+", "-", raw_name.lower()).strip("-")
    if not project_slug:
        project_slug = pkg.replace("_", "-")
    cli_name = project_slug

    readme = (
        f"# {raw_name}\n\n"
        f"{description}\n\n"
        "## Ambiente e Execucao\n\n"
        "```bash\n"
        "uv sync\n"
        f"uv run {cli_name} info\n"
        "uv run pytest\n"
        "```\n\n"
        "## Arquitetura de Dados\n\n"
        "- `data/raw/`: dados brutos imutaveis particionados por fonte e safra.\n"
        "- `data/interim/`: staging limpo, validado e tipado.\n"
        "- `data/processed/`: artefatos colunares otimizados para modelos e APIs.\n"
        "- `data/external/`: tabelas auxiliares e lookups externos.\n"
        f"- `src/{pkg}/`: modulos do pipeline expostos via CLI em `pyproject.toml`.\n"
        "- `scratch/`: ambiente volatil descartavel (ignorado no Git).\n"
    )

    experiments_md = (
        "# Registro de Experimentos\n\n"
        "| ID | Data | Commit | Dataset / SHA-256 | Split | "
        "Modelo e Parametros | Seed | Comando | "
        "Metricas (Val / Holdout + Incerteza) | Decisao |\n"
        "| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- | :--- |\n"
    )

    makefile = (
        ".PHONY: sync lint test info\n\n"
        "sync:\n"
        "\tuv sync\n\n"
        "lint:\n"
        "\tuv run ruff check .\n\n"
        "test:\n"
        "\tuv run pytest\n\n"
        "info:\n"
        f"\tuv run {cli_name} info\n"
    )

    return {
        "pyproject.toml": _render_pyproject(
            project_slug=project_slug,
            package_name=pkg,
            description=description,
            python_version=python_version,
        ),
        ".gitignore": _render_gitignore(),
        ".env.example": "# Defina chaves de API e configuracoes locais sem segredos\n",
        "README.md": readme,
        "EXPERIMENTS.md": experiments_md,
        "Makefile": makefile,
        "data/raw/.gitkeep": "",
        "data/interim/.gitkeep": "",
        "data/processed/.gitkeep": "",
        "data/external/.gitkeep": "",
        "models/.gitkeep": "",
        "notebooks/.gitkeep": "",
        "references/.gitkeep": "",
        "reports/figures/.gitkeep": "",
        "docs/.gitkeep": "",
        "scratch/.gitkeep": "",
        f"src/{pkg}/__init__.py": f'"""Pacote principal de {raw_name}."""\n',
        f"src/{pkg}/config.py": _render_config_py(pkg),
        f"src/{pkg}/cli.py": _render_cli_py(pkg, cli_name),
        f"src/{pkg}/ingestion/__init__.py": (
            '"""Rotinas de coleta, validacao e manifestos da camada Bronze."""\n'
        ),
        f"src/{pkg}/features/__init__.py": (
            '"""Transformacoes Silver/Gold e engenharia de atributos."""\n'
        ),
        f"src/{pkg}/models/__init__.py": (
            '"""Treinamento, avaliacao e inferencia de modelos."""\n'
        ),
        f"src/{pkg}/plots.py": (
            '"""Geracao padronizada de figuras estaticas em reports/figures/."""\n'
        ),
        "tests/__init__.py": '"""Suite de testes em pytest."""\n',
        "tests/test_config.py": _render_test_config(pkg),
    }


def scaffold_project(
    output_dir: Path,
    project_name: str,
    package_name: str | None = None,
    description: str = "Projeto analitico estruturado em arquitetura Medallion.",
    python_version: str = "3.11",
    force: bool = False,
    dry_run: bool = False,
) -> list[str]:
    """Cria a estrutura canonica de um projeto de dados no disco.

    Args:
        output_dir: Diretorio de destino do novo projeto.
        project_name: Nome do projeto.
        package_name: Nome opcional do pacote em `src/`.
        description: Descricao curta do projeto.
        python_version: Versao minima de Python.
        force: Permite escrever em diretorio ja populado.
        dry_run: Quando True, apenas retorna os caminhos planejados sem gravar.

    Returns:
        Lista ordenada de caminhos relativos gerados ou planejados.

    Raises:
        FileExistsError: Se `output_dir` nao estiver vazio e `force` for False.
        ValueError: Se os parametros de nome forem invalidos.
    """
    files_map = build_scaffold_files(
        project_name=project_name,
        package_name=package_name,
        description=description,
        python_version=python_version,
    )
    planned = sorted(files_map)

    if output_dir.exists() and any(output_dir.iterdir()) and not force:
        raise FileExistsError(
            f"Diretorio de destino nao esta vazio: {output_dir}. "
            "Use --force para sobrescrever."
        )

    if dry_run:
        return planned

    output_dir.mkdir(parents=True, exist_ok=True)
    for rel_path in planned:
        target = output_dir / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(files_map[rel_path], encoding="utf-8")

    return planned


def _check_gitignore(repo_dir: Path) -> list[AuditFinding]:
    """Verifica presenca e regras essenciais de `.gitignore`.

    Args:
        repo_dir: Diretorio raiz do repositorio auditado.

    Returns:
        Lista de achados relacionados a `.gitignore`.
    """
    gitignore_path = repo_dir / ".gitignore"
    if not gitignore_path.is_file():
        return [
            AuditFinding(
                rule_id="ARCH-005",
                severity="error",
                message=(
                    "Arquivo .gitignore ausente; deve ignorar data/, scratch/ e .env."
                ),
                path=".gitignore",
            )
        ]

    lines = [
        line.strip()
        for line in gitignore_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    findings: list[AuditFinding] = []
    for token in REQUIRED_GITIGNORE_TOKENS:
        stem = token.rstrip("/")
        ignored = any(
            entry in {token, stem, f"/{token}", f"/{stem}", f"{stem}/*"}
            for entry in lines
        )
        if not ignored:
            findings.append(
                AuditFinding(
                    rule_id="ARCH-005",
                    severity="error",
                    message=f".gitignore nao ignora '{token}'.",
                    path=".gitignore",
                )
            )
    return findings


def _check_pyproject_and_src(repo_dir: Path) -> tuple[list[AuditFinding], list[Path]]:
    """Valida `pyproject.toml` e a presenca de pacote Python sob `src/`.

    Args:
        repo_dir: Diretorio raiz do repositorio auditado.

    Returns:
        Tupla `(achados, pacotes_encontrados_em_src)`.
    """
    findings: list[AuditFinding] = []
    pyproject_path = repo_dir / "pyproject.toml"
    pyproject_text = ""

    if not pyproject_path.is_file():
        findings.append(
            AuditFinding(
                rule_id="ARCH-001",
                severity="error",
                message=(
                    "Arquivo pyproject.toml ausente na raiz; centralize "
                    "dependencias e scripts via uv."
                ),
                path="pyproject.toml",
            )
        )
    else:
        pyproject_text = pyproject_path.read_text(encoding="utf-8")
        if "[project.scripts]" not in pyproject_text:
            findings.append(
                AuditFinding(
                    rule_id="ARCH-003",
                    severity="warning",
                    message=(
                        "pyproject.toml nao declara [project.scripts] para expor "
                        "comandos CLI do pipeline."
                    ),
                    path="pyproject.toml",
                )
            )

    src_dir = repo_dir / "src"
    packages: list[Path] = []
    if src_dir.is_dir():
        packages = sorted(
            child
            for child in src_dir.iterdir()
            if child.is_dir()
            and not child.name.startswith((".", "_"))
            and (child / "__init__.py").is_file()
        )

    if not packages:
        findings.append(
            AuditFinding(
                rule_id="ARCH-002",
                severity="error",
                message=(
                    "Pacote Python ausente em src/<package_name>/__init__.py. "
                    "O layout src/ prevalece sobre modulos soltos na raiz."
                ),
                path="src",
            )
        )
    else:
        has_config = any((pkg / "config.py").is_file() for pkg in packages)
        if not has_config:
            findings.append(
                AuditFinding(
                    rule_id="ARCH-014",
                    severity="warning",
                    message=(
                        "Modulo config.py ausente em src/<package_name>/ para "
                        "centralizar caminhos e constantes."
                    ),
                    path=packages[0].relative_to(repo_dir).as_posix(),
                )
            )

    return findings, packages


def _check_python_sources(repo_dir: Path) -> list[AuditFinding]:
    """Audita scripts soltos na raiz, caminhos absolutos, sys.path e fluxo raw.

    Args:
        repo_dir: Diretorio raiz do repositorio auditado.

    Returns:
        Lista de apontamentos identificados nos arquivos `.py`.
    """
    findings: list[AuditFinding] = []

    for root_py in sorted(repo_dir.glob("*.py")):
        if root_py.name not in ALLOWED_ROOT_PY_FILES:
            findings.append(
                AuditFinding(
                    rule_id="ARCH-004",
                    severity="error",
                    message=(
                        "Script Python solto na raiz do repositorio. Mova a "
                        "logica para src/<package_name>/ ou scratch/."
                    ),
                    path=root_py.name,
                )
            )

    src_dir = repo_dir / "src"
    if src_dir.is_dir():
        for py_file in sorted(src_dir.rglob("*.py")):
            rel = py_file.relative_to(repo_dir).as_posix()
            try:
                text = py_file.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue

            if ABSOLUTE_PATH_PATTERN.search(text):
                findings.append(
                    AuditFinding(
                        rule_id="ARCH-006",
                        severity="error",
                        message=(
                            "Caminho absoluto local detectado; derive caminhos "
                            "via src/<package_name>/config.py."
                        ),
                        path=rel,
                    )
                )

            if SYS_PATH_PATTERN.search(text):
                findings.append(
                    AuditFinding(
                        rule_id="ARCH-007",
                        severity="error",
                        message=(
                            "Manipulacao de sys.path detectada; instale o pacote "
                            "via uv sync em vez de alterar sys.path."
                        ),
                        path=rel,
                    )
                )

            lowered_parts = {part.lower() for part in py_file.parts}
            is_ingestion = "ingestion" in lowered_parts or "ingest" in py_file.stem
            if not is_ingestion and RAW_WRITE_PATTERN.search(text):
                findings.append(
                    AuditFinding(
                        rule_id="ARCH-008",
                        severity="error",
                        message=(
                            "Escrita detectada sobre data/raw/ fora do modulo de "
                            "ingestao; Bronze deve ser imutavel."
                        ),
                        path=rel,
                    )
                )

            rel_parts = [p.lower() for p in py_file.relative_to(repo_dir).parts]
            dir_parts = set(rel_parts[:-1])
            stem_tokens = {
                tok for tok in re.split(r"[^a-z0-9]+", py_file.stem.lower()) if tok
            }
            pkg_root = (
                repo_dir / "src" / rel_parts[1]
                if len(rel_parts) >= 3 and rel_parts[0] == "src"
                else None
            )
            uses_api_impl_layout = bool(
                pkg_root is not None
                and (pkg_root / "api").is_dir()
                and (pkg_root / "impl").is_dir()
            )
            is_api_contract_layer = (
                uses_api_impl_layout
                and len(rel_parts) >= 4
                and rel_parts[2] == "api"
            )
            active_hints = (
                tuple(h for h in PRODUCTION_PATH_HINTS if h != "api")
                if is_api_contract_layer
                else PRODUCTION_PATH_HINTS
            )
            is_prod_surface = any(
                hint in dir_parts or hint in stem_tokens for hint in active_hints
            )
            if is_prod_surface and RAW_READ_REF_PATTERN.search(text):
                findings.append(
                    AuditFinding(
                        rule_id="ARCH-008",
                        severity="error",
                        message=(
                            "Referencia direta a data/raw/ em modulo de servico "
                            "ou dashboard; leia exclusivamente de data/processed/."
                        ),
                        path=rel,
                    )
                )

    tests_dir = repo_dir / "tests"
    if tests_dir.is_dir():
        for test_file in sorted(tests_dir.rglob("*.py")):
            rel = test_file.relative_to(repo_dir).as_posix()
            try:
                text = test_file.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue

            if SYS_PATH_PATTERN.search(text):
                findings.append(
                    AuditFinding(
                        rule_id="ARCH-007",
                        severity="error",
                        message=(
                            "Manipulacao de sys.path em testes; configure "
                            "pythonpath = ['src'] no pyproject.toml."
                        ),
                        path=rel,
                    )
                )
            if UNITTEST_PATTERN.search(text):
                findings.append(
                    AuditFinding(
                        rule_id="ARCH-009",
                        severity="error",
                        message=(
                            "Uso de unittest detectado; utilize exclusivamente "
                            "pytest e pytest-mock."
                        ),
                        path=rel,
                    )
                )

    return findings


def _check_medallion_and_hygiene(repo_dir: Path) -> list[AuditFinding]:
    """Verifica topologia Medallion, particionamento, notebooks e manifesto.

    Args:
        repo_dir: Diretorio raiz do repositorio auditado.

    Returns:
        Lista de recomendacoes estruturais e de higiene.
    """
    findings: list[AuditFinding] = []
    data_dir = repo_dir / "data"

    layer_checks: list[tuple[str, tuple[Path, ...]]] = [
        ("data/raw", (data_dir / "raw",)),
        ("data/interim (ou data/norm)", (data_dir / "interim", data_dir / "norm")),
        (
            "data/processed (ou data/final)",
            (data_dir / "processed", data_dir / "final"),
        ),
        ("tests", (repo_dir / "tests",)),
        ("docs", (repo_dir / "docs",)),
        ("reports/figures", (repo_dir / "reports" / "figures",)),
        ("references", (repo_dir / "references",)),
    ]
    for label, candidates in layer_checks:
        if not any(path.is_dir() for path in candidates):
            findings.append(
                AuditFinding(
                    rule_id="ARCH-010",
                    severity="warning",
                    message=f"Diretorio recomendado ausente: {label}.",
                    path=candidates[0].relative_to(repo_dir).as_posix(),
                )
            )

    for layer_name in ("raw", "interim", "norm", "processed", "final"):
        layer_path = data_dir / layer_name
        if not layer_path.is_dir():
            continue
        for item in sorted(layer_path.iterdir()):
            if not item.is_file() or item.name.startswith("."):
                continue
            if "manifest" in item.name.lower() or item.suffix.lower() == ".sha256":
                continue
            if item.stem.lower() in GENERIC_DATA_STEMS:
                findings.append(
                    AuditFinding(
                        rule_id="ARCH-011",
                        severity="warning",
                        message=(
                            f"Arquivo generico sem particionamento por contexto "
                            f"em data/{layer_name}/: '{item.name}'."
                        ),
                        path=item.relative_to(repo_dir).as_posix(),
                    )
                )

    raw_dir = data_dir / "raw"
    if raw_dir.is_dir():
        raw_files = [
            path
            for path in raw_dir.rglob("*")
            if path.is_file() and not path.name.startswith(".")
        ]
        has_manifest = any(
            "manifest" in path.name.lower() or path.suffix.lower() == ".sha256"
            for path in raw_files
        )
        non_manifest_files = [
            path
            for path in raw_files
            if "manifest" not in path.name.lower() and path.suffix.lower() != ".sha256"
        ]
        if non_manifest_files and not has_manifest:
            findings.append(
                AuditFinding(
                    rule_id="ARCH-013",
                    severity="warning",
                    message=(
                        "data/raw/ contem arquivos sem manifesto SHA-256 "
                        "registrado. Gere com `manifest create`."
                    ),
                    path="data/raw",
                )
            )

    notebooks_dir = repo_dir / "notebooks"
    if notebooks_dir.is_dir():
        for nb in sorted(notebooks_dir.rglob("*.ipynb")):
            if ".ipynb_checkpoints" in nb.parts:
                continue
            if not NOTEBOOK_PREFIX_PATTERN.match(nb.name):
                findings.append(
                    AuditFinding(
                        rule_id="ARCH-012",
                        severity="warning",
                        message=(
                            "Notebook fora da convencao sequencial "
                            "(ex.: 1.0-eda-inicial.ipynb)."
                        ),
                        path=nb.relative_to(repo_dir).as_posix(),
                    )
                )

    if not (repo_dir / ".env.example").is_file():
        findings.append(
            AuditFinding(
                rule_id="ARCH-015",
                severity="warning",
                message=(
                    "Arquivo .env.example ausente para documentar variaveis de "
                    "ambiente esperadas."
                ),
                path=".env.example",
            )
        )

    return findings


def audit_repository(repo_dir: Path) -> AuditReport:
    """Executa auditoria deterministica completa sobre um repositorio de dados.

    Args:
        repo_dir: Caminho do diretorio raiz do repositorio.

    Returns:
        Instancia de AuditReport com resumo e lista de apontamentos.

    Raises:
        NotADirectoryError: Se o caminho nao existir ou nao for um diretorio.
    """
    resolved = repo_dir.resolve()
    if not resolved.is_dir():
        raise NotADirectoryError(f"Diretorio nao encontrado: {resolved}")

    findings: list[AuditFinding] = []
    pyproject_findings, _ = _check_pyproject_and_src(resolved)
    findings.extend(pyproject_findings)
    findings.extend(_check_gitignore(resolved))
    findings.extend(_check_python_sources(resolved))
    findings.extend(_check_medallion_and_hygiene(resolved))

    error_count = sum(1 for item in findings if item.severity == "error")
    warning_count = sum(1 for item in findings if item.severity == "warning")

    return AuditReport(
        target=resolved.as_posix(),
        approved=error_count == 0,
        error_count=error_count,
        warning_count=warning_count,
        findings=findings,
    )


def _sha256_file(file_path: Path) -> str:
    """Calcula o digest SHA-256 de um arquivo em streaming.

    Args:
        file_path: Caminho do arquivo alvo.

    Returns:
        Representacao hexadecimal SHA-256 em minusculas.
    """
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_raw_manifest(
    raw_dir: Path, output_path: Path | None = None
) -> dict[str, Any]:
    """Gera manifesto SHA-256 para todos os arquivos em `data/raw/`.

    Args:
        raw_dir: Diretorio raiz da camada Bronze.
        output_path: Caminho opcional onde o manifesto JSON sera salvo.

    Returns:
        Dicionario serializavel do manifesto gerado.

    Raises:
        NotADirectoryError: Se `raw_dir` nao for um diretorio existente.
    """
    resolved_raw = raw_dir.resolve()
    if not resolved_raw.is_dir():
        raise NotADirectoryError(f"Diretorio raw nao encontrado: {resolved_raw}")

    resolved_output = output_path.resolve() if output_path is not None else None
    entries: list[dict[str, Any]] = []

    for path in sorted(resolved_raw.rglob("*")):
        if not path.is_file():
            continue
        if path.name == ".gitkeep":
            continue
        if resolved_output is not None and path.resolve() == resolved_output:
            continue
        entries.append(
            {
                "path": path.relative_to(resolved_raw).as_posix(),
                "size_bytes": path.stat().st_size,
                "sha256": _sha256_file(path),
            }
        )

    manifest = {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "file_count": len(entries),
        "files": entries,
    }

    if resolved_output is not None:
        resolved_output.parent.mkdir(parents=True, exist_ok=True)
        resolved_output.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    return manifest


def verify_raw_manifest(
    raw_dir: Path, manifest_path: Path, strict: bool = False
) -> dict[str, Any]:
    """Verifica a integridade de `data/raw/` contra um manifesto SHA-256 salvo.

    Args:
        raw_dir: Diretorio raiz da camada Bronze.
        manifest_path: Caminho do arquivo de manifesto JSON.
        strict: Se True, arquivos novos nao listados tambem reprovam.

    Returns:
        Dicionario com status (`ok`), listas `missing`, `modified` e `unexpected`.

    Raises:
        NotADirectoryError: Se `raw_dir` nao for um diretorio.
        FileNotFoundError: Se `manifest_path` nao existir.
        ValueError: Se o manifesto JSON for invalido ou sem chave `files`.
    """
    resolved_raw = raw_dir.resolve()
    if not resolved_raw.is_dir():
        raise NotADirectoryError(f"Diretorio raw nao encontrado: {resolved_raw}")

    resolved_manifest = manifest_path.resolve()
    if not resolved_manifest.is_file():
        raise FileNotFoundError(f"Manifesto nao encontrado: {resolved_manifest}")

    try:
        payload = json.loads(resolved_manifest.read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise ValueError(f"Manifesto JSON invalido: {err}") from err

    if not isinstance(payload, dict) or not isinstance(payload.get("files"), list):
        raise ValueError("Manifesto invalido: chave 'files' ausente ou malformada.")

    expected: dict[str, str] = {}
    for entry in payload["files"]:
        if (
            not isinstance(entry, dict)
            or "path" not in entry
            or "sha256" not in entry
        ):
            raise ValueError("Entrada malformada na lista 'files' do manifesto.")
        expected[str(entry["path"])] = str(entry["sha256"])

    missing: list[str] = []
    modified: list[str] = []
    for rel_path, expected_hash in sorted(expected.items()):
        target = resolved_raw / rel_path
        if not target.is_file():
            missing.append(rel_path)
            continue
        if _sha256_file(target) != expected_hash:
            modified.append(rel_path)

    current_files = {
        path.relative_to(resolved_raw).as_posix()
        for path in resolved_raw.rglob("*")
        if path.is_file()
        and path.name != ".gitkeep"
        and path.resolve() != resolved_manifest
    }
    unexpected = sorted(current_files - set(expected))

    is_ok = not missing and not modified and (not strict or not unexpected)
    return {
        "ok": is_ok,
        "strict": strict,
        "checked_count": len(expected),
        "missing": missing,
        "modified": modified,
        "unexpected": unexpected,
    }


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser principal da CLI com subcomandos.

    Returns:
        Instancia configurada de ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        prog="data_arch_cli",
        description=(
            "CLI deterministica de scaffolding, auditoria e manifestos "
            "para projetos de dados (Medallion + CCDS v2)."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    scaffold_parser = subparsers.add_parser(
        "scaffold",
        help="Cria um projeto de dados no layout canonico Medallion + src/ + uv.",
    )
    scaffold_parser.add_argument(
        "--name",
        required=True,
        help="Nome do projeto (ex.: 'analise-credito-2026').",
    )
    scaffold_parser.add_argument(
        "--package",
        default=None,
        help="Nome opcional do pacote Python em src/ (padrao: snake_case do nome).",
    )
    scaffold_parser.add_argument(
        "--description",
        default="Projeto analitico estruturado em arquitetura Medallion.",
        help="Descricao curta para pyproject.toml e README.md.",
    )
    scaffold_parser.add_argument(
        "--python-version",
        default="3.11",
        help="Versao minima de Python (padrao: 3.11).",
    )
    scaffold_parser.add_argument(
        "--output",
        required=True,
        help="Diretorio de destino para criacao do projeto.",
    )
    scaffold_parser.add_argument(
        "--force",
        action="store_true",
        help="Permite gravar em diretorio ja existente e nao vazio.",
    )
    scaffold_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Lista os arquivos que seriam criados sem alterar o disco.",
    )
    scaffold_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite resultado estruturado em JSON.",
    )

    audit_parser = subparsers.add_parser(
        "audit",
        help="Audita um repositorio contra regras Medallion, src/ e higiene Git.",
    )
    audit_parser.add_argument(
        "repo_dir",
        help="Caminho do diretorio raiz do repositorio a ser auditado.",
    )
    audit_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite relatorio estruturado em JSON.",
    )

    manifest_parser = subparsers.add_parser(
        "manifest",
        help="Gera ou verifica manifestos SHA-256 de imutabilidade em data/raw/.",
    )
    manifest_sub = manifest_parser.add_subparsers(
        dest="manifest_command", required=True
    )

    create_parser = manifest_sub.add_parser(
        "create",
        help="Calcula SHA-256 de todos os arquivos em data/raw/.",
    )
    create_parser.add_argument("raw_dir", help="Diretorio raiz da camada Bronze.")
    create_parser.add_argument(
        "--output",
        default=None,
        help="Caminho opcional de saida para gravar o arquivo JSON do manifesto.",
    )
    create_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite o manifesto em JSON na saida padrao.",
    )

    verify_parser = manifest_sub.add_parser(
        "verify",
        help="Compara data/raw/ contra um manifesto SHA-256 existente.",
    )
    verify_parser.add_argument("raw_dir", help="Diretorio raiz da camada Bronze.")
    verify_parser.add_argument(
        "--manifest",
        required=True,
        help="Caminho do arquivo JSON do manifesto de referencia.",
    )
    verify_parser.add_argument(
        "--strict",
        action="store_true",
        help="Reprova tambem arquivos novos nao previstos no manifesto.",
    )
    verify_parser.add_argument(
        "--json",
        action="store_true",
        help="Emite resultado da verificacao em JSON.",
    )

    return parser


def _print_audit_human(report: AuditReport) -> None:
    """Imprime o relatorio de auditoria em formato legivel no terminal.

    Args:
        report: Relatorio consolidado de auditoria.
    """
    status = "APROVADO" if report.approved else "REPROVADO"
    print(f"Auditoria: {status} ({report.target})")
    print(
        f"Erros bloqueantes: {report.error_count} | "
        f"Recomendacoes: {report.warning_count}"
    )
    for finding in report.findings:
        tag = "ERRO" if finding.severity == "error" else "AVISO"
        print(f"[{tag}] {finding.rule_id} ({finding.path}): {finding.message}")


def main(argv: Sequence[str] | None = None) -> int:
    """Executa a CLI da skill data-project-architecture.

    Args:
        argv: Lista opcional de argumentos de linha de comando.

    Returns:
        Codigo de saida do processo (0, 1 ou 2).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "scaffold":
            output_dir = Path(args.output)
            files = scaffold_project(
                output_dir=output_dir,
                project_name=args.name,
                package_name=args.package,
                description=args.description,
                python_version=args.python_version,
                force=args.force,
                dry_run=args.dry_run,
            )
            payload = {
                "output_dir": output_dir.resolve().as_posix(),
                "dry_run": args.dry_run,
                "file_count": len(files),
                "files": files,
            }
            if args.json:
                print(json.dumps(payload, indent=2, ensure_ascii=False))
            else:
                verb = "Planejados" if args.dry_run else "Criados"
                print(f"{verb} {len(files)} arquivos em {output_dir}:")
                for rel in files:
                    print(f"  - {rel}")
            return 0

        if args.command == "audit":
            report = audit_repository(Path(args.repo_dir))
            if args.json:
                print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
            else:
                _print_audit_human(report)
            return 0 if report.approved else 1

        if args.command == "manifest":
            if args.manifest_command == "create":
                out_path = Path(args.output) if args.output else None
                manifest = create_raw_manifest(Path(args.raw_dir), out_path)
                if args.json or out_path is None:
                    print(json.dumps(manifest, indent=2, ensure_ascii=False))
                else:
                    print(
                        f"Manifesto criado em {out_path} "
                        f"({manifest['file_count']} arquivos)."
                    )
                return 0

            if args.manifest_command == "verify":
                result = verify_raw_manifest(
                    Path(args.raw_dir),
                    Path(args.manifest),
                    strict=args.strict,
                )
                if args.json:
                    print(json.dumps(result, indent=2, ensure_ascii=False))
                else:
                    status = "INTEGRO" if result["ok"] else "DIVERGENTE"
                    print(
                        f"Manifesto {status}: verificados={result['checked_count']}, "
                        f"ausentes={len(result['missing'])}, "
                        f"alterados={len(result['modified'])}, "
                        f"novos={len(result['unexpected'])}"
                    )
                return 0 if result["ok"] else 1
    except (FileExistsError, FileNotFoundError, NotADirectoryError, ValueError) as err:
        print(f"Erro: {err}", file=sys.stderr)
        return 2

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
