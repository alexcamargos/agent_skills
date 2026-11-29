"""Testes unitarios, de conformidade e seguranca para data-project-architecture."""

import importlib.util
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
SKILL_DIR = REPO_ROOT / "skills" / "data-project-architecture"


def _load_cli_module() -> ModuleType:
    """Carrega dinamicamente o modulo standalone data_arch_cli.py da skill.

    Returns:
        Modulo Python carregado contendo funcoes de scaffold, audit e manifest.
    """
    module_path = SKILL_DIR / "scripts" / "data_arch_cli.py"
    spec = importlib.util.spec_from_file_location(
        "data_project_architecture_cli", module_path
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["data_project_architecture_cli"] = module
    spec.loader.exec_module(module)
    return module


def test_data_project_architecture_metadata_and_topology() -> None:
    """Valida topologia, frontmatter YAML, evals e ausencia de alertas de TOC."""
    assert SKILL_DIR.is_dir()
    assert (SKILL_DIR / "SKILL.md").is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "evals.json").is_file()
    assert (SKILL_DIR / "scripts" / "data_arch_cli.py").is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "data-project-architecture"
    assert "medallion" in metadata.description.lower()
    assert check_skill_warnings(SKILL_DIR) == []

    suite = validate_skill_evals(SKILL_DIR)
    assert suite.skill == "data-project-architecture"
    assert sum(1 for case in suite.cases if case.should_trigger) >= 3
    assert sum(1 for case in suite.cases if not case.should_trigger) >= 1


def test_data_project_architecture_security_audit() -> None:
    """Garante aprovacao integral da skill pelo auditor estatico de seguranca."""
    result = LocalSecurityAuditor.audit_skill(SKILL_DIR)
    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert result.findings == []


def test_references_and_examples_exist_and_cover_precedence() -> None:
    """Verifica presenca e conteudo essencial das referencias e exemplos."""
    expected_files = [
        SKILL_DIR / "references" / "ccds-v2-e-precedencia.md",
        SKILL_DIR / "references" / "particionamento-e-linhagem.md",
        SKILL_DIR / "references" / "reprodutibilidade-e-relatorios.md",
        SKILL_DIR / "examples" / "projeto-referencia-e-migracao.md",
    ]
    for file_path in expected_files:
        assert file_path.is_file()
        assert file_path.read_text(encoding="utf-8").strip()

    precedence_text = (
        SKILL_DIR / "references" / "ccds-v2-e-precedencia.md"
    ).read_text(encoding="utf-8")
    assert "Nível 1" in precedence_text
    assert "src/<package_name>/" in precedence_text
    assert "Cookiecutter Data Science" in precedence_text


def test_normalize_package_name_handles_hyphens_and_digits() -> None:
    """Valida normalizacao de nomes de projeto para identificadores Python."""
    cli = _load_cli_module()
    assert cli.normalize_package_name("analise-credito-2026") == "analise_credito_2026"
    assert cli.normalize_package_name("2026 Eleicoes") == "pkg_2026_eleicoes"
    with pytest.raises(ValueError):
        cli.normalize_package_name("!!!")


def test_scaffold_produces_audit_clean_repository(tmp_path: Path) -> None:
    """Garante que um projeto criado por scaffold passa no auditor sem erros."""
    cli = _load_cli_module()
    target = tmp_path / "credito-analytics"

    dry_files = cli.scaffold_project(
        output_dir=target,
        project_name="credito-analytics",
        dry_run=True,
    )
    assert not target.exists()
    assert "pyproject.toml" in dry_files
    assert "src/credito_analytics/config.py" in dry_files

    created = cli.scaffold_project(
        output_dir=target,
        project_name="credito-analytics",
        description="Pipeline analitico de credito.",
    )
    assert created == dry_files
    assert (target / "data" / "raw" / ".gitkeep").is_file()
    assert (target / "scratch" / ".gitkeep").is_file()
    pyproject_text = (target / "pyproject.toml").read_text(encoding="utf-8")
    assert "[dependency-groups]" in pyproject_text
    assert "[project.optional-dependencies]" not in pyproject_text

    report = cli.audit_repository(target)
    assert report.approved is True
    assert report.error_count == 0
    assert report.warning_count == 0

    with pytest.raises(FileExistsError):
        cli.scaffold_project(output_dir=target, project_name="credito-analytics")


