#!/usr/bin/env python3
"""CLI deterministica para auditoria AST, scaffolding e enforcement API vs. Impl.

Utiliza exclusivamente a biblioteca padrao do Python 3.10+.

Subcomandos:
    audit <repo_dir> [--composition-roots LIST] [--json]
    scaffold --name <nome> --output <dir> [--package <pkg>]
             [--enforcer import-linter|tach] [--dry-run] [--json]
    config --tool <ferramenta> --package <pkg> [--output <arquivo>]

Codigos de saida:
    0: Sucesso (auditoria sem erros bloqueantes ou operacao concluida).
    1: Violacao bloqueante detectada em `audit`.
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

PACKAGE_NAME_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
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
        "docs",
        "examples",
        "node_modules",
        "references",
        "scratch",
        "tests",
        "venv",
    }
)
DEDICATED_ROOT_STEMS = frozenset(
    {"bootstrap", "composition_root", "container", "di", "wiring"}
)
ENTRYPOINT_ROOT_STEMS = frozenset({"cli", "main"})
SUPPORTED_CONFIG_TOOLS = (
    "import-linter",
    "tach",
    "dependency-cruiser",
    "eslint-boundaries",
    "archunit",
)


@dataclass(frozen=True)
class BoundaryFinding:
    """Apontamento individual de violacao ou alerta de fronteira modular.

    Attributes:
        rule_id: Codigo identificador da regra (ex.: 'MOD-001').
        severity: Nivel do achado ('error' ou 'warning').
        message: Descricao objetiva da violacao encontrada.
        path: Caminho relativo do arquivo afetado no repositorio.
        line: Numero da linha do import ou instrucao infratora, se aplicavel.
    """

    rule_id: str
    severity: str
    message: str
    path: str = "."
    line: int | None = None


@dataclass
class BoundaryReport:
    """Relatorio consolidado da auditoria de fronteiras API vs. Impl.

    Attributes:
        target: Caminho absoluto do repositorio auditado.
        approved: True quando nao ha violacoes bloqueantes ('error').
        error_count: Quantidade total de erros bloqueantes.
        warning_count: Quantidade total de alertas nao bloqueantes.
        scanned_files: Quantidade de arquivos Python analisados.
        findings: Lista ordenada de apontamentos encontrados.
    """

    target: str
    approved: bool
    error_count: int
    warning_count: int
    scanned_files: int
    findings: list[BoundaryFinding] = field(default_factory=list)


@dataclass(frozen=True)
class _ModuleInfo:
    """Metadados resolvidos para um arquivo Python dentro de um pacote."""

    file_path: Path
    rel_path: str
    module_name: str
    package_parts: tuple[str, ...]
    root_package: str
    role: str
    slice_id: str | None


def normalize_package_name(project_name: str) -> str:
    """Converte um nome de projeto em identificador Python snake_case valido.

    Args:
        project_name: Nome legivel do projeto (ex.: 'billing-service-v2').

    Returns:
        Identificador valido para pacote Python.

    Raises:
        ValueError: Se o nome nao contiver caracteres alfanumericos aproveitaveis.
    """
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", project_name.strip().lower()).strip("_")
    if not cleaned:
        raise ValueError(
            f"Nao foi possivel derivar um nome de pacote valido de '{project_name}'."
        )
    if cleaned[0].isdigit():
        cleaned = f"pkg_{cleaned}"
    if not PACKAGE_NAME_PATTERN.match(cleaned):
        raise ValueError(f"Nome de pacote invalido: '{cleaned}'.")
    return cleaned


def _classify_module(
    parts: tuple[str, ...],
    is_package_init: bool,
    composition_stems: frozenset[str],
) -> tuple[str, str | None]:
    """Classifica um modulo em api, impl, composition_root ou other.

    Args:
        parts: Segmentos do nome pontuado do modulo (ex.: ('pkg', 'api', 'repo')).
        is_package_init: True se o arquivo for `__init__.py`.
        composition_stems: Conjunto de nomes de modulos aceitos como Composition Root.

    Returns:
        Tupla `(role, slice_id)` onde `slice_id` identifica o submodulo de fronteira.
    """
    if "api" in parts:
        idx = parts.index("api")
        if idx + 1 < len(parts):
            slice_id = ".".join(parts[: idx + 2])
            return "api", slice_id
        return ("api_init" if is_package_init else "api"), ".".join(parts[: idx + 1])

    if "impl" in parts:
        idx = parts.index("impl")
        if idx + 1 < len(parts):
            slice_id = ".".join(parts[: idx + 2])
            return "impl", slice_id
        return ("impl_init" if is_package_init else "impl"), ".".join(parts[: idx + 1])

    if parts and parts[-1] in composition_stems:
        return "composition_root", ".".join(parts)

    return "other", None


def _discover_source_roots(repo_dir: Path) -> list[Path]:
    """Identifica diretorios raiz de pacotes Python no repositorio.

    Args:
        repo_dir: Diretorio raiz do repositorio alvo.

    Returns:
        Lista de raizes de codigo-fonte (priorizando `src/` quando existir).
    """
    src_dir = repo_dir / "src"
    if src_dir.is_dir():
        return [src_dir]
    return [repo_dir]


def _collect_python_modules(
    repo_dir: Path,
    custom_roots: frozenset[str] | None = None,
) -> tuple[list[_ModuleInfo], dict[str, frozenset[str]]]:
    """Coleta e classifica todos os modulos Python do repositorio.

    Args:
        repo_dir: Diretorio raiz do repositorio.
        custom_roots: Nomes customizados de modulos aceitos como Composition Root.

    Returns:
        Tupla contendo a lista de `_ModuleInfo` e o mapa de Composition Roots
        efetivos por pacote raiz.
    """
    source_roots = _discover_source_roots(repo_dir)
    raw_entries: list[tuple[Path, str, tuple[str, ...], bool]] = []

    for src_root in source_roots:
        for py_file in sorted(src_root.rglob("*.py")):
            rel_to_src = py_file.relative_to(src_root)
            if any(part in IGNORED_DIRS for part in rel_to_src.parts):
                continue
            if len(rel_to_src.parts) == 1 and src_root == repo_dir:
                # Arquivo solto na raiz fora de pacote
                continue

            is_init = py_file.name == "__init__.py"
            if is_init:
                parts = rel_to_src.parts[:-1]
                if not parts:
                    continue
            else:
                parts = (*rel_to_src.parts[:-1], py_file.stem)

            rel_repo = py_file.relative_to(repo_dir).as_posix()
            raw_entries.append((py_file, rel_repo, parts, is_init))

    # Determina por pacote raiz se ha Composition Root dedicado (bootstrap/wiring/di)
    dedicated_by_pkg: dict[str, bool] = {}
    for _, _, parts, _ in raw_entries:
        pkg = parts[0]
        if pkg not in dedicated_by_pkg:
            dedicated_by_pkg[pkg] = False
        if (
            "api" not in parts
            and "impl" not in parts
            and parts[-1] in DEDICATED_ROOT_STEMS
        ):
            dedicated_by_pkg[pkg] = True

    roots_by_pkg: dict[str, frozenset[str]] = {}
    for pkg in dedicated_by_pkg:
        if custom_roots is not None:
            roots_by_pkg[pkg] = custom_roots
        else:
            roots_by_pkg[pkg] = DEDICATED_ROOT_STEMS

    modules: list[_ModuleInfo] = []
    for py_file, rel_repo, parts, is_init in raw_entries:
        pkg = parts[0]
        role, slice_id = _classify_module(parts, is_init, roots_by_pkg[pkg])
        pkg_parts = parts if is_init else parts[:-1]
        modules.append(
            _ModuleInfo(
                file_path=py_file,
                rel_path=rel_repo,
                module_name=".".join(parts),
                package_parts=pkg_parts,
                root_package=pkg,
                role=role,
                slice_id=slice_id,
            )
        )

    return modules, roots_by_pkg


def _resolve_import_targets(
    node: ast.Import | ast.ImportFrom,
    current_package_parts: tuple[str, ...],
) -> list[str]:
    """Resolve nomes pontuados absolutos importados por um no da AST.

    Args:
        node: No `ast.Import` ou `ast.ImportFrom`.
        current_package_parts: Segmentos do pacote do arquivo atual.

    Returns:
        Lista de nomes pontuados resolvidos (incluindo combinacoes `modulo.simbolo`).
    """
    targets: list[str] = []
    if isinstance(node, ast.Import):
        for alias in node.names:
            targets.append(alias.name)
        return targets

    base_parts: list[str]
    if node.level > 0:
        drop = node.level - 1
        if drop > len(current_package_parts):
            return targets
        base_parts = list(
            current_package_parts[: len(current_package_parts) - drop]
        )
        if node.module:
            base_parts.extend(node.module.split("."))
    elif node.module:
        base_parts = node.module.split(".")
    else:
        return targets

    base_name = ".".join(base_parts)
    if base_name:
        targets.append(base_name)
    for alias in node.names:
        if alias.name != "*":
            candidate = f"{base_name}.{alias.name}" if base_name else alias.name
            targets.append(candidate)
    return targets


def _classify_target(
    target: str, known_root_packages: frozenset[str]
) -> tuple[str, str | None]:
    """Classifica um modulo importado caso pertenca a um pacote do repositorio.

    Args:
        target: Nome pontuado do import resolvido.
        known_root_packages: Conjunto de pacotes raiz existentes no repositorio.

    Returns:
        Tupla `(role, slice_id)` ou `('external', None)` para libs externas.
    """
    parts = tuple(p for p in target.split(".") if p)
    if not parts or parts[0] not in known_root_packages:
        return "external", None

    if "api" in parts:
        idx = parts.index("api")
        if idx + 1 < len(parts):
            return "api", ".".join(parts[: idx + 2])
        return "api_pkg", ".".join(parts[: idx + 1])

    if "impl" in parts:
        idx = parts.index("impl")
        if idx + 1 < len(parts):
            return "impl", ".".join(parts[: idx + 2])
        return "impl_pkg", ".".join(parts[: idx + 1])

    return "internal", ".".join(parts)


def _has_static_enforcer_config(repo_dir: Path) -> bool:
    """Verifica se o repositorio configura alguma ferramenta de enforcement estatico.

    Args:
        repo_dir: Diretorio raiz do repositorio.

    Returns:
        True se houver configuracao de import-linter, tach, dependency-cruiser,
        eslint-plugin-boundaries ou ArchUnit.
    """
    direct_files = (
        "tach.toml",
        ".importlinter",
        ".dependency-cruiser.cjs",
        ".dependency-cruiser.js",
        ".dependency-cruiser.json",
    )
    for filename in direct_files:
        if (repo_dir / filename).is_file():
            return True

    pyproject = repo_dir / "pyproject.toml"
    if pyproject.is_file():
        text = pyproject.read_text(encoding="utf-8", errors="replace").lower()
        if "[tool.importlinter" in text or "[tool.tach" in text:
            return True

    setup_cfg = repo_dir / "setup.cfg"
    if setup_cfg.is_file():
        text = setup_cfg.read_text(encoding="utf-8", errors="replace").lower()
        if "[importlinter" in text:
            return True

    for eslint_name in (
        "eslint.config.js",
        "eslint.config.mjs",
        "eslint.config.cjs",
        ".eslintrc.json",
        ".eslintrc.js",
        ".eslintrc.cjs",
    ):
        eslint_path = repo_dir / eslint_name
        if eslint_path.is_file():
            text = eslint_path.read_text(encoding="utf-8", errors="replace").lower()
            if "boundaries" in text:
                return True

    for pattern in ("*ArchTest.java", "*ArchitectureTest.java", "*ArchitectureTest.kt"):
        if any(repo_dir.rglob(pattern)):
            return True

    return False


def audit_boundaries(
    repo_dir: Path,
    composition_roots: Sequence[str] | None = None,
) -> BoundaryReport:
    """Audita fronteiras de importacao API vs. Impl via analise AST.

    Args:
        repo_dir: Diretorio raiz do repositorio a ser auditado.
        composition_roots: Lista opcional de nomes de modulos autorizados como
            Composition Root (ex.: `['bootstrap', 'wiring']`).

    Returns:
        Instancia de `BoundaryReport` com erros, alertas e status final.

    Raises:
        NotADirectoryError: Se `repo_dir` nao for um diretorio existente.
    """
    resolved_repo = repo_dir.resolve()
    if not resolved_repo.is_dir():
        raise NotADirectoryError(f"Diretorio nao encontrado: {resolved_repo}")

    custom_roots = (
        frozenset(item.strip() for item in composition_roots if item.strip())
        if composition_roots
        else None
    )
    modules, _ = _collect_python_modules(resolved_repo, custom_roots=custom_roots)
    known_pkgs = frozenset(mod.root_package for mod in modules)

    findings: list[BoundaryFinding] = []
    seen_violations: set[tuple[str, str, int | None, str]] = set()

    def _add_finding(finding: BoundaryFinding) -> None:
        key = (finding.rule_id, finding.path, finding.line, finding.message)
        if key not in seen_violations:
            seen_violations.add(key)
            findings.append(finding)

    for mod in modules:
        try:
            source = mod.file_path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(mod.file_path))
        except (OSError, UnicodeDecodeError) as err:
            _add_finding(
                BoundaryFinding(
                    rule_id="MOD-IO",
                    severity="error",
                    message=f"Falha ao ler arquivo Python: {err}",
                    path=mod.rel_path,
                )
            )
            continue
        except SyntaxError as err:
            _add_finding(
                BoundaryFinding(
                    rule_id="MOD-SYNTAX",
                    severity="error",
                    message=f"Erro de sintaxe Python: {err.msg}",
                    path=mod.rel_path,
                    line=err.lineno,
                )
            )
            continue

        for node in ast.walk(tree):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            lineno = getattr(node, "lineno", None)
            targets = _resolve_import_targets(node, mod.package_parts)

            for target in targets:
                target_role, target_slice = _classify_target(target, known_pkgs)
                if target_role == "external":
                    continue

                if mod.role in ("api", "api_init") and target_role in (
                    "impl",
                    "impl_pkg",
                ):
                    _add_finding(
                        BoundaryFinding(
                            rule_id="MOD-001",
                            severity="error",
                            message=(
                                f"Modulo de API '{mod.module_name}' importa "
                                f"implementacao '{target}'."
                            ),
                            path=mod.rel_path,
                            line=lineno,
                        )
                    )
                elif (
                    mod.role == "api"
                    and target_role == "api"
                    and target_slice is not None
                    and target_slice != mod.slice_id
                ):
                    _add_finding(
                        BoundaryFinding(
                            rule_id="MOD-002",
                            severity="error",
                            message=(
                                f"Modulo de API '{mod.module_name}' importa outro "
                                f"modulo de API '{target_slice}'."
                            ),
                            path=mod.rel_path,
                            line=lineno,
                        )
                    )
                elif (
                    mod.role == "impl"
                    and target_role == "impl"
                    and target_slice is not None
                    and target_slice != mod.slice_id
                ):
                    _add_finding(
                        BoundaryFinding(
                            rule_id="MOD-003",
                            severity="error",
                            message=(
                                f"Implementacao '{mod.module_name}' importa outra "
                                f"implementacao '{target_slice}' diretamente; "
                                "injete um contrato de api/."
                            ),
                            path=mod.rel_path,
                            line=lineno,
                        )
                    )
                elif mod.role == "other" and target_role in ("impl", "impl_pkg"):
                    _add_finding(
                        BoundaryFinding(
                            rule_id="MOD-004",
                            severity="error",
                            message=(
                                f"Modulo '{mod.module_name}' fora do Composition Root "
                                f"importa implementacao '{target}' diretamente."
                            ),
                            path=mod.rel_path,
                            line=lineno,
                        )
                    )

    has_api = any(mod.role in ("api", "api_init") for mod in modules)
    has_impl = any(mod.role in ("impl", "impl_init") for mod in modules)
    has_root = any(mod.role == "composition_root" for mod in modules)

    if (has_api or has_impl) and not _has_static_enforcer_config(resolved_repo):
        _add_finding(
            BoundaryFinding(
                rule_id="MOD-005",
                severity="warning",
                message=(
                    "Nenhuma configuracao de enforcement estatico encontrada "
                    "(import-linter, tach, dependency-cruiser, eslint-boundaries "
                    "ou ArchUnit)."
                ),
                path=".",
            )
        )

    if has_impl and not has_root:
        _add_finding(
            BoundaryFinding(
                rule_id="MOD-006",
                severity="warning",
                message=(
                    "Modulos em impl/ detectados sem Composition Root dedicado "
                    "(bootstrap.py, wiring.py, container.py, di.py ou "
                    "composition_root.py)."
                ),
                path=".",
            )
        )

    error_count = sum(1 for item in findings if item.severity == "error")
    warning_count = sum(1 for item in findings if item.severity == "warning")
    return BoundaryReport(
        target=str(resolved_repo),
        approved=error_count == 0,
        error_count=error_count,
        warning_count=warning_count,
        scanned_files=len(modules),
        findings=findings,
    )


def generate_enforcer_config(tool: str, package_name: str) -> str:
    """Gera template pronto de configuracao de enforcement de fronteiras.

    Args:
        tool: Ferramenta alvo ('import-linter', 'tach', 'dependency-cruiser',
            'eslint-boundaries' ou 'archunit').
        package_name: Nome do pacote raiz (ex.: 'billing_service' ou 'com.acme.app').

    Returns:
        Conteudo textual da configuracao pronta para uso.

    Raises:
        ValueError: Se a ferramenta solicitada nao for suportada ou o pacote for vazio.
    """
    clean_pkg = package_name.strip()
    if not clean_pkg:
        raise ValueError("O parametro 'package_name' nao pode ser vazio.")

    if tool == "import-linter":
        return (
            "[tool.importlinter]\n"
            f'root_package = "{clean_pkg}"\n'
            "include_external_packages = false\n\n"
            "[[tool.importlinter.contracts]]\n"
            'name = "API nao pode importar implementacoes"\n'
            'type = "forbidden"\n'
            f'source_modules = ["{clean_pkg}.api"]\n'
            f'forbidden_modules = ["{clean_pkg}.impl"]\n\n'
            "[[tool.importlinter.contracts]]\n"
            'name = "Modulos de API devem ser independentes"\n'
            'type = "independence"\n'
            "modules = [\n"
            f'    "{clean_pkg}.api.repository",\n'
            f'    "{clean_pkg}.api.notifier",\n'
            f'    "{clean_pkg}.api.service",\n'
            "]\n\n"
            "[[tool.importlinter.contracts]]\n"
            'name = "Modulos de Impl devem ser independentes"\n'
            'type = "independence"\n'
            "modules = [\n"
            f'    "{clean_pkg}.impl.memory_repository",\n'
            f'    "{clean_pkg}.impl.console_notifier",\n'
            f'    "{clean_pkg}.impl.workflow_service",\n'
            "]\n\n"
            "[[tool.importlinter.contracts]]\n"
            'name = "CLI nao importa implementacoes diretamente"\n'
            'type = "forbidden"\n'
            f'source_modules = ["{clean_pkg}.cli"]\n'
            f'forbidden_modules = ["{clean_pkg}.impl"]\n'
        )

    if tool == "tach":
        return (
            'source_roots = ["src"]\n'
            "exact = true\n\n"
            "[[modules]]\n"
            f'path = "{clean_pkg}.api.repository"\n'
            "depends_on = []\n\n"
            "[[modules]]\n"
            f'path = "{clean_pkg}.api.notifier"\n'
            "depends_on = []\n\n"
            "[[modules]]\n"
            f'path = "{clean_pkg}.api.service"\n'
            "depends_on = []\n\n"
            "[[modules]]\n"
            f'path = "{clean_pkg}.impl.memory_repository"\n'
            f'depends_on = [{{ path = "{clean_pkg}.api.repository" }}]\n\n'
            "[[modules]]\n"
            f'path = "{clean_pkg}.impl.console_notifier"\n'
            f'depends_on = [{{ path = "{clean_pkg}.api.notifier" }}]\n\n'
            "[[modules]]\n"
            f'path = "{clean_pkg}.impl.workflow_service"\n'
            "depends_on = [\n"
            f'    {{ path = "{clean_pkg}.api.repository" }},\n'
            f'    {{ path = "{clean_pkg}.api.notifier" }},\n'
            f'    {{ path = "{clean_pkg}.api.service" }},\n'
            "]\n\n"
            "[[modules]]\n"
            f'path = "{clean_pkg}.bootstrap"\n'
            "depends_on = [\n"
            f'    {{ path = "{clean_pkg}.api.repository" }},\n'
            f'    {{ path = "{clean_pkg}.api.notifier" }},\n'
            f'    {{ path = "{clean_pkg}.api.service" }},\n'
            f'    {{ path = "{clean_pkg}.impl.memory_repository" }},\n'
            f'    {{ path = "{clean_pkg}.impl.console_notifier" }},\n'
            f'    {{ path = "{clean_pkg}.impl.workflow_service" }},\n'
            "]\n\n"
            "[[modules]]\n"
            f'path = "{clean_pkg}.cli"\n'
            "depends_on = [\n"
            f'    {{ path = "{clean_pkg}.bootstrap" }},\n'
            f'    {{ path = "{clean_pkg}.api.service" }},\n'
            "]\n"
        )

    if tool == "dependency-cruiser":
        return (
            "/** @type {import('dependency-cruiser').IConfiguration} */\n"
            "module.exports = {\n"
            "  forbidden: [\n"
            "    {\n"
            '      name: "api-no-impl-imports",\n'
            '      severity: "error",\n'
            '      from: { path: "^src/api/" },\n'
            '      to: { path: "^src/impl/" },\n'
            "    },\n"
            "    {\n"
            '      name: "api-no-cross-api-imports",\n'
            '      severity: "error",\n'
            '      from: { path: "^src/api/([^/]+)" },\n'
            '      to: { path: "^src/api/", pathNot: "^src/api/$1" },\n'
            "    },\n"
            "    {\n"
            '      name: "impl-no-cross-impl-imports",\n'
            '      severity: "error",\n'
            '      from: { path: "^src/impl/([^/]+)" },\n'
            '      to: { path: "^src/impl/", pathNot: "^src/impl/$1" },\n'
            "    },\n"
            "    {\n"
            '      name: "only-composition-root-imports-impl",\n'
            '      severity: "error",\n'
            '      from: { pathNot: "^src/((bootstrap|main|index)(\\\\.|/)|impl/)" },\n'
            '      to: { path: "^src/impl/" },\n'
            "    },\n"
            "  ],\n"
            "  options: {\n"
            '    doNotFollow: { path: "node_modules" },\n'
            "    tsPreCompilationDeps: true,\n"
            "  },\n"
            "};\n"
        )

    if tool == "eslint-boundaries":
        return (
            'import boundaries from "eslint-plugin-boundaries";\n\n'
            "export default [\n"
            "  {\n"
            "    plugins: { boundaries },\n"
            "    settings: {\n"
            '      "boundaries/elements": [\n'
            '        { type: "api", pattern: "src/api/*" },\n'
            '        { type: "impl", pattern: "src/impl/*" },\n'
            '        { type: "bootstrap", pattern: "src/bootstrap*" },\n'
            '        { type: "entry", pattern: "src/{cli,main}*" },\n'
            "      ],\n"
            "    },\n"
            "    rules: {\n"
            '      "boundaries/element-types": [\n'
            '        "error",\n'
            "        {\n"
            '          default: "disallow",\n'
            "          rules: [\n"
            '            { from: "api", allow: [] },\n'
            '            { from: "impl", allow: ["api"] },\n'
            '            { from: "bootstrap", allow: ["api", "impl"] },\n'
            '            { from: "entry", allow: ["bootstrap", "api"] },\n'
            "          ],\n"
            "        },\n"
            "      ],\n"
            "    },\n"
            "  },\n"
            "];\n"
        )

    if tool == "archunit":
        return (
            "import com.tngtech.archunit.core.importer.ImportOption;\n"
            "import com.tngtech.archunit.junit.AnalyzeClasses;\n"
            "import com.tngtech.archunit.junit.ArchTest;\n"
            "import com.tngtech.archunit.lang.ArchRule;\n\n"
            "import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition"
            ".noClasses;\n"
            "import static com.tngtech.archunit.library.dependencies"
            ".SlicesRuleDefinition.slices;\n\n"
            f'@AnalyzeClasses(packages = "{clean_pkg}", '
            "importOptions = ImportOption.DoNotIncludeTests.class)\n"
            "class ModularizationArchitectureTest {\n\n"
            "    @ArchTest\n"
            "    static final ArchRule apiMustNotDependOnImpl =\n"
            '        noClasses().that().resideInAPackage("..api..")\n'
            '            .should().dependOnClassesThat().resideInAPackage("..impl..");'
            "\n\n"
            "    @ArchTest\n"
            "    static final ArchRule apiSlicesMustBeIndependent =\n"
            f'        slices().matching("{clean_pkg}.api.(*)..")\n'
            "            .should().notDependOnEachOther();\n\n"
            "    @ArchTest\n"
            "    static final ArchRule implSlicesMustBeIndependent =\n"
            f'        slices().matching("{clean_pkg}.impl.(*)..")\n'
            "            .should().notDependOnEachOther();\n\n"
            "    @ArchTest\n"
            "    static final ArchRule onlyBootstrapMayAccessImpl =\n"
            "        noClasses().that()\n"
            '            .resideOutsideOfPackages("..bootstrap..", "..impl..")\n'
            '            .should().dependOnClassesThat().resideInAPackage("..impl..");'
            "\n}\n"
        )

    raise ValueError(
        f"Ferramenta '{tool}' nao suportada. "
        f"Opcoes: {', '.join(SUPPORTED_CONFIG_TOOLS)}"
    )


def _build_scaffold_files(
    project_name: str,
    package_name: str,
    description: str,
    enforcer: str,
) -> dict[str, str]:
    """Monta o mapa de arquivos iniciais para um pacote API vs. Impl valido.

    Args:
        project_name: Nome do projeto (kebab-case ou legivel).
        package_name: Nome do pacote Python em snake_case.
        description: Descricao curta do projeto para pyproject.toml e README.
        enforcer: Ferramenta de enforcement ('import-linter' ou 'tach').

    Returns:
        Dicionario mapeando caminhos relativos POSIX para conteudo textual.
    """
    dev_dep = (
        '"import-linter>=2.0.0",'
        if enforcer == "import-linter"
        else '"tach>=0.17.0",'
    )
    extra_pyproject = (
        "\n" + generate_enforcer_config("import-linter", package_name)
        if enforcer == "import-linter"
        else ""
    )

    pyproject = (
        "[project]\n"
        f'name = "{project_name}"\n'
        'version = "0.1.0"\n'
        f'description = "{description}"\n'
        'readme = "README.md"\n'
        'requires-python = ">=3.10"\n'
        "dependencies = []\n\n"
        "[dependency-groups]\n"
        "dev = [\n"
        '    "mypy>=1.11.0",\n'
        '    "pytest>=8.3.0",\n'
        '    "pytest-cov>=5.0.0",\n'
        '    "pytest-mock>=3.14.0",\n'
        '    "ruff>=0.6.0",\n'
        f"    {dev_dep}\n"
        "]\n\n"
        "[project.scripts]\n"
        f'{project_name} = "{package_name}.cli:main"\n\n'
        "[build-system]\n"
        'requires = ["hatchling"]\n'
        'build-backend = "hatchling.build"\n\n'
        "[tool.hatch.build.targets.wheel]\n"
        f'packages = ["src/{package_name}"]\n\n'
        "[tool.ruff]\n"
        "line-length = 88\n"
        'target-version = "py310"\n\n'
        "[tool.ruff.lint]\n"
        'select = ["E", "F", "I", "D", "W", "UP", "BLE001", "B014"]\n'
        'ignore = ["D203", "D213"]\n\n'
        "[tool.ruff.lint.pydocstyle]\n"
        'convention = "google"\n\n'
        "[tool.mypy]\n"
        'python_version = "3.10"\n'
        "warn_return_any = true\n"
        "warn_unused_configs = true\n"
        "disallow_untyped_defs = true\n\n"
        "[tool.pytest.ini_options]\n"
        'addopts = "-ra -q"\n'
        'testpaths = ["tests"]\n'
        'pythonpath = ["src"]\n'
        f"{extra_pyproject}"
    )

    files: dict[str, str] = {
        ".gitignore": (
            ".venv/\n__pycache__/\n.pytest_cache/\n.ruff_cache/\n.env\nscratch/\n"
        ),
        "pyproject.toml": pyproject,
        "README.md": (
            f"# {project_name}\n\n"
            f"{description}\n\n"
            "## Arquitetura Modular (API vs. Impl)\n\n"
            f"- `src/{package_name}/api/`: contratos isolados (`Protocol`).\n"
            f"- `src/{package_name}/impl/`: implementacoes sem acoplamento cruzado.\n"
            f"- `src/{package_name}/bootstrap.py`: Composition Root unico.\n"
            f"- `src/{package_name}/cli.py`: ponto de entrada fino.\n"
        ),
        f"src/{package_name}/__init__.py": (
            f'"""Pacote principal de {project_name}."""\n'
        ),
        f"src/{package_name}/api/__init__.py": '"""Contratos de API isolados."""\n',
        f"src/{package_name}/api/repository.py": (
            '"""Contrato de persistencia de registros."""\n\n'
            "from typing import Protocol\n\n\n"
            "class RecordRepository(Protocol):\n"
            '    """Define operacoes de leitura e gravacao de registros."""\n\n'
            "    def save(self, record_id: str, payload: str) -> None:\n"
            '        """Persiste um registro associado ao identificador."""\n'
            "        ...\n\n"
            "    def get(self, record_id: str) -> str | None:\n"
            '        """Recupera o payload de um registro ou None se ausente."""\n'
            "        ...\n"
        ),
        f"src/{package_name}/api/notifier.py": (
            '"""Contrato de notificacao de eventos."""\n\n'
            "from typing import Protocol\n\n\n"
            "class EventNotifier(Protocol):\n"
            '    """Define envio de notificacoes de dominio."""\n\n'
            "    def notify(self, channel: str, message: str) -> None:\n"
            '        """Publica uma mensagem textual no canal informado."""\n'
            "        ...\n"
        ),
        f"src/{package_name}/api/service.py": (
            '"""Contrato publico do servico de fluxo."""\n\n'
            "from dataclasses import dataclass\n"
            "from typing import Protocol\n\n\n"
            "@dataclass(frozen=True)\n"
            "class ProcessResult:\n"
            '    """Resultado imutavel retornado pelo servico."""\n\n'
            "    record_id: str\n"
            "    stored: bool\n\n\n"
            "class WorkflowServiceContract(Protocol):\n"
            '    """Contrato de execucao do caso de uso principal."""\n\n'
            "    def process(self, record_id: str, payload: str) -> ProcessResult:\n"
            '        """Processa o registro e devolve o resultado consolidado."""\n'
            "        ...\n"
        ),
        f"src/{package_name}/impl/__init__.py": (
            '"""Implementacoes concretas isoladas."""\n'
        ),
        f"src/{package_name}/impl/memory_repository.py": (
            '"""Implementacao em memoria do contrato RecordRepository."""\n\n'
            f"from {package_name}.api.repository import RecordRepository\n\n\n"
            "class InMemoryRepository(RecordRepository):\n"
            '    """Armazena registros em dicionario interno para uso local."""\n\n'
            "    def __init__(self) -> None:\n"
            '        """Inicializa o armazenamento interno vazio."""\n'
            "        self._items: dict[str, str] = {}\n\n"
            "    def save(self, record_id: str, payload: str) -> None:\n"
            '        """Salva o registro em memoria.\n\n'
            "        Args:\n"
            "            record_id: Identificador do registro.\n"
            "            payload: Conteudo textual a armazenar.\n"
            '        """\n'
            "        self._items[record_id] = payload\n\n"
            "    def get(self, record_id: str) -> str | None:\n"
            '        """Busca o registro em memoria.\n\n'
            "        Args:\n"
            "            record_id: Identificador do registro.\n\n"
            "        Returns:\n"
            "            Payload armazenado ou None.\n"
            '        """\n'
            "        return self._items.get(record_id)\n"
        ),
        f"src/{package_name}/impl/console_notifier.py": (
            '"""Implementacao de notificacao em memoria/log."""\n\n'
            f"from {package_name}.api.notifier import EventNotifier\n\n\n"
            "class ConsoleNotifier(EventNotifier):\n"
            '    """Registra notificacoes emitidas em lista observavel."""\n\n'
            "    def __init__(self) -> None:\n"
            '        """Inicializa o historico de mensagens emitidas."""\n'
            "        self.messages: list[tuple[str, str]] = []\n\n"
            "    def notify(self, channel: str, message: str) -> None:\n"
            '        """Armazena a notificacao enviada para o canal.\n\n'
            "        Args:\n"
            "            channel: Canal de destino.\n"
            "            message: Texto da notificacao.\n"
            '        """\n'
            "        self.messages.append((channel, message))\n"
        ),
        f"src/{package_name}/impl/workflow_service.py": (
            '"""Implementacao do caso de uso usando contratos injetados."""\n\n'
            f"from {package_name}.api.notifier import EventNotifier\n"
            f"from {package_name}.api.repository import RecordRepository\n"
            f"from {package_name}.api.service import ProcessResult\n\n\n"
            "class WorkflowService:\n"
            '    """Orquestra persistencia e notificacao via contratos de API."""\n\n'
            "    def __init__(\n"
            "        self, repository: RecordRepository, notifier: EventNotifier\n"
            "    ) -> None:\n"
            '        """Inicializa o servico com dependencias injetadas.\n\n'
            "        Args:\n"
            "            repository: Contrato de persistencia.\n"
            "            notifier: Contrato de notificacao.\n"
            '        """\n'
            "        self._repository = repository\n"
            "        self._notifier = notifier\n\n"
            "    def process(self, record_id: str, payload: str) -> ProcessResult:\n"
            '        """Salva o registro e publica evento de conclusao.\n\n'
            "        Args:\n"
            "            record_id: Identificador do registro.\n"
            "            payload: Conteudo a processar.\n\n"
            "        Returns:\n"
            "            Resultado imutavel da operacao.\n"
            '        """\n'
            "        self._repository.save(record_id, payload)\n"
            '        self._notifier.notify("workflow", f"Processed {record_id}")\n'
            "        return ProcessResult(record_id=record_id, stored=True)\n"
        ),
        f"src/{package_name}/bootstrap.py": (
            '"""Composition Root responsavel pelo wiring de implementacoes."""\n\n'
            f"from {package_name}.api.service import WorkflowServiceContract\n"
            f"from {package_name}.impl.console_notifier import ConsoleNotifier\n"
            f"from {package_name}.impl.memory_repository import InMemoryRepository\n"
            f"from {package_name}.impl.workflow_service import WorkflowService\n\n\n"
            "def build_workflow_service() -> WorkflowServiceContract:\n"
            '    """Instancia e conecta as implementacoes concretas do servico.\n\n'
            "    Returns:\n"
            "        Servico pronto exposto sob o contrato publico da API.\n"
            '    """\n'
            "    repository = InMemoryRepository()\n"
            "    notifier = ConsoleNotifier()\n"
            "    return WorkflowService(repository=repository, notifier=notifier)\n"
        ),
        f"src/{package_name}/cli.py": (
            '"""Entrada fina de CLI delegando montagem ao Composition Root."""\n\n'
            "import argparse\n"
            f"from {package_name}.bootstrap import build_workflow_service\n\n\n"
            "def main() -> None:\n"
            '    """Executa o comando principal da aplicacao."""\n'
            f'    parser = argparse.ArgumentParser(prog="{project_name}")\n'
            '    parser.add_argument("record_id", help="Identificador do registro.")\n'
            '    parser.add_argument("payload", help="Conteudo do registro.")\n'
            "    args = parser.parse_args()\n\n"
            "    service = build_workflow_service()\n"
            "    result = service.process(args.record_id, args.payload)\n"
            '    print(f"OK: {result.record_id} stored={result.stored}")\n'
        ),
        "tests/test_workflow_service.py": (
            '"""Testes unitarios do servico usando fakes de contrato."""\n\n'
            f"from {package_name}.bootstrap import build_workflow_service\n"
            f"from {package_name}.impl.workflow_service import WorkflowService\n\n\n"
            "class FakeRepository:\n"
            '    """Stub em memoria para o protocolo RecordRepository."""\n\n'
            "    def __init__(self) -> None:\n"
            '        """Inicializa armazenamento do stub."""\n'
            "        self.saved: dict[str, str] = {}\n\n"
            "    def save(self, record_id: str, payload: str) -> None:\n"
            '        """Registra chamada de gravacao."""\n'
            "        self.saved[record_id] = payload\n\n"
            "    def get(self, record_id: str) -> str | None:\n"
            '        """Consulta registro gravado no stub."""\n'
            "        return self.saved.get(record_id)\n\n\n"
            "class FakeNotifier:\n"
            '    """Stub em memoria para o protocolo EventNotifier."""\n\n'
            "    def __init__(self) -> None:\n"
            '        """Inicializa lista de eventos recebidos."""\n'
            "        self.events: list[tuple[str, str]] = []\n\n"
            "    def notify(self, channel: str, message: str) -> None:\n"
            '        """Registra evento publicado."""\n'
            "        self.events.append((channel, message))\n\n\n"
            "def test_workflow_service_uses_injected_contracts() -> None:\n"
            '    """Valida execucao do servico sem acoplamento a adapters reais."""\n'
            "    repo = FakeRepository()\n"
            "    notifier = FakeNotifier()\n"
            "    service = WorkflowService(repository=repo, notifier=notifier)\n\n"
            '    result = service.process("rec-1", "dados")\n\n'
            '    assert result.record_id == "rec-1"\n'
            "    assert result.stored is True\n"
            '    assert repo.saved == {"rec-1": "dados"}\n'
            '    assert notifier.events == [("workflow", "Processed rec-1")]\n\n\n'
            "def test_bootstrap_wires_service() -> None:\n"
            '    """Valida o Composition Root end-to-end."""\n'
            "    service = build_workflow_service()\n"
            '    result = service.process("rec-2", "ok")\n'
            "    assert result.stored is True\n"
        ),
    }

    if enforcer == "tach":
        files["tach.toml"] = generate_enforcer_config("tach", package_name)

    return files


