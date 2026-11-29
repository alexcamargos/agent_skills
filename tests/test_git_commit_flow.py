"""Testes de conformidade, contrato e seguranca para a skill git-commit-flow."""

from pathlib import Path

import pytest

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import (
    MAX_SKILL_BODY_LINES,
    RESERVED_NAME_WORDS,
    check_skill_warnings,
    validate_skill_directory,
    validate_skill_evals,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "git-commit-flow"
SKILL_FILE = SKILL_DIR / "SKILL.md"
REF_FILE = SKILL_DIR / "references" / "conventional-commits-ptbr.md"

CANONICAL_COMMIT_TYPES = (
    "feat",
    "fix",
    "test",
    "docs",
    "chore",
    "refactor",
    "perf",
    "ci",
    "data",
)


def test_git_commit_flow_topology_and_metadata() -> None:
    """Valida topologia plana, frontmatter YAML, evals e ausencia de alertas."""
    assert SKILL_DIR.is_dir()
    assert SKILL_FILE.is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "evals.json").is_file()
    assert REF_FILE.is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "git-commit-flow"
    assert "conventional commits" in metadata.description.lower()
    assert check_skill_warnings(SKILL_DIR) == []

    suite = validate_skill_evals(SKILL_DIR)
    assert suite.skill == "git-commit-flow"
    assert sum(1 for case in suite.cases if case.should_trigger) >= 3
    assert sum(1 for case in suite.cases if not case.should_trigger) >= 1


def test_git_commit_flow_security_audit() -> None:
    """Garante aprovacao integral da skill pelo auditor estatico de seguranca."""
    result = LocalSecurityAuditor.audit_skill(SKILL_DIR)
    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert result.findings == []


def test_git_commit_flow_body_size_and_platform_agnosticism() -> None:
    """Verifica limite de 500 linhas e ausencia de palavras reservadas."""
    content = SKILL_FILE.read_text(encoding="utf-8")
    _, _, body = content.split("---", 2)
    assert len(body.splitlines()) <= MAX_SKILL_BODY_LINES

    lowered = content.lower()
    for word in RESERVED_NAME_WORDS:
        assert word not in lowered


def test_git_commit_flow_covers_required_workflow_steps() -> None:
    """Valida cobertura integral das cinco etapas e regras obrigatorias do fluxo."""
    content = SKILL_FILE.read_text(encoding="utf-8")
    required_tokens = (
        "git status --short",
        "git diff",
        "data/",
        "scratch/",
        ".env",
        ".gitignore",
        "1 a 2 arquivos",
        "BREAKING CHANGE",
        "git push",
        "git log",
        "https://www.conventionalcommits.org/pt-br/v1.0.0/",
        "## Quando Usar",
        "## Metodologia Passo a Passo",
        "## Regras e Boas Práticas",
        "## Formato de Saída",
    )
    for token in required_tokens:
        assert token in content, f"Token obrigatorio ausente em SKILL.md: {token}"


@pytest.mark.parametrize("commit_type", CANONICAL_COMMIT_TYPES)
def test_git_commit_flow_documents_canonical_commit_types(commit_type: str) -> None:
    """Garante que todos os tipos canonicos estao documentados no SKILL.md."""
    content = SKILL_FILE.read_text(encoding="utf-8")
    assert f"`{commit_type}`" in content


def test_git_commit_flow_reference_covers_spec_and_hygiene() -> None:
    """Verifica que o guia de referencia cobre gramatica v1.0.0, SemVer e higiene."""
    ref_text = REF_FILE.read_text(encoding="utf-8")
    assert ref_text.strip()
    for token in (
        "## Sumário",
        "https://www.conventionalcommits.org/pt-br/v1.0.0/",
        "BREAKING CHANGE",
        "MAJOR",
        "MINOR",
        "PATCH",
        "data/",
        "scratch/",
        ".env",
    ):
        assert token in ref_text
