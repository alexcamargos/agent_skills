"""Testes unitarios, de conformidade e seguranca para api-impl-modularization."""

import importlib.util
import re
import sys
from pathlib import Path
from types import ModuleType

import pytest

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import (
    check_skill_warnings,
    validate_skill_directory,
    validate_skill_evals,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "api-impl-modularization"


def _load_cli_module() -> ModuleType:
    """Carrega dinamicamente o modulo standalone boundary_cli.py da skill.

    Returns:
        Modulo Python carregado contendo funcoes de audit, scaffold e config.
    """
    module_path = SKILL_DIR / "scripts" / "boundary_cli.py"
    spec = importlib.util.spec_from_file_location(
        "api_impl_modularization_cli", module_path
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["api_impl_modularization_cli"] = module
    spec.loader.exec_module(module)
    return module


def test_api_impl_modularization_metadata_and_topology() -> None:
    """Valida topologia, frontmatter YAML, evals e ausencia de alertas de TOC."""
    assert SKILL_DIR.is_dir()
    assert (SKILL_DIR / "SKILL.md").is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "evals.json").is_file()
    assert (SKILL_DIR / "scripts" / "boundary_cli.py").is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "api-impl-modularization"
    assert "composition root" in metadata.description.lower()
    assert check_skill_warnings(SKILL_DIR) == []

    suite = validate_skill_evals(SKILL_DIR)
    assert suite.skill == "api-impl-modularization"
    assert sum(1 for case in suite.cases if case.should_trigger) >= 3
    assert sum(1 for case in suite.cases if not case.should_trigger) >= 1


def test_api_impl_modularization_security_audit() -> None:
    """Garante aprovacao integral da skill pelo auditor estatico de seguranca."""
    result = LocalSecurityAuditor.audit_skill(SKILL_DIR)
    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert result.findings == []


def test_references_and_examples_exist_and_cover_core_tools() -> None:
    """Verifica presenca e conteudo essencial das referencias e do exemplo."""
    expected_files = [
        SKILL_DIR / "references" / "fronteiras-e-composition-root.md",
        SKILL_DIR / "references" / "enforcement-ci-cd.md",
        SKILL_DIR / "examples" / "refatoracao-api-impl-python.md",
    ]
    for file_path in expected_files:
        assert file_path.is_file()
        assert file_path.read_text(encoding="utf-8").strip()

    ci_text = (SKILL_DIR / "references" / "enforcement-ci-cd.md").read_text(
        encoding="utf-8"
    )
    for token in (
        "import-linter",
        "tach",
        "dependency-cruiser",
        "eslint-plugin-boundaries",
        "ArchUnit",
    ):
        assert token in ci_text


def test_normalize_package_name() -> None:
    """Valida normalizacao de nomes de projeto para pacotes Python validos."""
    cli = _load_cli_module()
    assert cli.normalize_package_name("billing-service") == "billing_service"
    assert cli.normalize_package_name("2026 Auth API") == "pkg_2026_auth_api"
    with pytest.raises(ValueError):
        cli.normalize_package_name("!!!")


def test_scaffold_produces_audit_clean_repository(tmp_path: Path) -> None:
    """Garante que projetos gerados via scaffold passam no auditor sem erros."""
    cli = _load_cli_module()
    target_il = tmp_path / "billing-service"

    planned = cli.scaffold_modular_project(
        output_dir=target_il,
        project_name="billing-service",
        enforcer="import-linter",
        dry_run=True,
    )
    assert not target_il.exists()
    assert "src/billing_service/bootstrap.py" in planned
    assert "src/billing_service/api/repository.py" in planned
    assert "src/billing_service/impl/workflow_service.py" in planned

    created = cli.scaffold_modular_project(
        output_dir=target_il,
        project_name="billing-service",
        enforcer="import-linter",
    )
    assert created == planned
    report_il = cli.audit_boundaries(target_il)
    assert report_il.approved is True
    assert report_il.error_count == 0
    assert report_il.warning_count == 0

    target_tach = tmp_path / "orders-service"
    cli.scaffold_modular_project(
        output_dir=target_tach,
        project_name="orders-service",
        enforcer="tach",
    )
    assert (target_tach / "tach.toml").is_file()
    report_tach = cli.audit_boundaries(target_tach)
    assert report_tach.approved is True
    assert report_tach.error_count == 0
    assert report_tach.warning_count == 0

    with pytest.raises(FileExistsError):
        cli.scaffold_modular_project(
            output_dir=target_il, project_name="billing-service"
        )


def test_audit_detects_all_boundary_violations_and_warnings(tmp_path: Path) -> None:
    """Verifica deteccao de MOD-001..MOD-006 incluindo imports relativos."""
    cli = _load_cli_module()
    repo = tmp_path / "coupled-service"
    pkg = repo / "src" / "coupled"
    (pkg / "api").mkdir(parents=True)
    (pkg / "impl").mkdir(parents=True)

    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "api" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "impl" / "__init__.py").write_text("", encoding="utf-8")

    # MOD-001 (api -> impl) e MOD-002 (api -> api relativo)
    (pkg / "api" / "orders.py").write_text(
        "from . import customers\n"
        "from coupled.impl.db_repo import DbRepo\n",
        encoding="utf-8",
    )
    (pkg / "api" / "customers.py").write_text("class Customer: ...\n", encoding="utf-8")

    # MOD-003 (impl -> impl)
    (pkg / "impl" / "db_repo.py").write_text("class DbRepo: ...\n", encoding="utf-8")
    (pkg / "impl" / "order_service.py").write_text(
        "from .db_repo import DbRepo\n",
        encoding="utf-8",
    )

    # MOD-004 (modulo fora do Composition Root importa impl)
    (pkg / "handlers.py").write_text(
        "from coupled.impl.order_service import DbRepo\n",
        encoding="utf-8",
    )

    report = cli.audit_boundaries(repo)
    assert report.approved is False
    rule_ids = {finding.rule_id for finding in report.findings}
    assert "MOD-001" in rule_ids
    assert "MOD-002" in rule_ids
    assert "MOD-003" in rule_ids
    assert "MOD-004" in rule_ids
    assert "MOD-005" in rule_ids
    assert "MOD-006" in rule_ids