def scaffold_modular_project(
    output_dir: Path,
    project_name: str,
    package_name: str | None = None,
    description: str = "Servico modular com separacao estrita API vs. Impl.",
    enforcer: str = "import-linter",
    dry_run: bool = False,
) -> list[str]:
    """Cria um projeto Python modular completo seguindo API vs. Impl.

    Args:
        output_dir: Diretorio de destino do novo projeto.
        project_name: Nome do projeto (ex.: 'billing-service').
        package_name: Nome opcional do pacote Python (derivado se omitido).
        description: Descricao resumida do projeto.
        enforcer: Ferramenta de enforcement ('import-linter' ou 'tach').
        dry_run: Se True, apenas retorna os arquivos planejados sem gravar.

    Returns:
        Lista ordenada de caminhos relativos dos arquivos planejados/criados.

    Raises:
        ValueError: Se o enforcer ou o nome do pacote forem invalidos.
        FileExistsError: Se `output_dir` ja existir e nao estiver vazio.
    """
    if enforcer not in ("import-linter", "tach"):
        raise ValueError("O parametro 'enforcer' deve ser 'import-linter' ou 'tach'.")

    resolved_pkg = (
        normalize_package_name(package_name)
        if package_name is not None
        else normalize_package_name(project_name)
    )
    planned = _build_scaffold_files(
        project_name=project_name.strip(),
        package_name=resolved_pkg,
        description=description.strip(),
        enforcer=enforcer,
    )
    file_list = sorted(planned.keys())
    if dry_run:
        return file_list

    resolved_out = output_dir.resolve()
    if resolved_out.exists() and any(resolved_out.iterdir()):
        raise FileExistsError(
            f"Diretorio de destino ja existe e nao esta vazio: {resolved_out}"
        )

    for rel_path, content in planned.items():
        full_path = resolved_out / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content, encoding="utf-8")

    return file_list


