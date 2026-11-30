#!/usr/bin/env python3
"""CLI deterministica para auditoria de qualidade Python 3.10+ (toolchain Astral).

Utiliza exclusivamente a biblioteca padrao do Python 3.10+.

Subcomandos:
    audit <repo_dir> [--json]
    config [--target-version py310|py311|py312|py313]

Codigos de saida:
    0: Sucesso (auditoria sem achados criticos ou altos, ou config emitida).
    1: Achado bloqueante ('critical' ou 'high') detectado em `audit`.
    2: Erro de uso, argumentos invalidos ou caminho inexistente.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - fallback para Python 3.10
    tomllib = None  # type: ignore[assignment]

SUPPORTED_TARGET_VERSIONS = ("py310", "py311", "py312", "py313")
LEGACY_TYPING_NAMES = frozenset(
    {"Dict", "FrozenSet", "List", "Optional", "Set", "Tuple", "Union"}
)
BROAD_EXCEPTION_NAMES = frozenset({"BaseException", "Exception"})
DOCSTRING_SECTIONS = frozenset({"Args:", "Returns:", "Raises:", "Yields:"})
IGNORED_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".venv",
        "__pycache__",
        "build",
        "dist",
        "node_modules",
        "scratch",
        "venv",
    }
)
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
SECTION_HEADER_RE = re.compile(r"^\s*([A-Za-z]+:)\s*$")
LEGACY_SETUP_CFG_RE = re.compile(r"^\s*\[(flake8|isort)\]\s*$", re.MULTILINE)


@dataclass(frozen=True)
class QualityFinding:
    """Apontamento individual de auditoria de qualidade Python.

    Attributes:
        rule_id: Codigo identificador da regra (ex.: 'PQA-003').
        severity: Nivel do achado ('critical', 'high', 'medium' ou 'low').
        message: Descricao objetiva do desvio detectado.
        path: Caminho relativo POSIX do arquivo auditado.
        line: Numero da linha onde o desvio foi encontrado, se aplicavel.
    """

    rule_id: str
    severity: str
    message: str
    path: str = "."
    line: int | None = None


@dataclass
class QualityReport:
    """Relatorio consolidado da auditoria estatica de qualidade Python.

    Attributes:
        target: Caminho absoluto do diretorio auditado.
        approved: True quando nao existem achados de severidade 'critical' ou 'high'.
        critical_count: Quantidade de achados criticos.
        high_count: Quantidade de achados altos.
        medium_count: Quantidade de achados medios.
        low_count: Quantidade de achados baixos.
        scanned_files: Quantidade de arquivos Python analisados.
        findings: Lista ordenada de apontamentos detectados.
    """

    target: str
    approved: bool
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    scanned_files: int
    findings: list[QualityFinding] = field(default_factory=list)


def _extract_ruff_config_fallback(text: str) -> tuple[set[str], str | None]:
    """Extrai regras do Ruff e convencao pydocstyle sem tomllib (Python 3.10).

    Args:
        text: Conteudo integral do arquivo pyproject.toml.

    Returns:
        Tupla contendo o conjunto de codigos selecionados e a convencao pydocstyle.
    """
    selected: set[str] = set()
    pydoc_convention: str | None = None
    section = ""
    in_select_array = False

    for raw_line in text.splitlines():
        line = raw_line.split("#", maxsplit=1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line.strip("[]").strip()
            in_select_array = False
            continue

        if section in {"tool.ruff", "tool.ruff.lint"}:
            if re.match(r"^(extend-)?select\s*=", line):
                in_select_array = "[" in line and "]" not in line
                matches = re.findall(r'"([^"]+)"|\'([^\']+)\'', line)
                selected.update(pair[0] or pair[1] for pair in matches)
            elif in_select_array:
                matches = re.findall(r'"([^"]+)"|\'([^\']+)\'', line)
                selected.update(pair[0] or pair[1] for pair in matches)
                if "]" in line:
                    in_select_array = False

        if section == "tool.ruff.lint.pydocstyle":
            match = re.match(r'^convention\s*=\s*["\']([^"\']+)["\']', line)
            if match:
                pydoc_convention = match.group(1)

    return selected, pydoc_convention


def _extract_ruff_config(
    pyproject_path: Path,
) -> tuple[set[str], str | None, str | None]:
    """Le configuracoes de lint e pydocstyle do Ruff a partir de pyproject.toml.

    Args:
        pyproject_path: Caminho para o arquivo pyproject.toml.

    Returns:
        Tupla `(selected_codes, pydocstyle_convention, parse_error)`.
    """
    text = pyproject_path.read_text(encoding="utf-8")
    if tomllib is None:
        selected, convention = _extract_ruff_config_fallback(text)
        return selected, convention, None

    try:
        parsed: dict[str, Any] = tomllib.loads(text)
    except ValueError as err:
        return set(), None, str(err)

    tool_cfg = parsed.get("tool", {})
    ruff_cfg = tool_cfg.get("ruff", {}) if isinstance(tool_cfg, dict) else {}
    lint_cfg = ruff_cfg.get("lint", {}) if isinstance(ruff_cfg, dict) else {}

    selected_raw: list[Any] = []
    for container in (ruff_cfg, lint_cfg):
        if isinstance(container, dict):
            for key in ("select", "extend-select"):
                values = container.get(key)
                if isinstance(values, list):
                    selected_raw.extend(values)

    selected = {str(item) for item in selected_raw}
    pydoc_cfg = lint_cfg.get("pydocstyle", {}) if isinstance(lint_cfg, dict) else {}
    convention_val = (
        pydoc_cfg.get("convention") if isinstance(pydoc_cfg, dict) else None
    )
    convention = str(convention_val) if convention_val is not None else None
    return selected, convention, None


def _rule_enabled(selected: set[str], code: str, family_prefix: str) -> bool:
    """Verifica se uma regra Ruff esta coberta por codigo exato ou prefixo.

    Args:
        selected: Conjunto de seletores configurados em `[tool.ruff.lint]`.
        code: Codigo especifico esperado (ex.: 'BLE001').
        family_prefix: Prefixo de familia que inclui o codigo (ex.: 'BLE').

    Returns:
        True se a regra estiver habilitada.
    """
    return bool({code, family_prefix, "ALL"} & selected)


def _audit_pyproject_and_legacy(repo_dir: Path) -> list[QualityFinding]:
    """Audita `pyproject.toml` e artefatos de toolchain legada na raiz do projeto.

    Args:
        repo_dir: Diretorio raiz do repositorio Python auditado.

    Returns:
        Lista de apontamentos encontrados na configuracao do projeto.
    """
    findings: list[QualityFinding] = []
    pyproject_path = repo_dir / "pyproject.toml"

    if not pyproject_path.is_file():
        findings.append(
            QualityFinding(
                rule_id="PQA-001",
                severity="high",
                message=(
                    "Arquivo pyproject.toml ausente; projetos Python devem usar "
                    "uv e configuracao unificada em pyproject.toml."
                ),
                path="pyproject.toml",
            )
        )
    else:
        selected, convention, parse_error = _extract_ruff_config(pyproject_path)
        if parse_error is not None:
            findings.append(
                QualityFinding(
                    rule_id="PQA-001",
                    severity="high",
                    message=f"Erro ao interpretar pyproject.toml: {parse_error}",
                    path="pyproject.toml",
                )
            )
        else:
            missing_rules: list[str] = []
            if not _rule_enabled(selected, "BLE001", "BLE"):
                missing_rules.append("BLE001")
            if not _rule_enabled(selected, "B014", "B"):
                missing_rules.append("B014")
            if missing_rules:
                joined = ", ".join(missing_rules)
                findings.append(
                    QualityFinding(
                        rule_id="PQA-001",
                        severity="high",
                        message=(
                            f"[tool.ruff.lint] select deve incluir {joined} para "
                            "bloquear excecoes amplas e redundantes."
                        ),
                        path="pyproject.toml",
                    )
                )
            missing_style_rules = [
                code
                for code in ("D", "I", "UP")
                if not _rule_enabled(selected, code, code)
            ]
            if missing_style_rules:
                joined_style = ", ".join(missing_style_rules)
                findings.append(
                    QualityFinding(
                        rule_id="PQA-001",
                        severity="medium",
                        message=(
                            f"[tool.ruff.lint] select deve incluir {joined_style} "
                            "para docstrings Google, imports ordenados e Python 3.10+."
                        ),
                        path="pyproject.toml",
                    )
                )
            if convention != "google":
                findings.append(
                    QualityFinding(
                        rule_id="PQA-001",
                        severity="high",
                        message=(
                            "[tool.ruff.lint.pydocstyle] deve definir "
                            'convention = "google".'
                        ),
                        path="pyproject.toml",
                    )
                )

    for legacy_name in (".flake8", ".isort.cfg"):
        if (repo_dir / legacy_name).is_file():
            findings.append(
                QualityFinding(
                    rule_id="PQA-002",
                    severity="medium",
                    message=(
                        f"Arquivo legado '{legacy_name}' detectado; substitua por "
                        "[tool.ruff] em pyproject.toml."
                    ),
                    path=legacy_name,
                )
            )

    setup_cfg = repo_dir / "setup.cfg"
    if setup_cfg.is_file():
        cfg_text = setup_cfg.read_text(encoding="utf-8", errors="replace")
        if LEGACY_SETUP_CFG_RE.search(cfg_text):
            findings.append(
                QualityFinding(
                    rule_id="PQA-002",
                    severity="medium",
                    message=(
                        "Secao legada [flake8]/[isort] em setup.cfg; migre para "
                        "[tool.ruff] em pyproject.toml."
                    ),
                    path="setup.cfg",
                )
            )

    requirements_txt = repo_dir / "requirements.txt"
    if requirements_txt.is_file() and not pyproject_path.is_file():
        findings.append(
            QualityFinding(
                rule_id="PQA-002",
                severity="medium",
                message=(
                    "Dependencias gerenciadas via requirements.txt sem "
                    "pyproject.toml; migre o ambiente para Astral uv."
                ),
                path="requirements.txt",
            )
        )

    return findings


def _extract_exception_names(expr: ast.expr | None) -> set[str]:
    """Resolve nomes de excecoes capturadas em um no `ast.ExceptHandler.type`.

    Args:
        expr: Expressao AST do tipo de excecao (ou None para bare except).

    Returns:
        Conjunto de nomes simples de excecao encontrados na clausula.
    """
    if expr is None:
        return set()
    if isinstance(expr, ast.Name):
        return {expr.id}
    if isinstance(expr, ast.Attribute):
        return {expr.attr}
    if isinstance(expr, ast.Tuple):
        names: set[str] = set()
        for elt in expr.elts:
            names.update(_extract_exception_names(elt))
        return names
    return set()


def _is_silenced_body(body: list[ast.stmt]) -> bool:
    """Verifica se o corpo de um `except` apenas silencia a falha sem acao util.

    Args:
        body: Lista de instrucoes dentro do bloco `except`.

    Returns:
        True se todas as instrucoes forem `pass`, `...` ou literais isolados.
    """
    if not body:
        return True
    for stmt in body:
        if isinstance(stmt, ast.Pass):
            continue
        if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
            if stmt.value.value is Ellipsis or isinstance(stmt.value.value, str):
                continue
        return False
    return True


def _check_docstring_hygiene(
    node: ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef,
    rel_path: str,
) -> list[QualityFinding]:
    """Detecta secoes vazias ou placeholders `None.` em Google Style Docstrings.

    Args:
        node: No AST de modulo, classe ou funcao.
        rel_path: Caminho relativo POSIX do arquivo auditado.

    Returns:
        Lista de achados `PQA-006` identificados na docstring do no.
    """
    docstring = ast.get_docstring(node, clean=False)
    if not docstring or not node.body:
        return []

    first_stmt = node.body[0]
    base_line = getattr(first_stmt, "lineno", 1)
    lines = docstring.splitlines()
    findings: list[QualityFinding] = []

    idx = 0
    while idx < len(lines):
        match = SECTION_HEADER_RE.match(lines[idx])
        if not match or match.group(1) not in DOCSTRING_SECTIONS:
            idx += 1
            continue

        section_name = match.group(1)
        section_line = base_line + idx
        cursor = idx + 1
        content_lines: list[str] = []

        while cursor < len(lines):
            next_line = lines[cursor]
            next_match = SECTION_HEADER_RE.match(next_line)
            if next_match and next_match.group(1) in DOCSTRING_SECTIONS:
                break
            stripped = next_line.strip()
            if stripped:
                content_lines.append(stripped)
            cursor += 1

        if not content_lines:
            findings.append(
                QualityFinding(
                    rule_id="PQA-006",
                    severity="medium",
                    message=(
                        f"Secao '{section_name}' vazia na docstring Google; "
                        "omita secoes nao aplicaveis."
                    ),
                    path=rel_path,
                    line=section_line,
                )
            )
        elif len(content_lines) == 1 and content_lines[0] in {"None", "None."}:
            findings.append(
                QualityFinding(
                    rule_id="PQA-006",
                    severity="medium",
                    message=(
                        f"Placeholder '{content_lines[0]}' proibido na secao "
                        f"'{section_name}' da docstring Google."
                    ),
                    path=rel_path,
                    line=section_line,
                )
            )

        idx = cursor

    return findings


def _audit_python_file(file_path: Path, repo_dir: Path) -> list[QualityFinding]:
    """Executa verificacoes AST de qualidade em um arquivo Python individual.

    Args:
        file_path: Caminho absoluto do arquivo Python.
        repo_dir: Diretorio raiz do projeto para calculo do caminho relativo.

    Returns:
        Lista de apontamentos encontrados no arquivo.
    """
    rel_path = file_path.relative_to(repo_dir).as_posix()
    try:
        source = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as err:
        return [
            QualityFinding(
                rule_id="PQA-008",
                severity="critical",
                message=(
                    f"Arquivo Python fora do encoding UTF-8 valido: {err.reason}"
                ),
                path=rel_path,
                line=None,
            )
        ]

    try:
        tree = ast.parse(source, filename=rel_path)
    except SyntaxError as err:
        return [
            QualityFinding(
                rule_id="PQA-008",
                severity="critical",
                message=f"Erro de sintaxe Python: {err.msg}",
                path=rel_path,
                line=err.lineno,
            )
        ]

    findings: list[QualityFinding] = []
    findings.extend(_check_docstring_hygiene(tree, rel_path))

    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            if node.type is None:
                findings.append(
                    QualityFinding(
                        rule_id="PQA-003",
                        severity="critical",
                        message=(
                            "Clausula 'except:' nua proibida; capture excecoes "
                            "especificas do dominio."
                        ),
                        path=rel_path,
                        line=node.lineno,
                    )
                )
            else:
                caught = _extract_exception_names(node.type)
                broad = sorted(caught & BROAD_EXCEPTION_NAMES)
                if broad:
                    joined = ", ".join(broad)
                    findings.append(
                        QualityFinding(
                            rule_id="PQA-003",
                            severity="critical",
                            message=(
                                f"Captura generica de '{joined}' proibida "
                                "(BLE001); capture excecoes especificas."
                            ),
                            path=rel_path,
                            line=node.lineno,
                        )
                    )

            if _is_silenced_body(node.body):
                findings.append(
                    QualityFinding(
                        rule_id="PQA-004",
                        severity="critical",
                        message=(
                            "Bloco 'except' silenciado ('pass'/'...'); registre "
                            "log contextual ou repropague com contexto."
                        ),
                        path=rel_path,
                        line=node.lineno,
                    )
                )

        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "unittest" or alias.name.startswith("unittest."):
                    findings.append(
                        QualityFinding(
                            rule_id="PQA-005",
                            severity="high",
                            message=(
                                f"Import proibido '{alias.name}'; use "
                                "exclusivamente pytest e pytest-mock (mocker)."
                            ),
                            path=rel_path,
                            line=node.lineno,
                        )
                    )

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module == "unittest" or module.startswith("unittest."):
                findings.append(
                    QualityFinding(
                        rule_id="PQA-005",
                        severity="high",
                        message=(
                            f"Uso proibido de '{module}'; migre para pytest "
                            "e fixture mocker (pytest-mock)."
                        ),
                        path=rel_path,
                        line=node.lineno,
                    )
                )
            elif module == "typing":
                legacy = sorted(
                    alias.name
                    for alias in node.names
                    if alias.name in LEGACY_TYPING_NAMES
                )
                if legacy:
                    joined = ", ".join(legacy)
                    findings.append(
                        QualityFinding(
                            rule_id="PQA-007",
                            severity="low",
                            message=(
                                f"Tipagem legada de typing ({joined}); use "
                                "sintaxe nativa Python 3.10+ (|, list[], dict[])."
                            ),
                            path=rel_path,
                            line=node.lineno,
                        )
                    )

        elif isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            findings.extend(_check_docstring_hygiene(node, rel_path))

    return findings


def _iter_python_files(repo_dir: Path) -> list[Path]:
    """Coleta arquivos `.py` do repositorio ignorando pastas de cache e venv.

    Args:
        repo_dir: Diretorio raiz do repositorio auditado.

    Returns:
        Lista ordenada de caminhos para arquivos `.py`.
    """
    py_files: list[Path] = []
    for path in sorted(repo_dir.rglob("*.py")):
        rel_parts = path.relative_to(repo_dir).parts
        if any(part in IGNORED_DIRS for part in rel_parts):
            continue
        if path.is_file():
            py_files.append(path)
    return py_files


def audit_project(repo_dir: Path) -> QualityReport:
    """Executa auditoria estatica completa sobre um diretorio Python.

    Args:
        repo_dir: Caminho do diretorio raiz do projeto Python.

    Returns:
        Instancia de QualityReport consolidando achados e contagem por severidade.

    Raises:
        NotADirectoryError: Se `repo_dir` nao existir ou nao for um diretorio.
    """
    resolved = repo_dir.resolve()
    if not resolved.is_dir():
        raise NotADirectoryError(f"Diretorio nao encontrado: {repo_dir}")

    findings: list[QualityFinding] = []
    findings.extend(_audit_pyproject_and_legacy(resolved))

    py_files = _iter_python_files(resolved)
    for py_file in py_files:
        findings.extend(_audit_python_file(py_file, resolved))

    findings.sort(
        key=lambda item: (
            SEVERITY_ORDER.get(item.severity, 99),
            item.path,
            item.line or 0,
            item.rule_id,
        )
    )

    critical_count = sum(1 for item in findings if item.severity == "critical")
    high_count = sum(1 for item in findings if item.severity == "high")
    medium_count = sum(1 for item in findings if item.severity == "medium")
    low_count = sum(1 for item in findings if item.severity == "low")
    approved = critical_count == 0 and high_count == 0

    return QualityReport(
        target=str(resolved),
        approved=approved,
        critical_count=critical_count,
        high_count=high_count,
        medium_count=medium_count,
        low_count=low_count,
        scanned_files=len(py_files),
        findings=findings,
    )


def generate_pyproject_snippet(target_version: str = "py310") -> str:
    """Gera trecho canonico de `pyproject.toml` para Ruff, Mypy e Pytest.

    Args:
        target_version: Versao alvo do Python no formato Ruff (ex.: 'py310').

    Returns:
        Bloco TOML formatado pronto para inclusao em `pyproject.toml`.

    Raises:
        ValueError: Se `target_version` nao estiver entre as versoes suportadas.
    """
    if target_version not in SUPPORTED_TARGET_VERSIONS:
        supported = ", ".join(SUPPORTED_TARGET_VERSIONS)
        raise ValueError(
            f"Versao alvo invalida '{target_version}'. Use uma de: {supported}."
        )

    py_minor = f"{target_version[2]}.{target_version[3:]}"
    return (
        "[tool.ruff]\n"
        "line-length = 88\n"
        f'target-version = "{target_version}"\n'
        "\n"
        "[tool.ruff.lint]\n"
        'select = ["E", "F", "I", "D", "W", "UP", "B014", "BLE001"]\n'
        'ignore = ["D203", "D213"]\n'
        "\n"
        "[tool.ruff.lint.pydocstyle]\n"
        'convention = "google"\n'
        "\n"
        "[tool.mypy]\n"
        f'python_version = "{py_minor}"\n'
        "warn_return_any = true\n"
        "warn_unused_configs = true\n"
        "disallow_untyped_defs = true\n"
        "check_untyped_defs = true\n"
        "\n"
        "[tool.pytest.ini_options]\n"
        'minversion = "8.0"\n'
        'addopts = "-ra -q"\n'
        'testpaths = ["tests"]\n'
        'pythonpath = ["src"]\n'
    )


def format_report_markdown(report: QualityReport) -> str:
    """Formata o resultado de `QualityReport` em tabela Markdown objetiva.

    Args:
        report: Relatorio retornado por `audit_project`.

    Returns:
        Texto Markdown com resumo executivo e tabela de achados por severidade.
    """
    status = "APROVADO" if report.approved else "REPROVADO"
    lines = [
        f"# Auditoria de Qualidade Python ({status})",
        "",
        f"- **Alvo:** `{report.target}`",
        f"- **Arquivos Python analisados:** {report.scanned_files}",
        (
            f"- **Resumo:** {report.critical_count} criticos, "
            f"{report.high_count} altos, {report.medium_count} medios, "
            f"{report.low_count} baixos"
        ),
        "",
    ]

    if not report.findings:
        lines.append("Nenhum desvio detectado nas regras PQA-001..PQA-008.")
        return "\n".join(lines) + "\n"

    lines.extend(
        [
            "| Severidade | Regra | Local | Diagnostico |",
            "| :--- | :--- | :--- | :--- |",
        ]
    )
    for finding in report.findings:
        location = (
            f"`{finding.path}:{finding.line}`"
            if finding.line is not None
            else f"`{finding.path}`"
        )
        lines.append(
            f"| {finding.severity} | `{finding.rule_id}` | "
            f"{location} | {finding.message} |"
        )
    return "\n".join(lines) + "\n"


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser de argumentos da CLI `quality_audit_cli`.

    Returns:
        Instancia configurada de `argparse.ArgumentParser`.
    """
    parser = argparse.ArgumentParser(
        prog="quality_audit_cli",
        description=(
            "Auditoria deterministica de qualidade Python 3.10+ (toolchain Astral)."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit_parser = subparsers.add_parser(
        "audit",
        help="Audita configuracao pyproject.toml, excecoes, docstrings e testes.",
    )
    audit_parser.add_argument(
        "repo_dir",
        type=Path,
        help="Caminho do repositorio ou pacote Python alvo.",
    )
    audit_parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emite o relatorio estruturado em formato JSON.",
    )

    config_parser = subparsers.add_parser(
        "config",
        help="Emite bloco canonico de Ruff (BLE001/B014/Google), Mypy e Pytest.",
    )
    config_parser.add_argument(
        "--target-version",
        default="py310",
        choices=SUPPORTED_TARGET_VERSIONS,
        help="Versao minima de Python suportada (padrao: py310).",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada principal da CLI de auditoria Python.

    Args:
        argv: Lista opcional de argumentos; usa `sys.argv[1:]` quando omitida.

    Returns:
        Codigo de saida da execucao (0, 1 ou 2).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "config":
        try:
            sys.stdout.write(generate_pyproject_snippet(args.target_version))
        except ValueError as err:
            sys.stderr.write(f"Erro: {err}\n")
            return 2
        return 0

    try:
        report = audit_project(args.repo_dir)
    except (NotADirectoryError, OSError) as err:
        sys.stderr.write(f"Erro: {err}\n")
        return 2

    if args.as_json:
        payload = json.dumps(asdict(report), ensure_ascii=False, indent=2)
        sys.stdout.write(payload + "\n")
    else:
        sys.stdout.write(format_report_markdown(report))

    return 0 if report.approved else 1


if __name__ == "__main__":
    raise SystemExit(main())
