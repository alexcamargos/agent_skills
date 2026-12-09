#!/usr/bin/env python3
"""CLI deterministica de onboarding SDD para projetos legados (brownfield).

Utiliza exclusivamente a biblioteca padrao do Python 3.10+.
Projetada para inventario somente-leitura, verificacao de rastreabilidade
codigo <-> especificacao e portao de handoff para a skill `sdd-pipeline`,
com foco em projetos Python e stack Web (HTML, CSS, JS/TS e frameworks comuns).

Subcomandos:
    inventory <repo_dir> [--top N] [--json]
    verify-traceability <repo_dir> [--spec docs/spec.md] [--json]
    handoff-check <repo_dir> [--spec docs/spec.md] [--json]

Codigos de saida:
    0: Coleta concluida ou portao aprovado sem achados bloqueantes.
    1: Achado bloqueante ('critical' ou 'high') detectado.
    2: Erro de uso, argumentos invalidos ou caminho inexistente.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

MANDATORY_SDD_ARTIFACTS = ("docs/spec.md", "docs/tasks.md", "AGENTS.md")
OPTIONAL_SDD_ARTIFACTS = ("docs/decisions.md",)

IGNORED_DIRS = frozenset(
    {
        ".git",
        ".hg",
        ".mypy_cache",
        ".next",
        ".nuxt",
        ".pytest_cache",
        ".ruff_cache",
        ".svelte-kit",
        ".venv",
        "__pycache__",
        "build",
        "coverage",
        "dist",
        "node_modules",
        "out",
        "scratch",
        "venv",
    }
)

PYTHON_EXTENSIONS = frozenset({".py"})
WEB_EXTENSIONS = frozenset(
    {
        ".html",
        ".htm",
        ".css",
        ".scss",
        ".sass",
        ".less",
        ".js",
        ".jsx",
        ".ts",
        ".tsx",
        ".mjs",
        ".cjs",
        ".vue",
        ".svelte",
        ".astro",
    }
)
CODE_EXTENSIONS = PYTHON_EXTENSIONS | WEB_EXTENSIONS

PYTHON_ENTRYPOINT_NAMES = frozenset(
    {
        "main.py",
        "app.py",
        "server.py",
        "manage.py",
        "wsgi.py",
        "asgi.py",
        "cli.py",
        "__main__.py",
    }
)
WEB_ENTRYPOINT_NAMES = frozenset(
    {
        "index.html",
        "main.js",
        "main.ts",
        "main.jsx",
        "main.tsx",
        "index.js",
        "index.ts",
        "index.jsx",
        "index.tsx",
        "app.js",
        "app.ts",
        "app.jsx",
        "app.tsx",
        "server.js",
        "server.ts",
    }
)

PYTHON_FRAMEWORKS: dict[str, tuple[str, ...]] = {
    "fastapi": ("fastapi",),
    "flask": ("flask",),
    "django": ("django",),
    "streamlit": ("streamlit",),
    "pydantic": ("pydantic",),
    "sqlalchemy": ("sqlalchemy",),
    "typer": ("typer",),
    "click": ("click",),
    "pytest": ("pytest",),
    "ruff": ("ruff",),
    "mypy": ("mypy",),
}

WEB_FRAMEWORKS: dict[str, tuple[str, ...]] = {
    "react": ("react", "react-dom"),
    "next.js": ("next",),
    "vue": ("vue",),
    "nuxt": ("nuxt",),
    "svelte": ("svelte",),
    "angular": ("@angular/core",),
    "astro": ("astro",),
    "vite": ("vite",),
    "tailwind": ("tailwindcss",),
    "express": ("express",),
    "fastify": ("fastify",),
    "typescript": ("typescript",),
    "vitest": ("vitest",),
    "jest": ("jest",),
    "playwright": ("@playwright/test", "playwright"),
    "cypress": ("cypress",),
    "eslint": ("eslint",),
    "prettier": ("prettier",),
}

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}

CHECKLIST_RE = re.compile(r"^\s*[-*]\s+\[([ xX])\]\s+(.+?)\s*$")
TRACE_REF_RE = re.compile(
    r"`([A-Za-z0-9_./-]+\.[A-Za-z0-9]+):(\d+)(?:-(\d+))?`"
)
CONFIDENCE_TAG_RE = re.compile(r"\[(ALTA|MEDIA|BAIXA)\]")
LACUNAS_HEADING_RE = re.compile(r"^#{1,4}\s+.*lacuna", re.IGNORECASE | re.MULTILINE)


@dataclass(frozen=True)
class OnboardingFinding:
    """Apontamento individual gerado pela CLI de onboarding SDD.

    Attributes:
        rule_id: Codigo identificador da regra (ex.: 'ONB-TRC-001').
        severity: Severidade ('critical', 'high', 'medium' ou 'low').
        message: Descricao objetiva do achado.
        path: Caminho relativo POSIX do arquivo relacionado.
        line: Numero da linha quando aplicavel.
    """

    rule_id: str
    severity: str
    message: str
    path: str = "."
    line: int | None = None


@dataclass(frozen=True)
class HotspotFile:
    """Representa um arquivo de codigo relevante pelo volume de linhas.

    Attributes:
        path: Caminho relativo POSIX do arquivo.
        lines: Total de linhas do arquivo.
        stack: Familia do arquivo ('python' ou 'web').
    """

    path: str
    lines: int
    stack: str


@dataclass(frozen=True)
class DirectorySummary:
    """Resumo agregado de um diretorio de primeiro nivel do repositorio.

    Attributes:
        name: Nome do diretorio de topo (ou '.' para arquivos na raiz).
        code_files: Quantidade de arquivos de codigo Python/Web.
        test_files: Quantidade de arquivos de teste identificados.
        total_lines: Soma de linhas nos arquivos de codigo do diretorio.
    """

    name: str
    code_files: int
    test_files: int
    total_lines: int


@dataclass
class InventoryReport:
    """Resultado consolidado do subcomando `inventory` (Fase 1 - RECON).

    Attributes:
        target: Caminho absoluto do repositorio inspecionado.
        stacks: Familias de tecnologia detectadas (ex.: ['python', 'web']).
        python_frameworks: Frameworks e ferramentas Python detectados.
        web_frameworks: Frameworks e ferramentas Web detectados.
        config_files: Arquivos de configuracao e manifesto encontrados na raiz.
        entrypoints: Pontos de entrada candidatos identificados.
        candidate_commands: Comandos candidatos de build, lint, tipo e teste.
        extension_counts: Contagem de arquivos de codigo por extensao.
        total_code_files: Total de arquivos de codigo Python/Web.
        total_test_files: Total de arquivos de teste identificados.
        total_code_lines: Soma aproximada de linhas de codigo Python/Web.
        directories: Resumo por diretorio de topo para orientar fatiamento.
        hotspots: Maiores arquivos de codigo ordenados por numero de linhas.
        sdd_artifacts: Mapa de existencia dos artefatos SDD no repositorio.
        recommended_mode: Estrategia sugerida ('completo' ou 'incremental').
    """

    target: str
    stacks: list[str]
    python_frameworks: list[str]
    web_frameworks: list[str]
    config_files: list[str]
    entrypoints: list[str]
    candidate_commands: list[str]
    extension_counts: dict[str, int]
    total_code_files: int
    total_test_files: int
    total_code_lines: int
    directories: list[DirectorySummary]
    hotspots: list[HotspotFile]
    sdd_artifacts: dict[str, bool]
    recommended_mode: str


@dataclass
class TraceabilityReport:
    """Resultado consolidado do subcomando `verify-traceability`.

    Attributes:
        target: Caminho absoluto do repositorio inspecionado.
        spec_path: Caminho relativo POSIX da especificacao auditada.
        approved: True quando nao existem achados 'critical' ou 'high'.
        total_references: Total de referencias `arquivo:linha` encontradas.
        valid_references: Quantidade de referencias validas no repositorio.
        confidence_counts: Contagem das tags `[ALTA]`, `[MEDIA]` e `[BAIXA]`.
        findings: Lista ordenada de apontamentos detectados.
    """

    target: str
    spec_path: str
    approved: bool
    total_references: int
    valid_references: int
    confidence_counts: dict[str, int]
    findings: list[OnboardingFinding] = field(default_factory=list)


@dataclass
class HandoffReport:
    """Resultado consolidado do subcomando `handoff-check` (Fase 5).

    Attributes:
        target: Caminho absoluto do repositorio inspecionado.
        approved: True quando o repositorio esta pronto para a `sdd-pipeline`.
        artifacts: Mapa de existencia, preenchimento e tamanho dos artefatos SDD.
        optional_artifacts: Mapa de existencia dos artefatos opcionais.
        total_tasks: Total de itens de checklist em `docs/tasks.md`.
        pending_tasks: Quantidade de fatias pendentes `[ ]` em `docs/tasks.md`.
        traceability: Resumo da verificacao de rastreabilidade da spec ou None.
        findings: Lista ordenada de apontamentos bloqueantes ou informativos.
    """

    target: str
    approved: bool
    artifacts: dict[str, dict[str, Any]]
    optional_artifacts: dict[str, bool]
    total_tasks: int
    pending_tasks: int
    traceability: TraceabilityReport | None
    findings: list[OnboardingFinding] = field(default_factory=list)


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
        True quando o caminho representa arquivo de teste Python ou Web.
    """
    lowered = rel_posix.lower()
    parts = Path(lowered).parts
    filename = Path(lowered).name
    return (
        "tests" in parts
        or "test" in parts
        or "__tests__" in parts
        or "e2e" in parts
        or filename.startswith("test_")
        or filename.endswith("_test.py")
        or ".test." in filename
        or ".spec." in filename
    )


