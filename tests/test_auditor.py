"""Testes unitarios para o orquestrador unificado de auditoria e badges."""

from pathlib import Path

import pytest
from pytest_mock import MockerFixture

from agent_skills.auditor import (
    BADGE_END_TAG,
    BADGE_START_TAG,
    AuditMode,
    UnifiedAuditReport,
    audit_skill,
    update_skill_readme_badge,
)
from agent_skills.gen_scanner import GenScanResult


def test_update_readme_creates_new_file(tmp_path: Path) -> None:
    """Verifica criacao automatica de README.md com badge quando inexistente."""
    skill_dir = tmp_path / "new-feature-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: new-feature-skill\n"
        "description: Skill recem criada para auditoria\n---\n# Conteudo",
        encoding="utf-8",
    )

    badge = "[![Badge](https://img.shields.io/badge/test-badge-green)](url)"
    readme_path = update_skill_readme_badge(skill_dir, badge)

    assert readme_path.is_file()
    content = readme_path.read_text(encoding="utf-8")
    assert BADGE_START_TAG in content
    assert BADGE_END_TAG in content
    assert badge in content
    assert "New Feature Skill" in content
    assert "Skill recem criada para auditoria" in content


def test_update_readme_existing_without_badge(tmp_path: Path) -> None:
    """Insere o bloco de badge apos o titulo em README preexistente."""
    skill_dir = tmp_path / "existing-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: existing-skill\ndescription: Descricao\n---\n# Doc",
        encoding="utf-8",
    )
    readme = skill_dir / "README.md"
    readme.write_text(
        "# Existing Skill\n\nDescricao original da skill.",
        encoding="utf-8",
    )

    badge = "[![Badge](https://img.shields.io/badge/Safe-green)](url)"
    update_skill_readme_badge(skill_dir, badge)

    content = readme.read_text(encoding="utf-8")
    expected_prefix = f"# Existing Skill\n\n{BADGE_START_TAG}"
    assert content.startswith(expected_prefix)
    assert "Descricao original da skill." in content


def test_update_readme_replaces_existing_badge(tmp_path: Path) -> None:
    """Substitui o conteudo anterior delimitado pelas tags de badge."""
    skill_dir = tmp_path / "updated-skill"
    skill_dir.mkdir()
    readme = skill_dir / "README.md"
    readme.write_text(
        f"# Title\n\n{BADGE_START_TAG}\n[Antigo](url)\n{BADGE_END_TAG}\n\nTexto.",
        encoding="utf-8",
    )

    new_badge = "[![Novo](https://img.shields.io/badge/Novo-green)](url)"
    update_skill_readme_badge(skill_dir, new_badge)

    content = readme.read_text(encoding="utf-8")
    assert "[Antigo](url)" not in content
    assert new_badge in content


def test_audit_skill_local_mode(tmp_path: Path) -> None:
    """Executa auditoria exclusivamente no modo local."""
    skill_dir = tmp_path / "local-audit-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: local-audit-skill\ndescription: Skill local\n---\n# Docs",
        encoding="utf-8",
    )

    report = audit_skill(skill_dir, mode=AuditMode.LOCAL, update_readme=True)
    assert isinstance(report, UnifiedAuditReport)
    assert report.is_safe is True
    assert report.severity == "SAFE"
    assert report.local_result is not None
    assert report.remote_result is None
    assert (skill_dir / "README.md").is_file()


def test_audit_skill_remote_mode(mocker: MockerFixture, tmp_path: Path) -> None:
    """Executa auditoria exclusivamente no modo remoto com chamada mockada."""
    skill_dir = tmp_path / "remote-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: remote-skill\ndescription: Skill remota\n---\n# Docs",
        encoding="utf-8",
    )

    mocker.patch(
        "agent_skills.gen_scanner.GenTrustHubScanner.scan_url",
        return_value=GenScanResult(
            skill_url="https://github.com/user/repo/tree/main/skills/remote-skill",
            severity="SAFE",
            is_safe=True,
            details={},
            badge_markdown="[![Remote Safe](badge.png)](link)",
        ),
    )

    report = audit_skill(
        skill_dir,
        mode=AuditMode.REMOTE,
        repo_url="https://github.com/user/repo",
        update_readme=True,
    )

    assert report.is_safe is True
    assert report.remote_result is not None
    assert report.local_result is None
    assert (skill_dir / "README.md").is_file()


def test_audit_skill_remote_missing_repo_url(tmp_path: Path) -> None:
    """Garante erro ao solicitar modo remoto sem fornecer a URL do repo."""
    skill_dir = tmp_path / "missing-url-skill"
    skill_dir.mkdir()

    with pytest.raises(ValueError, match="exige que uma 'repo_url' valida"):
        audit_skill(skill_dir, mode=AuditMode.REMOTE, repo_url=None)


def test_audit_skill_both_mode(mocker: MockerFixture, tmp_path: Path) -> None:
    """Executa auditoria combinada local e remota."""
    skill_dir = tmp_path / "both-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: both-skill\ndescription: Skill dupla\n---\n# Docs",
        encoding="utf-8",
    )

    mocker.patch(
        "agent_skills.gen_scanner.GenTrustHubScanner.scan_url",
        return_value=GenScanResult(
            skill_url="https://github.com/user/repo/tree/main/skills/both-skill",
            severity="SAFE",
            is_safe=True,
            details={},
            badge_markdown="[![Remote Safe](badge.png)](link)",
        ),
    )

    report = audit_skill(
        skill_dir,
        mode=AuditMode.BOTH,
        repo_url="https://github.com/user/repo",
        update_readme=True,
    )

    assert report.is_safe is True
    assert report.local_result is not None
    assert report.remote_result is not None
