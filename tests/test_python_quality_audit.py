"""Testes unitarios, de conformidade e seguranca para python-quality-audit."""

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
SKILL_DIR = REPO_ROOT / "skills" / "python-quality-audit"


def _load_cli_module() -> ModuleType:
    """Carrega dinamicamente o modulo standalone quality_audit_cli.py da skill.

    Returns:
        Modulo Python carregado com as funcoes de auditoria e geracao de config.
    """
    module_path = SKILL_DIR / "scripts" / "quality_audit_cli.py"
    spec = importlib.util.spec_from_file_location(
        "python_quality_audit_cli", module_path
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["python_quality_audit_cli"] = module
    spec.loader.exec_module(module)
    return module


def test_python_quality_audit_metadata_and_topology() -> None:
    """Valida topologia plana, frontmatter, evals e ausencia de alertas de TOC."""
    assert SKILL_DIR.is_dir()
    assert (SKILL_DIR / "SKILL.md").is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "evals.json").is_file()
    assert (SKILL_DIR / "references" / "astral-toolchain-and-refactoring.md").is_file()
    assert (SKILL_DIR / "scripts" / "quality_audit_cli.py").is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "python-quality-audit"
    desc_lower = metadata.description.lower()
    assert "uv" in desc_lower
    assert "ruff" in desc_lower
    assert "pytest" in desc_lower
    assert check_skill_warnings(SKILL_DIR) == []

    suite = validate_skill_evals(SKILL_DIR)
    assert suite.skill == "python-quality-audit"
    assert sum(1 for case in suite.cases if case.should_trigger) >= 3
    assert sum(1 for case in suite.cases if not case.should_trigger) >= 1


def test_python_quality_audit_security_audit() -> None:
    """Garante aprovacao integral da skill pelo auditor estatico de seguranca."""
    result = LocalSecurityAuditor.audit_skill(SKILL_DIR)
    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert result.findings == []


def test_skill_markdown_follows_template_and_project_rules() -> None:
    """Verifica secoes canonicas, toolchain Astral e ausencia de palavras reservadas."""
    skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    lowered = skill_text.lower()

    assert "claude" not in lowered
    assert "anthropic" not in lowered

    for token in (
        "## Quando Usar",
        "## Metodologia Passo a Passo",
        "## Regras e Boas Praticas",
        "## Formato de Saida",
        "uv run ruff check .",
        "uv run ruff format --check .",
        "uv run mypy",
        "uv run pytest --cov",
        "BLE001",
        "B014",
        "Google Style",
        "pytest-mock",
        "unittest.TestCase",
        "unittest.mock",
    ):
        assert token in skill_text

    ref_text = (
        SKILL_DIR / "references" / "astral-toolchain-and-refactoring.md"
    ).read_text(encoding="utf-8")
    for token in ("BLE001", "B014", 'convention = "google"', "mocker"):
        assert token in ref_text


def test_audit_project_approves_clean_modern_repo(tmp_path: Path) -> None:
    """Aprova repositorio Python 3.10+ alinhado a toolchain Astral e pytest."""
    cli = _load_cli_module()
    repo = tmp_path / "clean-app"
    (repo / "src" / "clean_app").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)

    (repo / "pyproject.toml").write_text(
        '[project]\nname = "clean-app"\nrequires-python = ">=3.10"\n\n'
        + cli.generate_pyproject_snippet("py310"),
        encoding="utf-8",
    )
    (repo / "src" / "clean_app" / "__init__.py").write_text(
        '"""Pacote principal."""\n', encoding="utf-8"
    )
    (repo / "src" / "clean_app" / "service.py").write_text(
        '"""Servico de exemplo com tipagem moderna e excecoes especificas."""\n\n'
        "from dataclasses import dataclass\n"
        "import logging\n\n"
        "logger = logging.getLogger(__name__)\n\n\n"
        "@dataclass(frozen=True)\n"
        "class Record:\n"
        '    """Registro tipado."""\n\n'
        "    name: str\n"
        "    tag: str | None = None\n\n\n"
        "def parse_count(raw: str) -> int:\n"
        '    """Converte texto numerico em inteiro.\n\n'
        "    Args:\n"
        "        raw: Valor textual de entrada.\n\n"
        "    Returns:\n"
        "        Numero inteiro convertido.\n\n"
        "    Raises:\n"
        "        ValueError: Se o valor nao representar um inteiro valido.\n"
        '    """\n'
        "    try:\n"
        "        return int(raw)\n"
        "    except ValueError:\n"
        '        logger.warning("Valor invalido recebido: %s", raw)\n'
        "        raise\n",
        encoding="utf-8",
    )
    (repo / "tests" / "test_service.py").write_text(
        '"""Testes unitarios do servico."""\n\n'
        "from clean_app.service import parse_count\n\n\n"
        "def test_parse_count_valid() -> None:\n"
        '    """Converte inteiro valido."""\n'
        '    assert parse_count("42") == 42\n',
        encoding="utf-8",
    )

    report = cli.audit_project(repo)
    assert report.approved is True
    assert report.critical_count == 0
    assert report.high_count == 0
    assert report.medium_count == 0
    assert report.low_count == 0
    assert report.scanned_files == 3
    assert report.findings == []