def _sort_findings(findings: list[OnboardingFinding]) -> list[OnboardingFinding]:
    """Ordena apontamentos por severidade, arquivo, linha e regra.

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


def _count_lines(file_path: Path) -> int:
    """Conta o numero de linhas de um arquivo texto com seguranca de encoding.

    Args:
        file_path: Caminho absoluto do arquivo.

    Returns:
        Total de linhas do arquivo.
    """
    text = file_path.read_text(encoding="utf-8", errors="replace")
    if not text:
        return 0
    return len(text.splitlines())


def _detect_python_frameworks(repo_dir: Path) -> tuple[list[str], list[str]]:
    """Detecta frameworks Python e comandos candidatos a partir de manifestos.

    Args:
        repo_dir: Diretorio raiz do repositorio.

    Returns:
        Tupla contendo `(frameworks_detectados, comandos_candidatos)`.
    """
    manifest_chunks: list[str] = []
    for name in ("pyproject.toml", "setup.py", "setup.cfg", "Pipfile"):
        candidate = repo_dir / name
        if candidate.is_file():
            manifest_chunks.append(
                candidate.read_text(encoding="utf-8", errors="replace").lower()
            )
    for req_file in sorted(repo_dir.glob("requirements*.txt")):
        if req_file.is_file():
            manifest_chunks.append(
                req_file.read_text(encoding="utf-8", errors="replace").lower()
            )

    combined = "\n".join(manifest_chunks)
    detected: list[str] = []
    for label, keywords in PYTHON_FRAMEWORKS.items():
        if any(
            re.search(rf"(?<![a-z0-9_-]){re.escape(kw)}(?![a-z0-9_-])", combined)
            for kw in keywords
        ):
            detected.append(label)

    commands: list[str] = []
    uses_uv = (repo_dir / "uv.lock").is_file() or (
        repo_dir / "pyproject.toml"
    ).is_file()
    prefix = "uv run " if uses_uv else ""
    if "pytest" in detected:
        commands.append(f"{prefix}pytest")
    if "ruff" in detected:
        commands.append(f"{prefix}ruff check .")
    if "mypy" in detected:
        commands.append(f"{prefix}mypy .")

    return sorted(detected), commands


def _detect_web_frameworks(repo_dir: Path) -> tuple[list[str], list[str], list[str]]:
    """Detecta frameworks Web, scripts e entrypoints declarados em `package.json`.

    Args:
        repo_dir: Diretorio raiz do repositorio.

    Returns:
        Tupla `(frameworks_detectados, comandos_candidatos, entrypoints_manifesto)`.
    """
    pkg_path = repo_dir / "package.json"
    detected: set[str] = set()
    commands: list[str] = []
    entrypoints: list[str] = []

    if pkg_path.is_file():
        raw_text = pkg_path.read_text(encoding="utf-8", errors="replace")
        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError:
            data = {}

        if isinstance(data, dict):
            deps: set[str] = set()
            for key in ("dependencies", "devDependencies", "peerDependencies"):
                section = data.get(key)
                if isinstance(section, dict):
                    deps.update(str(dep).lower() for dep in section)

            for label, packages in WEB_FRAMEWORKS.items():
                if any(pkg in deps for pkg in packages):
                    detected.add(label)

            runner = "npm run"
            if (repo_dir / "pnpm-lock.yaml").is_file():
                runner = "pnpm"
            elif (repo_dir / "yarn.lock").is_file():
                runner = "yarn"
            elif (repo_dir / "bun.lockb").is_file() or (
                repo_dir / "bun.lock"
            ).is_file():
                runner = "bun run"

            scripts = data.get("scripts")
            if isinstance(scripts, dict):
                for script_name in (
                    "test",
                    "test:unit",
                    "test:e2e",
                    "lint",
                    "typecheck",
                    "check",
                    "build",
                ):
                    if script_name in scripts:
                        commands.append(f"{runner} {script_name}")

            main_field = data.get("main")
            if isinstance(main_field, str) and main_field.strip():
                entrypoints.append(main_field.strip())

    if (repo_dir / "tsconfig.json").is_file():
        detected.add("typescript")
    if any(repo_dir.glob("vite.config.*")):
        detected.add("vite")
    if any(repo_dir.glob("next.config.*")):
        detected.add("next.js")
    if any(repo_dir.glob("tailwind.config.*")):
        detected.add("tailwind")

    return sorted(detected), commands, entrypoints


def run_inventory(repo_dir: Path, *, top_hotspots: int = 10) -> InventoryReport:
    """Executa reconhecimento somente-leitura da superficie do repositorio.

    Args:
        repo_dir: Diretorio raiz do repositorio legado alvo.
        top_hotspots: Quantidade maxima de arquivos hotspot no relatorio.

    Returns:
        Relatorio estruturado com stacks, entrypoints, diretorios e hotspots.

    Raises:
        FileNotFoundError: Se `repo_dir` nao existir ou nao for um diretorio.
    """
    resolved = repo_dir.resolve()
    if not resolved.is_dir():
        raise FileNotFoundError(f"Diretorio de repositorio inexistente: {resolved}")

    py_frameworks, py_commands = _detect_python_frameworks(resolved)
    web_frameworks, web_commands, pkg_entrypoints = _detect_web_frameworks(resolved)

    config_candidates = (
        "pyproject.toml",
        "requirements.txt",
        "setup.py",
        "uv.lock",
        "package.json",
        "tsconfig.json",
        "vite.config.ts",
        "vite.config.js",
        "next.config.js",
        "next.config.mjs",
        "next.config.ts",
        "tailwind.config.js",
        "tailwind.config.ts",
        "Dockerfile",
        "docker-compose.yml",
    )
    config_files = [
        name for name in config_candidates if (resolved / name).is_file()
    ]

    ext_counter: Counter[str] = Counter()
    dir_stats: dict[str, list[int]] = {}
    hotspots: list[HotspotFile] = []
    entrypoints: list[str] = list(pkg_entrypoints)
    total_code_files = 0
    total_test_files = 0
    total_code_lines = 0
    has_python = bool(py_frameworks)
    has_web = bool(web_frameworks)

    for file_path in sorted(resolved.rglob("*")):
        if not file_path.is_file():
            continue
        rel = file_path.relative_to(resolved)
        if _is_ignored_path(rel):
            continue

        suffix = file_path.suffix.lower()
        if suffix not in CODE_EXTENSIONS:
            continue

        rel_posix = rel.as_posix()
        top_dir = rel.parts[0] if len(rel.parts) > 1 else "."
        stats = dir_stats.setdefault(top_dir, [0, 0, 0])

        is_py = suffix in PYTHON_EXTENSIONS
        if is_py:
            has_python = True
        else:
            has_web = True

        ext_counter[suffix] += 1
        lines = _count_lines(file_path)
        is_test = _is_test_path(rel_posix)

        if is_test:
            total_test_files += 1
            stats[1] += 1
        else:
            total_code_files += 1
            total_code_lines += lines
            stats[0] += 1
            stats[2] += lines
            hotspots.append(
                HotspotFile(
                    path=rel_posix,
                    lines=lines,
                    stack="python" if is_py else "web",
                )
            )
            name_lower = file_path.name.lower()
            if (is_py and name_lower in PYTHON_ENTRYPOINT_NAMES) or (
                not is_py
                and name_lower in WEB_ENTRYPOINT_NAMES
                and len(rel.parts) <= 3
            ):
                entrypoints.append(rel_posix)

    stacks: list[str] = []
    if has_python:
        stacks.append("python")
    if has_web:
        stacks.append("web")

    directories = [
        DirectorySummary(
            name=name,
            code_files=counts[0],
            test_files=counts[1],
            total_lines=counts[2],
        )
        for name, counts in sorted(
            dir_stats.items(),
            key=lambda pair: (-pair[1][2], pair[0]),
        )
    ]

    sorted_hotspots = sorted(
        hotspots,
        key=lambda item: (-item.lines, item.path),
    )[: max(1, top_hotspots)]

    sdd_artifacts = {
        rel_path: (resolved / rel_path).is_file()
        for rel_path in (*MANDATORY_SDD_ARTIFACTS, *OPTIONAL_SDD_ARTIFACTS)
    }

    recommended_mode = (
        "incremental"
        if total_code_files > 25 or total_code_lines > 4000
        else "completo"
    )

    candidate_commands = list(dict.fromkeys([*py_commands, *web_commands]))

    return InventoryReport(
        target=str(resolved),
        stacks=stacks,
        python_frameworks=py_frameworks,
        web_frameworks=web_frameworks,
        config_files=config_files,
        entrypoints=list(dict.fromkeys(entrypoints)),
        candidate_commands=candidate_commands,
        extension_counts=dict(sorted(ext_counter.items())),
        total_code_files=total_code_files,
        total_test_files=total_test_files,
        total_code_lines=total_code_lines,
        directories=directories,
        hotspots=sorted_hotspots,
        sdd_artifacts=sdd_artifacts,
        recommended_mode=recommended_mode,
    )


def run_verify_traceability(
    repo_dir: Path,
    *,
    spec_rel_path: str = "docs/spec.md",
) -> TraceabilityReport:
    """Valida referencias `arquivo:linha` e tags de confianca em `docs/spec.md`.

    Args:
        repo_dir: Diretorio raiz do repositorio alvo.
        spec_rel_path: Caminho relativo da especificacao a auditar.

    Returns:
        Relatorio com contagem de referencias validas, tags e apontamentos.

    Raises:
        FileNotFoundError: Se `repo_dir` nao existir ou nao for um diretorio.
    """
    resolved = repo_dir.resolve()
    if not resolved.is_dir():
        raise FileNotFoundError(f"Diretorio de repositorio inexistente: {resolved}")

    spec_file = (resolved / spec_rel_path).resolve()
    findings: list[OnboardingFinding] = []
    confidence_counts = {"ALTA": 0, "MEDIA": 0, "BAIXA": 0}

    try:
        normalized_spec = spec_file.relative_to(resolved).as_posix()
    except ValueError:
        normalized_spec = spec_rel_path

    if not spec_file.is_file():
        findings.append(
            OnboardingFinding(
                rule_id="ONB-TRC-000",
                severity="critical",
                message=f"Especificacao nao encontrada: '{normalized_spec}'.",
                path=normalized_spec,
            )
        )
        return TraceabilityReport(
            target=str(resolved),
            spec_path=normalized_spec,
            approved=False,
            total_references=0,
            valid_references=0,
            confidence_counts=confidence_counts,
            findings=findings,
        )

    content = spec_file.read_text(encoding="utf-8", errors="replace")
    for tag in CONFIDENCE_TAG_RE.findall(content):
        confidence_counts[tag] += 1

    total_refs = 0
    valid_refs = 0
    line_cache: dict[Path, int] = {}

    for line_no, line_text in enumerate(content.splitlines(), start=1):
        for match in TRACE_REF_RE.finditer(line_text):
            total_refs += 1
            ref_path_str = match.group(1)
            start_line = int(match.group(2))
            end_line = int(match.group(3)) if match.group(3) else start_line

            candidate = (resolved / ref_path_str).resolve()
            try:
                candidate.relative_to(resolved)
            except ValueError:
                findings.append(
                    OnboardingFinding(
                        rule_id="ONB-TRC-001",
                        severity="high",
                        message=(
                            f"Referencia aponta para fora do repositorio: "
                            f"'{ref_path_str}'."
                        ),
                        path=normalized_spec,
                        line=line_no,
                    )
                )
                continue

            if not candidate.is_file():
                findings.append(
                    OnboardingFinding(
                        rule_id="ONB-TRC-001",
                        severity="high",
                        message=(
                            f"Arquivo referenciado nao existe: '{ref_path_str}'."
                        ),
                        path=normalized_spec,
                        line=line_no,
                    )
                )
                continue

            if candidate not in line_cache:
                line_cache[candidate] = _count_lines(candidate)
            max_lines = line_cache[candidate]

            if start_line < 1 or end_line < start_line or end_line > max_lines:
                findings.append(
                    OnboardingFinding(
                        rule_id="ONB-TRC-002",
                        severity="high",
                        message=(
                            f"Intervalo de linhas invalido em '{ref_path_str}:"
                            f"{start_line}"
                            + (f"-{end_line}" if match.group(3) else "")
                            + f"' (arquivo possui {max_lines} linhas)."
                        ),
                        path=normalized_spec,
                        line=line_no,
                    )
                )
                continue

            valid_refs += 1

    if total_refs == 0:
        findings.append(
            OnboardingFinding(
                rule_id="ONB-TRC-003",
                severity="high",
                message=(
                    "Nenhuma referencia rastreavel no formato `caminho/arquivo:linha` "
                    "foi encontrada na especificacao."
                ),
                path=normalized_spec,
            )
        )

    if sum(confidence_counts.values()) == 0:
        findings.append(
            OnboardingFinding(
                rule_id="ONB-TRC-004",
                severity="medium",
                message=(
                    "Nenhuma tag de confianca ([ALTA], [MEDIA] ou [BAIXA]) "
                    "foi encontrada na especificacao."
                ),
                path=normalized_spec,
            )
        )

    if confidence_counts["BAIXA"] > 0 and not LACUNAS_HEADING_RE.search(content):
        findings.append(
            OnboardingFinding(
                rule_id="ONB-TRC-005",
                severity="medium",
                message=(
                    "Existem itens [BAIXA], mas nenhuma secao dedicada de "
                    "'Lacunas' foi encontrada em docs/spec.md."
                ),
                path=normalized_spec,
            )
        )

    sorted_findings = _sort_findings(findings)
    approved = not any(
        item.severity in ("critical", "high") for item in sorted_findings
    )

    return TraceabilityReport(
        target=str(resolved),
        spec_path=normalized_spec,
        approved=approved,
        total_references=total_refs,
        valid_references=valid_refs,
        confidence_counts=confidence_counts,
        findings=sorted_findings,
    )


def run_handoff_check(
    repo_dir: Path,
    *,
    spec_rel_path: str = "docs/spec.md",
) -> HandoffReport:
    """Valida se o repositorio legado esta pronto para handoff na `sdd-pipeline`.

    Args:
        repo_dir: Diretorio raiz do repositorio alvo.
        spec_rel_path: Caminho relativo da especificacao principal.

    Returns:
        Relatorio consolidado com status de artefatos, tarefas e rastreabilidade.

    Raises:
        FileNotFoundError: Se `repo_dir` nao existir ou nao for um diretorio.
    """
    resolved = repo_dir.resolve()
    if not resolved.is_dir():
        raise FileNotFoundError(f"Diretorio de repositorio inexistente: {resolved}")

    findings: list[OnboardingFinding] = []
    artifacts: dict[str, dict[str, Any]] = {}

    for index, rel_path in enumerate(MANDATORY_SDD_ARTIFACTS, start=1):
        full_path = resolved / rel_path
        exists = full_path.is_file()
        content = (
            full_path.read_text(encoding="utf-8", errors="replace") if exists else ""
        )
        non_empty = bool(content.strip())
        artifacts[rel_path] = {
            "exists": exists,
            "non_empty": non_empty,
            "bytes": full_path.stat().st_size if exists else 0,
        }
        if not exists:
            findings.append(
                OnboardingFinding(
                    rule_id=f"ONB-HND-00{index}",
                    severity="critical",
                    message=f"Artefato SDD obrigatorio ausente: '{rel_path}'.",
                    path=rel_path,
                )
            )
        elif not non_empty:
            findings.append(
                OnboardingFinding(
                    rule_id=f"ONB-HND-00{index}",
                    severity="high",
                    message=f"Artefato SDD obrigatorio vazio: '{rel_path}'.",
                    path=rel_path,
                )
            )

    optional_artifacts = {
        rel_path: (resolved / rel_path).is_file()
        for rel_path in OPTIONAL_SDD_ARTIFACTS
    }

    total_tasks = 0
    pending_tasks = 0
    tasks_file = resolved / "docs/tasks.md"
    if tasks_file.is_file():
        tasks_content = tasks_file.read_text(encoding="utf-8", errors="replace")
        for line in tasks_content.splitlines():
            match = CHECKLIST_RE.match(line)
            if not match:
                continue
            total_tasks += 1
            if match.group(1).lower() != "x":
                pending_tasks += 1
        if total_tasks == 0:
            findings.append(
                OnboardingFinding(
                    rule_id="ONB-HND-004",
                    severity="high",
                    message=(
                        "Nenhum item de checklist ('- [ ]' ou '- [x]') "
                        "encontrado em 'docs/tasks.md'."
                    ),
                    path="docs/tasks.md",
                )
            )

    traceability: TraceabilityReport | None = None
    if (resolved / spec_rel_path).is_file():
        traceability = run_verify_traceability(resolved, spec_rel_path=spec_rel_path)
        findings.extend(traceability.findings)

    sorted_findings = _sort_findings(findings)
    approved = not any(
        item.severity in ("critical", "high") for item in sorted_findings
    )

    return HandoffReport(
        target=str(resolved),
        approved=approved,
        artifacts=artifacts,
        optional_artifacts=optional_artifacts,
        total_tasks=total_tasks,
        pending_tasks=pending_tasks,
        traceability=traceability,
        findings=sorted_findings,
    )


def _format_inventory_text(report: InventoryReport) -> str:
    """Formata o relatorio de inventario para leitura humana em terminal.

    Args:
        report: Relatorio retornado por `run_inventory`.

    Returns:
        Texto estruturado em multiplas linhas.
    """
    lines = [
        f"[SDD-ONBOARDING INVENTORY] Repositorio: {report.target}",
        f"Stacks detectadas: {', '.join(report.stacks) or 'nenhuma (Python/Web)'}",
        f"Python frameworks: {', '.join(report.python_frameworks) or 'nenhum'}",
        f"Web frameworks: {', '.join(report.web_frameworks) or 'nenhum'}",
        (
            f"Volume: {report.total_code_files} arquivos de codigo "
            f"({report.total_code_lines} linhas) | "
            f"{report.total_test_files} arquivos de teste"
        ),
        f"Modo recomendado (Fase 2 - SCOPE): {report.recommended_mode}",
    ]
    if report.entrypoints:
        lines.append("Entrypoints candidatos:")
        for entry in report.entrypoints:
            lines.append(f"  - {entry}")
    if report.candidate_commands:
        lines.append("Comandos candidatos (executar e verificar exit code):")
        for cmd in report.candidate_commands:
            lines.append(f"  - {cmd}")
    if report.directories:
        lines.append("Diretorios por volume de codigo:")
        for summary in report.directories[:10]:
            lines.append(
                f"  - {summary.name}: {summary.code_files} codigo, "
                f"{summary.test_files} testes, {summary.total_lines} linhas"
            )
    if report.hotspots:
        lines.append("Hotspots (maiores arquivos de producao):")
        for hotspot in report.hotspots:
            lines.append(
                f"  - {hotspot.path} ({hotspot.lines} linhas, {hotspot.stack})"
            )
    existing_sdd = [k for k, present in report.sdd_artifacts.items() if present]
    lines.append(
        f"Artefatos SDD ja existentes: {', '.join(existing_sdd) or 'nenhum'}"
    )
    return "\n".join(lines)


def _format_traceability_text(report: TraceabilityReport) -> str:
    """Formata o relatorio de rastreabilidade para leitura humana.

    Args:
        report: Relatorio retornado por `run_verify_traceability`.

    Returns:
        Texto estruturado com status, contagens e achados.
    """
    status = "APROVADO" if report.approved else "BLOQUEADO"
    counts = report.confidence_counts
    lines = [
        f"[SDD-ONBOARDING TRACEABILITY] Status: {status}",
        f"Spec: {report.spec_path}",
        (
            f"Referencias codigo <-> spec: {report.valid_references}/"
            f"{report.total_references} validas"
        ),
        (
            f"Tags de confianca: ALTA={counts['ALTA']} | "
            f"MEDIA={counts['MEDIA']} | BAIXA={counts['BAIXA']}"
        ),
    ]
    if report.findings:
        lines.append("Apontamentos:")
        for finding in report.findings:
            loc = f"{finding.path}:{finding.line}" if finding.line else finding.path
            lines.append(
                f"  - [{finding.severity.upper()}] {finding.rule_id} "
                f"({loc}): {finding.message}"
            )
    return "\n".join(lines)


def _format_handoff_text(report: HandoffReport) -> str:
    """Formata o relatorio de handoff SDD para leitura humana.

    Args:
        report: Relatorio retornado por `run_handoff_check`.

    Returns:
        Texto estruturado com status dos artefatos e prontidao para sdd-pipeline.
    """
    status = "APROVADO" if report.approved else "BLOQUEADO"
    lines = [
        f"[SDD-ONBOARDING HANDOFF] Status: {status}",
        f"Repositorio: {report.target}",
        f"Tarefas em docs/tasks.md: {report.total_tasks} total | "
        f"{report.pending_tasks} pendentes",
    ]
    for artifact, meta in report.artifacts.items():
        state = "OK" if meta["exists"] and meta["non_empty"] else "PENDENTE"
        lines.append(f"  - {artifact}: {state} ({meta['bytes']} bytes)")
    if report.traceability is not None:
        lines.append(
            f"Rastreabilidade: {report.traceability.valid_references}/"
            f"{report.traceability.total_references} referencias validas"
        )
    if report.findings:
        lines.append("Apontamentos:")
        for finding in report.findings:
            loc = f"{finding.path}:{finding.line}" if finding.line else finding.path
            lines.append(
                f"  - [{finding.severity.upper()}] {finding.rule_id} "
                f"({loc}): {finding.message}"
            )
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    """Constroi o parser de argumentos da CLI `sdd_onboarding_cli`.

    Returns:
        Instancia configurada de `argparse.ArgumentParser`.
    """
    parser = argparse.ArgumentParser(
        prog="sdd_onboarding_cli.py",
        description=(
            "CLI deterministica de onboarding SDD para projetos legados "
            "(Python e stack Web)."
        ),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inv_parser = subparsers.add_parser(
        "inventory",
        help="Executa reconhecimento somente-leitura da superficie do repositorio.",
    )
    inv_parser.add_argument("repo_dir", type=Path, help="Diretorio do repositorio.")
    inv_parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Quantidade maxima de arquivos hotspot exibidos (padrao: 10).",
    )
    inv_parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emite saida em formato JSON.",
    )

    trc_parser = subparsers.add_parser(
        "verify-traceability",
        help="Valida referencias `arquivo:linha` e tags de confianca em docs/spec.md.",
    )
    trc_parser.add_argument("repo_dir", type=Path, help="Diretorio do repositorio.")
    trc_parser.add_argument(
        "--spec",
        default="docs/spec.md",
        help="Caminho relativo da especificacao (padrao: docs/spec.md).",
    )
    trc_parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emite saida em formato JSON.",
    )

    hnd_parser = subparsers.add_parser(
        "handoff-check",
        help="Valida prontidao dos artefatos SDD para handoff a sdd-pipeline.",
    )
    hnd_parser.add_argument("repo_dir", type=Path, help="Diretorio do repositorio.")
    hnd_parser.add_argument(
        "--spec",
        default="docs/spec.md",
        help="Caminho relativo da especificacao (padrao: docs/spec.md).",
    )
    hnd_parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emite saida em formato JSON.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Ponto de entrada da CLI `sdd_onboarding_cli`.

    Args:
        argv: Lista opcional de argumentos de linha de comando.

    Returns:
        Codigo de saida POSIX (0 aprovado, 1 bloqueado, 2 erro de uso).
    """
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "inventory":
            report = run_inventory(args.repo_dir, top_hotspots=args.top)
            if args.as_json:
                print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
            else:
                print(_format_inventory_text(report))
            return 0

        if args.command == "verify-traceability":
            trc_report = run_verify_traceability(
                args.repo_dir,
                spec_rel_path=args.spec,
            )
            if args.as_json:
                print(json.dumps(asdict(trc_report), indent=2, ensure_ascii=False))
            else:
                print(_format_traceability_text(trc_report))
            return 0 if trc_report.approved else 1

        if args.command == "handoff-check":
            hnd_report = run_handoff_check(
                args.repo_dir,
                spec_rel_path=args.spec,
            )
            if args.as_json:
                print(json.dumps(asdict(hnd_report), indent=2, ensure_ascii=False))
            else:
                print(_format_handoff_text(hnd_report))
            return 0 if hnd_report.approved else 1

    except (FileNotFoundError, ValueError) as err:
        print(f"Erro: {err}", file=sys.stderr)
        return 2

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
