"""Testes unitarios para validacao de estrutura e frontmatter de skills."""

from pathlib import Path

import pytest

from agent_skills.validator import (
    SkillMetadata,
    extract_frontmatter,
    validate_skill_directory,
    validate_skills_directory,
)


def test_extract_frontmatter_success(tmp_path: Path) -> None:
    """Valida extracao correta do bloco YAML frontmatter."""
    file_path = tmp_path / "SKILL.md"
    file_path.write_text(
        "---\nname: my-skill\ndescription: Skill description text\n---\n# My Skill",
        encoding="utf-8",
    )

    data = extract_frontmatter(file_path)
    assert data["name"] == "my-skill"
    assert data["description"] == "Skill description text"


def test_extract_frontmatter_missing_file(tmp_path: Path) -> None:
    """Verifica erro ao tentar ler arquivo inexistente."""
    with pytest.raises(FileNotFoundError):
        extract_frontmatter(tmp_path / "inexistente.md")


def test_extract_frontmatter_without_delimiters(tmp_path: Path) -> None:
    """Verifica erro quando o arquivo markdown nao possui delimitadores YAML."""
    file_path = tmp_path / "SKILL.md"
    file_path.write_text("# Sem frontmatter", encoding="utf-8")

    with pytest.raises(ValueError, match="nao contem bloco YAML frontmatter"):
        extract_frontmatter(file_path)


def test_validate_skill_directory_success(tmp_path: Path) -> None:
    """Valida um diretorio valido de skill."""
    skill_dir = tmp_path / "analysis-auditor"
    skill_dir.mkdir()
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(
        "---\nname: analysis-auditor\n"
        "description: Realiza auditoria analitica de metricas\n"
        "---\n# Instrucoes",
        encoding="utf-8",
    )

    metadata = validate_skill_directory(skill_dir)
    assert isinstance(metadata, SkillMetadata)
    assert metadata.name == "analysis-auditor"


def test_validate_skill_directory_missing_skill_file(tmp_path: Path) -> None:
    """Verifica erro quando pasta da skill nao contem SKILL.md."""
    skill_dir = tmp_path / "incomplete-skill"
    skill_dir.mkdir()

    with pytest.raises(
        FileNotFoundError, match="nao contem o arquivo obrigatorio 'SKILL.md'"
    ):
        validate_skill_directory(skill_dir)


def test_validate_skill_directory_mismatched_name(tmp_path: Path) -> None:
    """Verifica erro quando o nome no frontmatter diverge do nome da pasta."""
    skill_dir = tmp_path / "folder-name"
    skill_dir.mkdir()
    skill_file = skill_dir / "SKILL.md"
    skill_file.write_text(
        "---\nname: different-name\n"
        "description: Descricao com divergencia de nome\n"
        "---\n# Conteudo",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Inconsistencia de nomenclatura"):
        validate_skill_directory(skill_dir)


def test_validate_skills_directory_collection(tmp_path: Path) -> None:
    """Valida a varredura completa da pasta raiz plana de skills."""
    skills_root = tmp_path / "skills"
    skills_root.mkdir()

    for skill_name in ["skill-alpha", "skill-beta"]:
        s_dir = skills_root / skill_name
        s_dir.mkdir()
        (s_dir / "SKILL.md").write_text(
            f"---\nname: {skill_name}\n"
            f"description: Descricao da skill {skill_name}\n"
            "---\n# Docs",
            encoding="utf-8",
        )

    results = validate_skills_directory(skills_root)
    assert len(results) == 2
    assert "skill-alpha" in results
    assert "skill-beta" in results


def test_repository_skills_are_valid() -> None:
    """Garante que todas as skills versionadas no repositorio sao validas."""
    repo_skills_dir = Path(__file__).resolve().parent.parent / "skills"
    if repo_skills_dir.exists():
        skills = validate_skills_directory(repo_skills_dir)
        assert len(skills) >= 7
        assert "analytical-reasoning-framework" in skills
        assert "conselho" in skills
        assert "humanizer" in skills
        assert "fact-check" in skills
        assert "scientific-writing" in skills
        assert "sdd-pipeline" in skills
        assert "youtube-study" in skills