def test_audit_project_detects_all_quality_violations(tmp_path: Path) -> None:
    """Verifica deteccao deterministica de todas as regras PQA-001..PQA-008."""
    cli = _load_cli_module()
    repo = tmp_path / "dirty-app"
    (repo / "src" / "dirty").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)

    # PQA-001: pyproject.toml sem BLE001, B014 e convencao Google
    (repo / "pyproject.toml").write_text(
        '[tool.ruff.lint]\nselect = ["E", "F"]\n',
        encoding="utf-8",
    )
    # PQA-002: artefatos legados flake8 / isort
    (repo / ".flake8").write_text("[flake8]\nmax-line-length = 88\n", encoding="utf-8")
    (repo / "setup.cfg").write_text("[isort]\nprofile = black\n", encoding="utf-8")

    # PQA-003, PQA-004, PQA-006 e PQA-007
    (repo / "src" / "dirty" / "worker.py").write_text(
        '"""Modulo com antipadroes de qualidade."""\n\n'
        "from typing import Dict, List, Optional\n\n\n"
        "def process(items: List[Dict[str, Optional[str]]]) -> None:\n"
        '    """Processa itens.\n\n'
        "    Args:\n\n"
        "    Returns:\n"
        "        None.\n"
        '    """\n'
        "    try:\n"
        "        len(items)\n"
        "    except Exception:\n"
        "        pass\n"
        "    try:\n"
        "        len(items)\n"
        "    except:\n"
        "        ...\n",
        encoding="utf-8",
    )

    # PQA-005: unittest e unittest.mock
    (repo / "tests" / "test_legacy.py").write_text(
        '"""Teste legado em unittest."""\n\n'
        "import unittest\n"
        "from unittest.mock import patch\n\n\n"
        "class LegacyTest(unittest.TestCase):\n"
        '    """Classe legada."""\n\n'
        "    def test_noop(self) -> None:\n"
        '        """Teste trivial."""\n'
        "        self.assertTrue(bool(patch))\n",
        encoding="utf-8",
    )

    # PQA-008: erro de sintaxe Python
    (repo / "src" / "dirty" / "broken.py").write_text(
        "def broken(:\n    pass\n", encoding="utf-8"
    )

    report = cli.audit_project(repo)
    assert report.approved is False
    rule_ids = {finding.rule_id for finding in report.findings}
    for expected in (
        "PQA-001",
        "PQA-002",
        "PQA-003",
        "PQA-004",
        "PQA-005",
        "PQA-006",
        "PQA-007",
        "PQA-008",
    ):
        assert expected in rule_ids

    assert report.critical_count >= 5
    assert report.high_count >= 4
    assert report.medium_count >= 4
    assert report.low_count >= 1