def _format_audit_human(report: BoundaryReport) -> str:
    """Formata o relatorio de auditoria para leitura humana no terminal.

    Args:
        report: Relatorio consolidado retornado por `audit_boundaries`.

    Returns:
        Texto formatado com resumo e lista de apontamentos.
    """
    status = "APROVADO" if report.approved else "REPROVADO"
    lines = [
        f"Auditoria API vs. Impl: {report.target}",
        f"Status: {status} | Arquivos: {report.scanned_files} | "
        f"Erros: {report.error_count} | Alertas: {report.warning_count}",
    ]
    if not report.findings:
        lines.append("Nenhuma violacao de fronteira encontrada.")
        return "\n".join(lines)

    for finding in report.findings:
        loc = f"{finding.path}:{finding.line}" if finding.line else finding.path
        lines.append(
            f"[{finding.severity.upper()}] {finding.rule_id} ({loc}): "
            f"{finding.message}"
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Constroi o parser de linha de comando da CLI de fronteiras.

    Returns:
        Instancia configurada de `argparse.ArgumentParser`.
    """
    parser = argparse.ArgumentParser(
        prog="boundary_cli",
        description="Auditoria AST, scaffolding e enforcement API vs. Impl.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    audit_parser = subparsers.add_parser(
        "audit", help="Audita fronteiras de importacao em um repositorio Python."
    )
    audit_parser.add_argument("repo_dir", help="Caminho do repositorio alvo.")
    audit_parser.add_argument(
        "--composition-roots",
        default=None,
        help="Lista separada por virgulas de modulos aceitos como Composition Root.",
    )
    audit_parser.add_argument(
        "--json", action="store_true", help="Emite o resultado em JSON."
    )

    scaffold_parser = subparsers.add_parser(
        "scaffold", help="Gera esqueleto modular API vs. Impl pronto para uso."
    )
    scaffold_parser.add_argument("--name", required=True, help="Nome do projeto.")
    scaffold_parser.add_argument("--output", required=True, help="Diretorio de saida.")
    scaffold_parser.add_argument(
        "--package", default=None, help="Nome do pacote Python (opcional)."
    )
    scaffold_parser.add_argument(
        "--description",
        default="Servico modular com separacao estrita API vs. Impl.",
        help="Descricao do projeto.",
    )
    scaffold_parser.add_argument(
        "--enforcer",
        choices=("import-linter", "tach"),
        default="import-linter",
        help="Ferramenta estatica configurada no scaffold.",
    )
    scaffold_parser.add_argument(
        "--dry-run", action="store_true", help="Apenas lista arquivos sem gravar."
    )
    scaffold_parser.add_argument(
        "--json", action="store_true", help="Emite o resultado em JSON."
    )

    config_parser = subparsers.add_parser(
        "config", help="Emite configuracao pronta de enforcement de fronteiras."
    )
    config_parser.add_argument(
        "--tool",
        choices=SUPPORTED_CONFIG_TOOLS,
        required=True,
        help="Ferramenta de enforcement alvo.",
    )
    config_parser.add_argument(
        "--package", required=True, help="Nome do pacote ou namespace raiz."
    )
    config_parser.add_argument(
        "--output", default=None, help="Arquivo opcional para gravar a configuracao."
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Executa a CLI de fronteiras API vs. Impl.

    Args:
        argv: Lista opcional de argumentos de linha de comando.

    Returns:
        Codigo de saida do processo (0 sucesso, 1 violacao, 2 erro de uso).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "audit":
            roots = (
                [item.strip() for item in args.composition_roots.split(",")]
                if args.composition_roots
                else None
            )
            report = audit_boundaries(Path(args.repo_dir), composition_roots=roots)
            if args.json:
                print(json.dumps(asdict(report), indent=2, ensure_ascii=False))
            else:
                print(_format_audit_human(report))
            return 0 if report.approved else 1

        if args.command == "scaffold":
            files = scaffold_modular_project(
                output_dir=Path(args.output),
                project_name=args.name,
                package_name=args.package,
                description=args.description,
                enforcer=args.enforcer,
                dry_run=args.dry_run,
            )
            payload: dict[str, Any] = {
                "project_name": args.name,
                "enforcer": args.enforcer,
                "dry_run": args.dry_run,
                "file_count": len(files),
                "files": files,
            }
            if args.json:
                print(json.dumps(payload, indent=2, ensure_ascii=False))
            else:
                verb = "Planejados" if args.dry_run else "Criados"
                print(f"{verb} {len(files)} arquivos em {args.output}:")
                for rel in files:
                    print(f"  - {rel}")
            return 0

        if args.command == "config":
            rendered = generate_enforcer_config(args.tool, args.package)
            if args.output:
                out_path = Path(args.output)
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_text(rendered, encoding="utf-8")
                print(f"Configuracao gravada em {out_path}")
            else:
                print(rendered, end="")
            return 0
    except (FileExistsError, FileNotFoundError, NotADirectoryError, ValueError) as err:
        print(f"Erro: {err}", file=sys.stderr)
        return 2
    except OSError as err:
        print(f"Erro de I/O: {err}", file=sys.stderr)
        return 2

    return 2


if __name__ == "__main__":
    sys.exit(main())
