#!/usr/bin/env python3
"""CLI deterministica de portoes operacionais para a skill sdd-pipeline.

Utiliza exclusivamente a biblioteca padrao do Python 3.10+.

Subcomandos:
    preflight <repo_dir> [--json]
    impact <repo_dir> <target_path> [--json]
    diff-guard <repo_dir> [--staged] [--json]

Codigos de saida:
    0: Portao aprovado ou coleta factual concluida sem bloqueios.
    1: Achado bloqueante ('critical' ou 'high') ou pre-requisito ausente.
    2: Erro de uso, argumentos invalidos, caminho inexistente ou repo Git invalido.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

MANDATORY_ARTIFACTS = ("docs/spec.md", "docs/tasks.md", "AGENTS.md")
OPTIONAL_ARTIFACTS = ("docs/decisions.md", "pyproject.toml", "package.json")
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
CODE_EXTENSIONS = frozenset(
    {".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rs"}
)
JS_TS_EXTENSIONS = frozenset({".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"})
BROAD_EXCEPTION_NAMES = frozenset({"BaseException", "Exception"})
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

MAX_FUNCTION_LINES = 60
MAX_NESTING_DEPTH = 4

CHECKLIST_RE = re.compile(r"^\s*[-*]\s+\[([ xX])\]\s+(.+?)\s*$")
DIFF_FILE_RE = re.compile(r"^\+\+\+\s+b/(.+)$")
DIFF_HUNK_RE = re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+(\d+)(?:,\d+)?\s+@@")
JS_EXPORT_RE = re.compile(
    r"^\s*export\s+(?:default\s+)?(?:async\s+)?"
    r"(?:function|class|const|let|type|interface)\s+([A-Za-z_$][A-Za-z0-9_$]*)",
    re.MULTILINE,
)

BLOCKED_DIR_PREFIXES = (
    "data/",
    "scratch/",
    ".venv/",
    "venv/",
    "node_modules/",
    "__pycache__/",
    ".pytest_cache/",
    ".ruff_cache/",
    ".mypy_cache/",
)
ALLOWED_ENV_NAMES = frozenset({".env.example", ".env.sample", ".env.template"})
BLOCKED_SUFFIXES = frozenset({".pem", ".key", ".p12", ".pfx", ".pyc"})

SECRET_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "Cabecalho de chave privada detectado no diff",
        re.compile(r"-----" + r"BEGIN\s+(?:[A-Z]+\s+)?PRIVATE\s+KEY-----"),
    ),
    (
        "Token GitHub ou OpenAI de alta entropia detectado no diff",
        re.compile(
            r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|"
            r"sk-[A-Za-z0-9]{20,}|"
            r"AKIA[0-9A-Z]{16})\b"
        ),
    ),
    (
        "Credencial ou segredo literal atribuido em codigo",
        re.compile(
            r"""(?i)\b(?:api_key|secret_key|access_token|private_key|password)\s*[:=]\s*["'][^"'\s]{12,}["']"""
        ),
    ),
)

DEBUG_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "Chamada breakpoint() residual em codigo de producao",
        re.compile(r"\bbreakpoint\s*\("),
    ),
    (
        "Chamada pdb/ipdb set_trace() residual em codigo de producao",
        re.compile(r"\bi?pdb\.set_trace\s*\("),
    ),
    (
        "Chamada console.log() residual em codigo de producao",
        re.compile(r"\bconsole\.log\s*\("),
    ),
)

NESTING_NODES = (
    ast.If,
    ast.For,
    ast.AsyncFor,
    ast.While,
    ast.With,
    ast.AsyncWith,
    ast.Try,
)


@dataclass(frozen=True)
class GateFinding:
    """Apontamento individual gerado por um portao deterministico do SDD.

    Attributes:
        rule_id: Codigo identificador da regra (ex.: 'SDD-SEC-001').
        severity: Severidade ('critical', 'high', 'medium' ou 'low').
        message: Descricao objetiva do problema detectado.
        path: Caminho relativo POSIX do arquivo relacionado.
        line: Numero da linha quando aplicavel.
    """

    rule_id: str
    severity: str
    message: str
    path: str = "."
    line: int | None = None


@dataclass(frozen=True)
class TaskItem:
    """Representa um item de checklist extraido de `docs/tasks.md`.

    Attributes:
        line: Numero da linha (1-based) em `docs/tasks.md`.
        done: True quando marcado como `[x]` ou `[X]`.
        title: Texto descritivo da fatia vertical.
    """

    line: int
    done: bool
    title: str


@dataclass
class PreflightReport:
    """Resultado consolidado do subcomando `preflight`.

    Attributes:
        target: Caminho absoluto do repositorio inspecionado.
        approved: True quando os tres artefatos obrigatorios estao validos.
        artifacts: Mapa de existencia e tamanho (em bytes) dos artefatos obrigatorios.
        optional_artifacts: Mapa de existencia dos artefatos complementares.
        total_tasks: Quantidade total de tarefas de checklist em `docs/tasks.md`.
        completed_tasks: Quantidade de tarefas concluidas `[x]`.
        pending_tasks: Quantidade de tarefas pendentes `[ ]`.
        next_slice: Proxima fatia vertical pendente selecionada ou None.
        recommended_skill: Skill recomendada quando faltam artefatos base ou None.
        findings: Lista de apontamentos bloqueantes ou informativos.
    """

    target: str
    approved: bool
    artifacts: dict[str, dict[str, Any]]
    optional_artifacts: dict[str, bool]
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    next_slice: TaskItem | None
    recommended_skill: str | None = None
    findings: list[GateFinding] = field(default_factory=list)


@dataclass
class ImpactReport:
    """Resultado da coleta factual pre-edicao do subcomando `impact`.

    Attributes:
        target_repo: Caminho absoluto do repositorio inspecionado.
        target_path: Caminho relativo POSIX do arquivo alvo.
        exists: Indica se o arquivo alvo ja existe no repositorio.
        module_candidates: Identificadores de modulo derivados do caminho alvo.
        public_symbols: Funcoes, classes ou exports publicos encontrados no alvo.
        importers: Arquivos do repositorio que importam ou referenciam o alvo.
        duplicate_stem_files: Outros arquivos de producao com o mesmo nome base.
    """

    target_repo: str
    target_path: str
    exists: bool
    module_candidates: list[str]
    public_symbols: list[str]
    importers: list[str]
    duplicate_stem_files: list[str]


@dataclass
class DiffGuardReport:
    """Resultado consolidado do subcomando `diff-guard`.

    Attributes:
        target: Caminho absoluto do repositorio Git inspecionado.
        staged_only: Indica se a inspecao analisou apenas mudancas no stage.
        approved: True quando nao existem achados 'critical' ou 'high'.
        changed_files: Lista ordenada de arquivos alterados ou nao rastreados.
        critical_count: Quantidade de achados criticos.
        high_count: Quantidade de achados altos.
        medium_count: Quantidade de achados medios.
        low_count: Quantidade de achados baixos.
        findings: Lista ordenada de apontamentos detectados.
    """

    target: str
    staged_only: bool
    approved: bool
    changed_files: list[str]
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    findings: list[GateFinding] = field(default_factory=list)


def _is_ignored_path(rel_path: Path) -> bool:
    """Verifica se algum segmento do caminho pertence a diretorios ignorados.

    Args:
        rel_path: Caminho relativo a raiz do repositorio.

    Returns:
        True quando o caminho deve ser ignorado na varredura.
    """
    return any(part in IGNORED_DIRS for part in rel_path.parts)


def _is_test_path(rel_posix: str) -> bool:
    """Identifica se o caminho relativo pertence a suite de testes.

    Args:
        rel_posix: Caminho relativo em formato POSIX.

    Returns:
        True quando o caminho representa arquivo de teste.
    """
    lowered = rel_posix.lower()
    parts = Path(lowered).parts
    filename = Path(lowered).name
    return (
        "tests" in parts
        or "__tests__" in parts
        or filename.startswith("test_")
        or ".test." in filename
        or ".spec." in filename
    )


def _sort_findings(findings: list[GateFinding]) -> list[GateFinding]:
    """Ordena apontamentos por severidade, arquivo e linha.

    Args:
        findings: Lista nao ordenada de apontamentos.

    Returns:
        Nova lista ordenada de forma deterministica.
    """
    return sorted(
        findings,
        key=lambda item: (
            SEVERITY_ORDER.get(item.severity, 99),
            item.path,
            item.line or 0,
            item.rule_id,
        ),
    )


def parse_tasks_markdown(content: str) -> list[TaskItem]:
    """Extrai itens de checklist Markdown (`[ ]` / `[x]`) de `docs/tasks.md`.

    Args:
        content: Texto completo do arquivo `docs/tasks.md`.

    Returns:
        Lista ordenada de itens de checklist detectados.
    """
    tasks: list[TaskItem] = []
    for idx, line in enumerate(content.splitlines(), start=1):
        match = CHECKLIST_RE.match(line)
        if not match:
            continue
        mark, title = match.group(1), match.group(2)
        tasks.append(TaskItem(line=idx, done=mark.lower() == "x", title=title))
    return tasks


def run_preflight(repo_dir: Path) -> PreflightReport:
    """Executa a validacao de pre-requisitos da Fase 1 (`PLAN`).

    Args:
        repo_dir: Diretorio raiz do repositorio alvo.

    Returns:
        Relatorio estruturado com status dos artefatos e proxima fatia pendente.

    Raises:
        FileNotFoundError: Se `repo_dir` nao existir ou nao for um diretorio.
    """
    resolved = repo_dir.resolve()
    if not resolved.is_dir():
        raise FileNotFoundError(f"Diretorio de repositorio inexistente: {resolved}")

    findings: list[GateFinding] = []
    artifacts: dict[str, dict[str, Any]] = {}

    for index, rel_path in enumerate(MANDATORY_ARTIFACTS, start=1):
        full_path = resolved / rel_path
        exists = full_path.is_file()
        content = ""
        if exists:
            content = full_path.read_text(encoding="utf-8", errors="replace")
        non_empty = bool(content.strip())
        artifacts[rel_path] = {
            "exists": exists,
            "non_empty": non_empty,
            "bytes": full_path.stat().st_size if exists else 0,
        }
        if not exists:
            findings.append(
                GateFinding(
                    rule_id=f"SDD-00{index}",
                    severity="critical",
                    message=f"Artefato obrigatorio ausente: '{rel_path}'.",
                    path=rel_path,
                )
            )
        elif not non_empty:
            findings.append(
                GateFinding(
                    rule_id=f"SDD-00{index}",
                    severity="high",
                    message=f"Artefato obrigatorio vazio: '{rel_path}'.",
                    path=rel_path,
                )
            )

    optional_artifacts = {
        rel_path: (resolved / rel_path).is_file() for rel_path in OPTIONAL_ARTIFACTS
    }

    tasks: list[TaskItem] = []
    tasks_file = resolved / "docs/tasks.md"
    if tasks_file.is_file():
        tasks = parse_tasks_markdown(
            tasks_file.read_text(encoding="utf-8", errors="replace")
        )
        if not tasks:
            findings.append(
                GateFinding(
                    rule_id="SDD-004",
                    severity="high",
                    message=(
                        "Nenhum item de checklist ('- [ ]' ou '- [x]') encontrado "
                        "em 'docs/tasks.md'."
                    ),
                    path="docs/tasks.md",
                )
            )

    completed = sum(1 for item in tasks if item.done)
    pending_items = [item for item in tasks if not item.done]
    next_slice = pending_items[0] if pending_items else None
    sorted_findings = _sort_findings(findings)
    approved = not any(
        item.severity in ("critical", "high") for item in sorted_findings
    )
    missing_base_artifacts = not (
        artifacts["docs/spec.md"]["exists"]
        and artifacts["docs/spec.md"]["non_empty"]
        and artifacts["AGENTS.md"]["exists"]
        and artifacts["AGENTS.md"]["non_empty"]
    )
    recommended_skill = "sdd-onboarding" if missing_base_artifacts else None

    return PreflightReport(
        target=str(resolved),
        approved=approved,
        artifacts=artifacts,
        optional_artifacts=optional_artifacts,
        total_tasks=len(tasks),
        completed_tasks=completed,
        pending_tasks=len(pending_items),
        next_slice=next_slice,
        recommended_skill=recommended_skill,
        findings=sorted_findings,
    )


def _derive_module_candidates(rel_path: Path) -> list[str]:
    """Deriva possiveis nomes de modulo a partir de um caminho relativo.

    Args:
        rel_path: Caminho relativo do arquivo alvo no repositorio.

    Returns:
        Lista ordenada e sem duplicatas de identificadores de modulo.
    """
    parts = list(rel_path.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]

    candidates: list[str] = []
    if parts:
        dotted = ".".join(parts)
        candidates.append(dotted)
        if parts[0] in ("src", "lib", "app") and len(parts) > 1:
            candidates.append(".".join(parts[1:]))
        if len(parts) > 1:
            candidates.append(parts[-1])

    stem = rel_path.stem
    if stem and stem != "__init__" and stem not in candidates:
        candidates.append(stem)

    return list(dict.fromkeys(candidates))


def _extract_public_symbols(target_file: Path) -> list[str]:
    """Extrai simbolos publicos (funcoes, classes ou exports) do arquivo alvo.

    Args:
        target_file: Caminho fisico do arquivo inspecionado.

    Returns:
        Lista de assinaturas ou nomes publicos encontrados.
    """
    if not target_file.is_file():
        return []

    source = target_file.read_text(encoding="utf-8", errors="replace")
    suffix = target_file.suffix.lower()

    if suffix == ".py":
        try:
            tree = ast.parse(source, filename=str(target_file))
        except SyntaxError:
            return []
        symbols: list[str] = []
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if not node.name.startswith("_"):
                    symbols.append(f"def {node.name}")
            elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                symbols.append(f"class {node.name}")
        return symbols

    if suffix in JS_TS_EXTENSIONS:
        return list(dict.fromkeys(JS_EXPORT_RE.findall(source)))

    return []


def _python_file_imports_target(
    source: str,
    full_modules: set[str],
    stem: str,
) -> bool:
    """Verifica via AST se um arquivo Python importa o modulo alvo.

    Args:
        source: Codigo-fonte do arquivo analisado.
        full_modules: Nomes qualificados possiveis do modulo alvo.
        stem: Nome base do arquivo alvo (sem extensao).

    Returns:
        True se houver importacao correspondente ao modulo alvo.
    """
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name in full_modules or any(
                    alias.name.endswith(f".{mod}") for mod in full_modules
                ):
                    return True
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            if module in full_modules or any(
                module.endswith(f".{mod}") for mod in full_modules
            ):
                return True
            if any(alias.name == stem for alias in node.names):
                return True
    return False


def run_impact(repo_dir: Path, target_path: str) -> ImpactReport:
    """Coleta fatos objetivos de impacto antes de editar ou criar um arquivo.

    Args:
        repo_dir: Diretorio raiz do repositorio alvo.
        target_path: Caminho relativo (ou absoluto dentro do repo) do arquivo alvo.

    Returns:
        Relatorio com simbolos publicos, consumidores e possiveis duplicatas.

    Raises:
        FileNotFoundError: Se `repo_dir` nao existir ou nao for um diretorio.
        ValueError: Se `target_path` apontar para fora de `repo_dir`.
    """
    resolved_repo = repo_dir.resolve()
    if not resolved_repo.is_dir():
        raise FileNotFoundError(
            f"Diretorio de repositorio inexistente: {resolved_repo}"
        )

    raw_target = Path(target_path)
    resolved_target = (
        raw_target.resolve()
        if raw_target.is_absolute()
        else (resolved_repo / raw_target).resolve()
    )
    try:
        rel_target = resolved_target.relative_to(resolved_repo)
    except ValueError as err:
        raise ValueError(
            f"O arquivo alvo '{target_path}' esta fora do repositorio "
            f"'{resolved_repo}'."
        ) from err

    rel_target_posix = rel_target.as_posix()
    exists = resolved_target.is_file()
    candidates = _derive_module_candidates(rel_target)
    full_modules = {c for c in candidates if "." in c or c == rel_target.stem}
    stem = rel_target.stem
    public_symbols = _extract_public_symbols(resolved_target)

    importers: list[str] = []
    duplicate_stems: list[str] = []
    js_pattern = re.compile(
        rf"""(?:from\s+["'][^"']*{re.escape(stem)}["']|require\(["'][^"']*{re.escape(stem)}["']\))"""
    )

    for file_path in sorted(resolved_repo.rglob("*")):
        if not file_path.is_file():
            continue
        rel = file_path.relative_to(resolved_repo)
        if _is_ignored_path(rel):
            continue
        rel_posix = rel.as_posix()
        if rel_posix == rel_target_posix:
            continue

        if (
            stem
            and stem != "__init__"
            and file_path.stem == stem
            and file_path.suffix == rel_target.suffix
            and not _is_test_path(rel_posix)
        ):
            duplicate_stems.append(rel_posix)

        if file_path.suffix.lower() not in CODE_EXTENSIONS:
            continue

        source = file_path.read_text(encoding="utf-8", errors="replace")
        if file_path.suffix.lower() == ".py":
            if _python_file_imports_target(source, full_modules, stem):
                importers.append(rel_posix)
        elif js_pattern.search(source) or rel_target_posix in source:
            importers.append(rel_posix)

    return ImpactReport(
        target_repo=str(resolved_repo),
        target_path=rel_target_posix,
        exists=exists,
        module_candidates=candidates,
        public_symbols=public_symbols,
        importers=sorted(importers),
        duplicate_stem_files=sorted(duplicate_stems),
    )


def _run_git(repo_dir: Path, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """Executa um comando Git somente leitura no repositorio alvo.

    Args:
        repo_dir: Diretorio raiz do repositorio Git.
        args: Argumentos passados ao executavel `git`.

    Returns:
        Resultado do processo Git com stdout, stderr e returncode.

    Raises:
        RuntimeError: Se o executavel `git` nao estiver disponivel no PATH.
    """
    try:
        return subprocess.run(
            ["git", "-C", str(repo_dir), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as err:
        raise RuntimeError(
            "Executavel 'git' nao encontrado no PATH do ambiente."
        ) from err


def _is_blocked_hygiene_path(rel_posix: str) -> bool:
    """Identifica caminhos sensiveis ou artefatos nao versionaveis.

    Args:
        rel_posix: Caminho relativo POSIX de um arquivo alterado.

    Returns:
        True quando o caminho viola o portao de higiene.
    """
    lowered = rel_posix.lower()
    name = Path(lowered).name
    if any(
        lowered.startswith(prefix) or f"/{prefix}" in lowered
        for prefix in BLOCKED_DIR_PREFIXES
    ):
        return True
    if name == ".env" or (name.startswith(".env.") and name not in ALLOWED_ENV_NAMES):
        return True
    return Path(lowered).suffix in BLOCKED_SUFFIXES


def _max_nesting_depth(node: ast.AST, current: int = 0) -> int:
    """Calcula a profundidade maxima de aninhamento de controle em um no AST.

    Args:
        node: No AST raiz (geralmente uma definicao de funcao).
        current: Profundidade acumulada no nivel atual.

    Returns:
        Profundidade maxima de blocos aninhados encontrada.
    """
    max_depth = current
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        next_depth = current + 1 if isinstance(child, NESTING_NODES) else current
        child_max = _max_nesting_depth(child, next_depth)
        if child_max > max_depth:
            max_depth = child_max
    return max_depth


def _extract_broad_exception_name(exc_type: ast.expr | None) -> str | None:
    """Identifica se o tipo capturado em `except` inclui excecao ampla proibida.

    Args:
        exc_type: No AST correspondente ao tipo declarado em `ast.ExceptHandler`.

    Returns:
        Nome da excecao ampla encontrada (`bare`, `Exception`, `BaseException`) ou None.
    """
    if exc_type is None:
        return "bare"
    if isinstance(exc_type, ast.Name) and exc_type.id in BROAD_EXCEPTION_NAMES:
        return exc_type.id
    if isinstance(exc_type, ast.Attribute) and exc_type.attr in BROAD_EXCEPTION_NAMES:
        return exc_type.attr
    if isinstance(exc_type, ast.Tuple):
        for elt in exc_type.elts:
            found = _extract_broad_exception_name(elt)
            if found is not None:
                return found
    return None


def _is_silenced_handler(body: list[ast.stmt]) -> bool:
    """Verifica se um bloco `except` apenas silencia a falha com `pass` ou `...`.

    Args:
        body: Lista de instrucoes no corpo do `ast.ExceptHandler`.

    Returns:
        True quando todas as instrucoes forem `pass` ou literal Ellipsis (`...`).
    """
    if not body:
        return True
    for stmt in body:
        if isinstance(stmt, ast.Pass):
            continue
        if (
            isinstance(stmt, ast.Expr)
            and isinstance(stmt.value, ast.Constant)
            and stmt.value.value is Ellipsis
        ):
            continue
        return False
    return True


def _node_intersects_lines(node: ast.AST, touched_lines: set[int] | None) -> bool:
    """Verifica se o intervalo de linhas de um no AST intercepta linhas tocadas.

    Args:
        node: No AST com `lineno` e opcionalmente `end_lineno`.
        touched_lines: Conjunto de linhas adicionadas/modificadas ou None (tudo).

    Returns:
        True se `touched_lines` for None ou se alguma linha tocada cair no no.
    """
    if touched_lines is None:
        return True
    start = getattr(node, "lineno", None)
    if start is None:
        return True
    end = getattr(node, "end_lineno", start) or start
    return any(start <= line <= end for line in touched_lines)


def _audit_python_health(
    file_path: Path,
    rel_posix: str,
    *,
    source: str | None = None,
    touched_lines: set[int] | None = None,
) -> list[GateFinding]:
    """Inspeciona saude estrutural local de um arquivo Python alterado.

    Args:
        file_path: Caminho absoluto do arquivo Python.
        rel_posix: Caminho relativo POSIX para reporte.
        source: Conteudo opcional ja carregado (ex.: indice staged via `git show`).
        touched_lines: Linhas tocadas no diff; quando None, audita o arquivo inteiro.

    Returns:
        Lista de apontamentos de excecoes amplas, funcoes longas ou aninhamento.
    """
    if not rel_posix.lower().endswith(".py"):
        return []
    if source is None:
        if not file_path.is_file():
            return []
        source = file_path.read_text(encoding="utf-8", errors="replace")

    try:
        tree = ast.parse(source, filename=rel_posix)
    except SyntaxError as err:
        return [
            GateFinding(
                rule_id="SDD-HLTH-000",
                severity="critical",
                message=f"Erro de sintaxe Python: {err.msg}",
                path=rel_posix,
                line=err.lineno,
            )
        ]

    findings: list[GateFinding] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler):
            if not _node_intersects_lines(node, touched_lines):
                continue
            broad = _extract_broad_exception_name(node.type)
            if broad == "bare":
                findings.append(
                    GateFinding(
                        rule_id="SDD-HLTH-001",
                        severity="high",
                        message=(
                            "Clausula 'except:' generica proibida; "
                            "capture excecao especifica."
                        ),
                        path=rel_posix,
                        line=node.lineno,
                    )
                )
            elif broad is not None:
                findings.append(
                    GateFinding(
                        rule_id="SDD-HLTH-001",
                        severity="high",
                        message=(
                            f"Captura ampla 'except {broad}' detectada; "
                            "restrinja ao dominio da operacao."
                        ),
                        path=rel_posix,
                        line=node.lineno,
                    )
                )
            elif _is_silenced_handler(node.body):
                findings.append(
                    GateFinding(
                        rule_id="SDD-HLTH-001",
                        severity="high",
                        message=(
                            "Excecao silenciada com 'pass'/'...' sem logging "
                            "ou propagacao com contexto."
                        ),
                        path=rel_posix,
                        line=node.lineno,
                    )
                )
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if not _node_intersects_lines(node, touched_lines):
                continue
            end_line = getattr(node, "end_lineno", None)
            if end_line is not None:
                span = end_line - node.lineno + 1
                if span > MAX_FUNCTION_LINES:
                    findings.append(
                        GateFinding(
                            rule_id="SDD-HLTH-002",
                            severity="medium",
                            message=(
                                f"Funcao '{node.name}' possui {span} linhas "
                                f"(limite recomendado: {MAX_FUNCTION_LINES})."
                            ),
                            path=rel_posix,
                            line=node.lineno,
                        )
                    )
            depth = _max_nesting_depth(node)
            if depth > MAX_NESTING_DEPTH:
                findings.append(
                    GateFinding(
                        rule_id="SDD-HLTH-003",
                        severity="medium",
                        message=(
                            f"Funcao '{node.name}' atingiu profundidade de "
                            f"aninhamento {depth} "
                            f"(limite recomendado: {MAX_NESTING_DEPTH})."
                        ),
                        path=rel_posix,
                        line=node.lineno,
                    )
                )

    return findings


def _extract_added_lines_by_file(diff_text: str) -> dict[str, set[int]]:
    """Mapeia cada arquivo alterado no unified diff para as linhas adicionadas.

    Args:
        diff_text: Saida textual de `git diff` ou `git diff --cached`.

    Returns:
        Dicionario `{caminho_posix: conjunto_de_linhas_adicionadas}`.
    """
    added_by_file: dict[str, set[int]] = {}
    current_file = ""
    current_line = 0

    for raw_line in diff_text.splitlines():
        file_match = DIFF_FILE_RE.match(raw_line)
        if file_match:
            current_file = file_match.group(1)
            continue

        hunk_match = DIFF_HUNK_RE.match(raw_line)
        if hunk_match:
            current_line = int(hunk_match.group(1))
            continue

        if (
            raw_line.startswith("+++")
            or raw_line.startswith("---")
            or raw_line.startswith("\\")
        ):
            continue

        if raw_line.startswith("+"):
            if current_file and current_line > 0:
                added_by_file.setdefault(current_file, set()).add(current_line)
            current_line += 1
        elif not raw_line.startswith("-"):
            current_line += 1

    return added_by_file


def _scan_unified_diff(diff_text: str) -> list[GateFinding]:
    """Varre linhas adicionadas em um unified diff por segredos e residuos de debug.

    Args:
        diff_text: Saida textual de `git diff` ou `git diff --cached`.

    Returns:
        Lista de apontamentos encontrados apenas nas linhas adicionadas (`+`).
    """
    findings: list[GateFinding] = []
    current_file = ""
    current_line = 0

    for raw_line in diff_text.splitlines():
        file_match = DIFF_FILE_RE.match(raw_line)
        if file_match:
            current_file = file_match.group(1)
            continue

        hunk_match = DIFF_HUNK_RE.match(raw_line)
        if hunk_match:
            current_line = int(hunk_match.group(1))
            continue

        if (
            raw_line.startswith("+++")
            or raw_line.startswith("---")
            or raw_line.startswith("\\")
        ):
            continue

        if raw_line.startswith("+"):
            added_code = raw_line[1:]
            is_test = _is_test_path(current_file)
            for message, pattern in SECRET_PATTERNS:
                if pattern.search(added_code):
                    findings.append(
                        GateFinding(
                            rule_id="SDD-SEC-002",
                            severity="critical",
                            message=message,
                            path=current_file or ".",
                            line=current_line or None,
                        )
                    )
            if not is_test:
                for message, pattern in DEBUG_PATTERNS:
                    if pattern.search(added_code):
                        findings.append(
                            GateFinding(
                                rule_id="SDD-HYG-001",
                                severity="high",
                                message=message,
                                path=current_file or ".",
                                line=current_line or None,
                            )
                        )
            current_line += 1
        elif not raw_line.startswith("-"):
            current_line += 1

    return findings


def run_diff_guard(repo_dir: Path, staged_only: bool = False) -> DiffGuardReport:
    """Executa o portao deterministico de review, seguranca e saude no diff Git.

    Args:
        repo_dir: Diretorio raiz do repositorio Git alvo.
        staged_only: Quando True, analisa somente mudancas em stage (`--cached`).

    Returns:
        Relatorio consolidado com achados de higiene, seguranca e saude local.

    Raises:
        FileNotFoundError: Se `repo_dir` nao existir ou nao for um diretorio.
        RuntimeError: Se `repo_dir` nao for um repositorio Git valido ou `git` falhar.
    """
    resolved = repo_dir.resolve()
    if not resolved.is_dir():
        raise FileNotFoundError(f"Diretorio de repositorio inexistente: {resolved}")

    git_check = _run_git(resolved, ("rev-parse", "--is-inside-work-tree"))
    if git_check.returncode != 0 or git_check.stdout.strip().lower() != "true":
        raise RuntimeError(f"Diretorio nao e um repositorio Git valido: {resolved}")

    changed_files: list[str] = []
    untracked_files: set[str] = set()
    if staged_only:
        names_res = _run_git(resolved, ("diff", "--cached", "--name-only"))
        changed_files = [
            line.strip().replace("\\", "/")
            for line in names_res.stdout.splitlines()
            if line.strip()
        ]
        diff_res = _run_git(resolved, ("diff", "--cached", "--unified=0"))
    else:
        status_res = _run_git(resolved, ("status", "--porcelain", "-uall"))
        for line in status_res.stdout.splitlines():
            if len(line) < 4:
                continue
            status_code = line[:2]
            raw_path = line[3:].strip().strip('"')
            if " -> " in raw_path:
                raw_path = raw_path.split(" -> ", 1)[1].strip().strip('"')
            if raw_path:
                norm_path = raw_path.replace("\\", "/")
                changed_files.append(norm_path)
                if status_code == "??":
                    untracked_files.add(norm_path)
        diff_res = _run_git(resolved, ("diff", "HEAD", "--unified=0"))
        if diff_res.returncode == 0:
            diff_stdout = diff_res.stdout
        else:
            cached_res = _run_git(resolved, ("diff", "--cached", "--unified=0"))
            work_res = _run_git(resolved, ("diff", "--unified=0"))
            diff_stdout = f"{cached_res.stdout}\n{work_res.stdout}"
    if staged_only:
        diff_stdout = diff_res.stdout

    changed_files = sorted(set(changed_files))
    added_by_file = _extract_added_lines_by_file(diff_stdout)
    findings: list[GateFinding] = []

    for rel_posix in changed_files:
        if _is_blocked_hygiene_path(rel_posix):
            findings.append(
                GateFinding(
                    rule_id="SDD-SEC-001",
                    severity="critical",
                    message=(
                        f"Caminho sensivel ou artefato nao versionavel detectado: "
                        f"'{rel_posix}'."
                    ),
                    path=rel_posix,
                )
            )
            continue

        if staged_only:
            show_res = _run_git(resolved, ("show", f":{rel_posix}"))
            if show_res.returncode != 0:
                continue
            findings.extend(
                _audit_python_health(
                    resolved / rel_posix,
                    rel_posix,
                    source=show_res.stdout,
                    touched_lines=added_by_file.get(rel_posix, set()),
                )
            )
        else:
            touched = (
                None
                if rel_posix in untracked_files
                else added_by_file.get(rel_posix, set())
            )
            findings.extend(
                _audit_python_health(
                    resolved / rel_posix,
                    rel_posix,
                    touched_lines=touched,
                )
            )

    findings.extend(_scan_unified_diff(diff_stdout))

    # Tambem inspeciona arquivos nao rastreados novos (exceto ignorados/bloqueados)
    if not staged_only:
        untracked = _run_git(
            resolved, ("ls-files", "--others", "--exclude-standard")
        )
        for rel_posix in sorted(
            line.strip().replace("\\", "/")
            for line in untracked.stdout.splitlines()
            if line.strip()
        ):
            if _is_blocked_hygiene_path(rel_posix):
                continue
            full_path = resolved / rel_posix
            if not full_path.is_file():
                continue
            text = full_path.read_text(encoding="utf-8", errors="replace")
            is_test = _is_test_path(rel_posix)
            for idx, line in enumerate(text.splitlines(), start=1):
                for message, pattern in SECRET_PATTERNS:
                    if pattern.search(line):
                        findings.append(
                            GateFinding(
                                rule_id="SDD-SEC-002",
                                severity="critical",
                                message=message,
                                path=rel_posix,
                                line=idx,
                            )
                        )
                if not is_test:
                    for message, pattern in DEBUG_PATTERNS:
                        if pattern.search(line):
                            findings.append(
                                GateFinding(
                                    rule_id="SDD-HYG-001",
                                    severity="high",
                                    message=message,
                                    path=rel_posix,
                                    line=idx,
                                )
                            )

    sorted_findings = _sort_findings(findings)
    critical_count = sum(1 for f in sorted_findings if f.severity == "critical")
    high_count = sum(1 for f in sorted_findings if f.severity == "high")
    medium_count = sum(1 for f in sorted_findings if f.severity == "medium")
    low_count = sum(1 for f in sorted_findings if f.severity == "low")
    approved = critical_count == 0 and high_count == 0

    return DiffGuardReport(
        target=str(resolved),
        staged_only=staged_only,
        approved=approved,
        changed_files=changed_files,
        critical_count=critical_count,
        high_count=high_count,
        medium_count=medium_count,
        low_count=low_count,
        findings=sorted_findings,
    )


def _format_preflight_text(report: PreflightReport) -> str:
    """Formata o relatorio de `preflight` em texto legivel para terminal.

    Args:
        report: Relatorio retornado por `run_preflight`.

    Returns:
        Texto formatado com status dos artefatos e proxima fatia.
    """
    status = "APROVADO" if report.approved else "BLOQUEADO"
    lines = [
        f"SDD Preflight [{status}] — {report.target}",
        (
            f"Tarefas em docs/tasks.md: {report.completed_tasks}/{report.total_tasks} "
            f"concluidas ({report.pending_tasks} pendentes)"
        ),
    ]
    if report.next_slice is not None:
        lines.append(
            f"Proxima fatia [L{report.next_slice.line}]: {report.next_slice.title}"
        )
    else:
        lines.append("Proxima fatia: nenhuma tarefa pendente encontrada.")
    for item in report.findings:
        lines.append(
            f"- [{item.severity.upper()}] {item.rule_id} ({item.path}): {item.message}"
        )
    if report.recommended_skill:
        lines.append(
            f"Acao recomendada: invoque a skill '{report.recommended_skill}' "
            "para preparar os artefatos base antes de retomar a 'sdd-pipeline'."
        )
    return "\n".join(lines)


def _format_impact_text(report: ImpactReport) -> str:
    """Formata o relatorio factual de `impact` em texto legivel.

    Args:
        report: Relatorio retornado por `run_impact`.

    Returns:
        Texto formatado com consumidores, simbolos e duplicatas.
    """
    lines = [
        f"SDD Impact — {report.target_path} (existe={report.exists})",
        f"Modulos derivados: {', '.join(report.module_candidates) or 'nenhum'}",
        f"Simbolos publicos ({len(report.public_symbols)}): "
        f"{', '.join(report.public_symbols) or 'nenhum'}",
        f"Consumidores/Importadores ({len(report.importers)}):",
    ]
    if report.importers:
        lines.extend(f"  - {imp}" for imp in report.importers)
    else:
        lines.append("  - nenhum encontrado")
    lines.append(
        f"Arquivos com mesmo nome base ({len(report.duplicate_stem_files)}): "
        f"{', '.join(report.duplicate_stem_files) or 'nenhum'}"
    )
    return "\n".join(lines)


def _format_diff_guard_text(report: DiffGuardReport) -> str:
    """Formata o relatorio de `diff-guard` em texto legivel.

    Args:
        report: Relatorio retornado por `run_diff_guard`.

    Returns:
        Texto formatado com contadores e achados ordenados.
    """
    status = "APROVADO" if report.approved else "BLOQUEADO"
    scope = "staged" if report.staged_only else "working-tree"
    lines = [
        f"SDD Diff Guard [{status}] ({scope}) — {report.target}",
        f"Arquivos inspecionados: {len(report.changed_files)}",
        (
            f"Achados: critical={report.critical_count}, high={report.high_count}, "
            f"medium={report.medium_count}, low={report.low_count}"
        ),
    ]
    for item in report.findings:
        loc = f"{item.path}:{item.line}" if item.line is not None else item.path
        lines.append(
            f"- [{item.severity.upper()}] {item.rule_id} ({loc}): {item.message}"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser de argumentos da CLI `sdd_gate_cli.py`.

    Returns:
        Instancia configurada de `argparse.ArgumentParser`.
    """
    parser = argparse.ArgumentParser(
        prog="sdd_gate_cli.py",
        description=(
            "Portoes deterministicos autocontidos para o protocolo sdd-pipeline."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    preflight_parser = subparsers.add_parser(
        "preflight",
        help="Valida artefatos obrigatorios e identifica a proxima fatia pendente.",
    )
    preflight_parser.add_argument("repo_dir", help="Caminho do repositorio alvo.")
    preflight_parser.add_argument(
        "--json", action="store_true", help="Emite a saida estruturada em JSON."
    )

    impact_parser = subparsers.add_parser(
        "impact",
        help=(
            "Coleta fatos de impacto (importadores, simbolos e duplicatas) "
            "antes de editar."
        ),
    )
    impact_parser.add_argument("repo_dir", help="Caminho do repositorio alvo.")
    impact_parser.add_argument(
        "target_path", help="Caminho relativo do arquivo alvo a editar ou criar."
    )
    impact_parser.add_argument(
        "--json", action="store_true", help="Emite a saida estruturada em JSON."
    )

    diff_parser = subparsers.add_parser(
        "diff-guard",
        help="Audita higiene, segredos, debug residual e saude estrutural no diff Git.",
    )
    diff_parser.add_argument("repo_dir", help="Caminho do repositorio Git alvo.")
    diff_parser.add_argument(
        "--staged",
        action="store_true",
        help="Inspeciona apenas alteracoes no stage (git diff --cached).",
    )
    diff_parser.add_argument(
        "--json", action="store_true", help="Emite a saida estruturada em JSON."
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada principal da CLI `sdd_gate_cli.py`.

    Args:
        argv: Lista opcional de argumentos de linha de comando.

    Returns:
        Codigo de saida POSIX (0 sucesso, 1 bloqueado, 2 erro de uso/ambiente).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "preflight":
            report = run_preflight(Path(args.repo_dir))
            if args.json:
                print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
            else:
                print(_format_preflight_text(report))
            return 0 if report.approved else 1

        if args.command == "impact":
            report = run_impact(Path(args.repo_dir), args.target_path)
            if args.json:
                print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
            else:
                print(_format_impact_text(report))
            return 0

        if args.command == "diff-guard":
            report = run_diff_guard(Path(args.repo_dir), staged_only=args.staged)
            if args.json:
                print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
            else:
                print(_format_diff_guard_text(report))
            return 0 if report.approved else 1
    except (FileNotFoundError, ValueError, RuntimeError, OSError) as err:
        print(f"Erro: {err}", file=sys.stderr)
        return 2

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