def test_audit_project_flags_missing_pyproject_and_requirements(tmp_path: Path) -> None:
    """Sinaliza ausencia de pyproject.toml e presenca de requirements.txt."""
    cli = _load_cli_module()
    repo = tmp_path / "legacy-pip"
    repo.mkdir()
    (repo / "requirements.txt").write_text("requests==2.32.0\n", encoding="utf-8")

    report = cli.audit_project(repo)
    assert report.approved is False
    rule_ids = {finding.rule_id for finding in report.findings}
    assert "PQA-001" in rule_ids
    assert "PQA-002" in rule_ids

    with pytest.raises(NotADirectoryError):
        cli.audit_project(tmp_path / "nao-existe")


def test_extract_ruff_config_fallback_parses_multiline_select() -> None:
    """Valida parser fallback para Python 3.10 sem tomllib."""
    cli = _load_cli_module()
    toml_text = (
        "[tool.ruff.lint]\n"
        "select = [\n"
        '    "E", "F",\n'
        '    "BLE001",\n'
        '    "B014",\n'
        "]\n\n"
        "[tool.ruff.lint.pydocstyle]\n"
        'convention = "google"\n'
    )
    selected, convention = cli._extract_ruff_config_fallback(toml_text)
    assert {"E", "F", "BLE001", "B014"}.issubset(selected)
    assert convention == "google"


@pytest.mark.parametrize(
    ("target_version", "expected_mypy_version"),
    [
        ("py310", 'python_version = "3.10"'),
        ("py311", 'python_version = "3.11"'),
        ("py312", 'python_version = "3.12"'),
        ("py313", 'python_version = "3.13"'),
    ],
)
def test_generate_pyproject_snippet_supports_versions(
    target_version: str, expected_mypy_version: str
) -> None:
    """Valida geracao de trecho pyproject.toml para versoes Python 3.10+."""
    cli = _load_cli_module()
    snippet = cli.generate_pyproject_snippet(target_version)
    assert f'target-version = "{target_version}"' in snippet
    assert expected_mypy_version in snippet
    assert "BLE001" in snippet
    assert "B014" in snippet
    assert 'convention = "google"' in snippet

    with pytest.raises(ValueError, match="Versao alvo invalida"):
        cli.generate_pyproject_snippet("py38")


def test_format_report_markdown_renders_clean_and_violation_states(
    tmp_path: Path,
) -> None:
    """Garante formatacao Markdown objetiva com tabela de achados por severidade."""
    cli = _load_cli_module()
    clean_report = cli.QualityReport(
        target=str(tmp_path),
        approved=True,
        critical_count=0,
        high_count=0,
        medium_count=0,
        low_count=0,
        scanned_files=2,
        findings=[],
    )
    clean_md = cli.format_report_markdown(clean_report)
    assert "APROVADO" in clean_md
    assert "Nenhum desvio detectado" in clean_md

    dirty_report = cli.QualityReport(
        target=str(tmp_path),
        approved=False,
        critical_count=1,
        high_count=0,
        medium_count=0,
        low_count=0,
        scanned_files=1,
        findings=[
            cli.QualityFinding(
                rule_id="PQA-003",
                severity="critical",
                message="Captura generica proibida.",
                path="src/app.py",
                line=15,
            )
        ],
    )
    dirty_md = cli.format_report_markdown(dirty_report)
    assert "REPROVADO" in dirty_md
    assert "| critical | `PQA-003` | `src/app.py:15` |" in dirty_md


def test_audit_project_handles_non_utf8_python_file_without_crashing(
    tmp_path: Path,
) -> None:
    """Garante que arquivo .py fora de UTF-8 gera PQA-008 sem abortar auditoria."""
    cli = _load_cli_module()
    repo = tmp_path / "latin1-repo"
    (repo / "src").mkdir(parents=True)
    (repo / "pyproject.toml").write_text(
        cli.generate_pyproject_snippet("py310"), encoding="utf-8"
    )
    (repo / "src" / "latin1.py").write_bytes(b"# coment\xe1rio latin-1\nx = 1\n")
    (repo / "src" / "ok.py").write_text('"""Valido."""\n', encoding="utf-8")

    report = cli.audit_project(repo)
    assert report.approved is False
    assert report.scanned_files == 2
    pqa_008 = [f for f in report.findings if f.rule_id == "PQA-008"]
    assert len(pqa_008) == 1
    assert pqa_008[0].path == "src/latin1.py"
    assert "UTF-8" in pqa_008[0].message