def test_audit_detects_blocking_and_warning_violations(tmp_path: Path) -> None:
    """Verifica deteccao de antipadroes bloqueantes e recomendacoes de higiene."""
    cli = _load_cli_module()
    repo = tmp_path / "repo-legado"
    (repo / "src" / "demo" / "dashboard").mkdir(parents=True)
    (repo / "data" / "raw").mkdir(parents=True)
    (repo / "notebooks").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)

    (repo / "src" / "demo" / "__init__.py").write_text("", encoding="utf-8")
    (repo / "baixar_dados.py").write_text("print('root script')\n", encoding="utf-8")
    (repo / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    (repo / "src" / "demo" / "transform.py").write_text(
        'import sys\nsys.path.append("..")\n'
        'BAD = "C:/Users/dev/secret.csv"\n'
        'open("data/raw/x.csv", "w").write("1")\n',
        encoding="utf-8",
    )
    (repo / "src" / "demo" / "dashboard" / "app.py").write_text(
        'PATH = "data/raw/vendas.csv"\n', encoding="utf-8"
    )
    (repo / "tests" / "test_old.py").write_text(
        "import unittest\n", encoding="utf-8"
    )
    (repo / "data" / "raw" / "dados.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    (repo / "notebooks" / "Untitled.ipynb").write_text("{}", encoding="utf-8")

    report = cli.audit_repository(repo)
    assert report.approved is False
    rule_ids = {finding.rule_id for finding in report.findings}
    assert "ARCH-001" in rule_ids
    assert "ARCH-004" in rule_ids
    assert "ARCH-005" in rule_ids
    assert "ARCH-006" in rule_ids
    assert "ARCH-007" in rule_ids
    assert "ARCH-008" in rule_ids
    assert "ARCH-009" in rule_ids
    assert "ARCH-011" in rule_ids
    assert "ARCH-012" in rule_ids
    assert "ARCH-013" in rule_ids
    assert "ARCH-014" in rule_ids
    assert "ARCH-015" in rule_ids


def test_manifest_create_and_verify_integrity(tmp_path: Path) -> None:
    """Valida geracao e conferencia SHA-256 em data/raw/ com modo normal e strict."""
    cli = _load_cli_module()
    raw_dir = tmp_path / "data" / "raw"
    sample = raw_dir / "ibge" / "2026" / "populacao_2026.csv"
    sample.parent.mkdir(parents=True)
    sample.write_text("uf,pop\nSP,45000000\n", encoding="utf-8")
    (raw_dir / ".gitkeep").write_text("", encoding="utf-8")

    manifest_file = raw_dir / "manifest.sha256.json"
    created = cli.create_raw_manifest(raw_dir, manifest_file)
    assert created["file_count"] == 1
    assert created["files"][0]["path"] == "ibge/2026/populacao_2026.csv"

    ok_check = cli.verify_raw_manifest(raw_dir, manifest_file)
    assert ok_check["ok"] is True
    assert ok_check["missing"] == []
    assert ok_check["modified"] == []

    # Novo arquivo em modo append-only passa no modo padrao e reprova em strict
    extra = raw_dir / "ibge" / "2026" / "pib_2026.csv"
    extra.write_text("uf,pib\nSP,3000\n", encoding="utf-8")
    append_check = cli.verify_raw_manifest(raw_dir, manifest_file, strict=False)
    assert append_check["ok"] is True
    assert append_check["unexpected"] == ["ibge/2026/pib_2026.csv"]

    strict_check = cli.verify_raw_manifest(raw_dir, manifest_file, strict=True)
    assert strict_check["ok"] is False

    # Adulteracao de arquivo existente reprova imediatamente
    sample.write_text("uf,pop\nSP,99999999\n", encoding="utf-8")
    tampered = cli.verify_raw_manifest(raw_dir, manifest_file)
    assert tampered["ok"] is False
    assert tampered["modified"] == ["ibge/2026/populacao_2026.csv"]