def test_audit_allows_same_impl_subpackage_slice(tmp_path: Path) -> None:
    """Permite imports internos dentro do mesmo subpacote de implementacao."""
    cli = _load_cli_module()
    repo = tmp_path / "sliced-service"
    pkg = repo / "src" / "sliced"
    (pkg / "api").mkdir(parents=True)
    (pkg / "impl" / "postgres").mkdir(parents=True)
    (repo / "tach.toml").write_text('source_roots = ["src"]\n', encoding="utf-8")

    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "api" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "api" / "repo.py").write_text("class Repo: ...\n", encoding="utf-8")
    (pkg / "impl" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "impl" / "postgres" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "impl" / "postgres" / "mapper.py").write_text(
        "def to_row() -> dict[str, str]: return {}\n", encoding="utf-8"
    )
    (pkg / "impl" / "postgres" / "client.py").write_text(
        "from sliced.api.repo import Repo\n"
        "from sliced.impl.postgres.mapper import to_row\n",
        encoding="utf-8",
    )
    (pkg / "bootstrap.py").write_text(
        "from sliced.impl.postgres.client import Repo\n", encoding="utf-8"
    )

    report = cli.audit_boundaries(repo)
    assert report.approved is True
    assert report.error_count == 0
    assert report.warning_count == 0


@pytest.mark.parametrize(
    ("tool", "expected_token"),
    [
        ("import-linter", "[tool.importlinter]"),
        ("tach", 'source_roots = ["src"]'),
        ("dependency-cruiser", "api-no-impl-imports"),
        ("eslint-boundaries", "eslint-plugin-boundaries"),
        ("archunit", "ModularizationArchitectureTest"),
    ],
)
def test_generate_enforcer_config_supports_all_tools(
    tool: str, expected_token: str
) -> None:
    """Valida geracao de configuracoes para todas as ferramentas suportadas."""
    cli = _load_cli_module()
    rendered = cli.generate_enforcer_config(tool, "acme_billing")
    assert expected_token in rendered

    with pytest.raises(ValueError):
        cli.generate_enforcer_config("ferramenta-inexistente", "acme_billing")


def test_cli_importing_impl_without_bootstrap_triggers_mod_004(tmp_path: Path) -> None:
    """Garante que cli.py importando impl/ sem bootstrap.py dispara MOD-004."""
    cli = _load_cli_module()
    repo = tmp_path / "cli-coupled"
    pkg = repo / "src" / "orders"
    (pkg / "api").mkdir(parents=True)
    (pkg / "impl").mkdir(parents=True)
    (repo / "tach.toml").write_text('source_roots = ["src"]\n', encoding="utf-8")

    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "api" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "api" / "repo.py").write_text("class Repo: ...\n", encoding="utf-8")
    (pkg / "impl" / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "impl" / "sqlite_repo.py").write_text(
        "class SqliteRepo: ...\n", encoding="utf-8"
    )
    (pkg / "cli.py").write_text(
        "from orders.impl.sqlite_repo import SqliteRepo\n", encoding="utf-8"
    )

    default_report = cli.audit_boundaries(repo)
    assert default_report.approved is False
    rule_ids = {f.rule_id for f in default_report.findings}
    assert "MOD-004" in rule_ids
    assert "MOD-006" in rule_ids

    explicit_report = cli.audit_boundaries(repo, composition_roots=["cli"])
    assert explicit_report.approved is True
    assert explicit_report.error_count == 0


def test_dependency_cruiser_regex_allows_bootstrap_entry_files() -> None:
    """Valida que pathNot em dependency-cruiser nao bloqueia src/bootstrap.ts."""
    cli = _load_cli_module()
    cfg = cli.generate_enforcer_config("dependency-cruiser", "acme")
    match = re.search(r'pathNot:\s*"([^"]+)"', cfg.split("only-composition-root")[1])
    assert match is not None
    # Em JS, \\. dentro de string literal representa \. na regex final
    pattern = re.compile(match.group(1).replace("\\\\", "\\"))
    assert pattern.search("src/bootstrap.ts") is not None
    assert pattern.search("src/main.ts") is not None
    assert pattern.search("src/index.ts") is not None
    assert pattern.search("src/impl/db.ts") is not None
    assert pattern.search("src/handlers/order.ts") is None
