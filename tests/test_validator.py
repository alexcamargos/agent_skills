"""Testes unitarios para validacao de estrutura e frontmatter de skills."""

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from agent_skills.validator import (
    SkillMetadata,
    check_skill_warnings,
    extract_frontmatter,
    validate_skill_directory,
    validate_skill_evals,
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
        assert len(skills) >= 14
        assert "analytical-reasoning-framework" in skills
        assert "api-impl-modularization" in skills
        assert "asd-ste100-ptbr" in skills
        assert "conselho" in skills
        assert "data-project-architecture" in skills
        assert "fact-check" in skills
        assert "git-commit-flow" in skills
        assert "grill-me" in skills
        assert "humanizer" in skills
        assert "ml-modeling-lifecycle" in skills
        assert "python-quality-audit" in skills
        assert "scientific-writing" in skills
        assert "sdd-pipeline" in skills
        assert "web-ui-craft" in skills
        assert "youtube-study" in skills


@pytest.mark.parametrize(
    "bad_name",
    [
        "a" * 65,
        "Invalid_Name",
        "UpperCase",
        "claude-helper",
        "anthropic-tools",
        "bad<tag>",
    ],
)
def test_skill_metadata_rejects_invalid_names(bad_name: str) -> None:
    """Rejeita nomes acima de 64 chars, fora do regex, XML ou reservados."""
    with pytest.raises(ValidationError):
        SkillMetadata(name=bad_name, description="Descricao valida de teste.")


@pytest.mark.parametrize(
    "bad_desc",
    [
        "x" * 1025,
        "Contem <xml> tag proibida no frontmatter",
        "          ",
    ],
)
def test_skill_metadata_rejects_invalid_descriptions(bad_desc: str) -> None:
    """Rejeita descricoes acima de 1024 chars, em branco ou com tags XML."""
    with pytest.raises(ValidationError):
        SkillMetadata(name="valid-skill", description=bad_desc)


def test_validate_skill_directory_rejects_body_over_500_lines(tmp_path: Path) -> None:
    """Rejeita SKILL.md cujo corpo excede o teto de 500 linhas."""
    skill_dir = tmp_path / "long-skill"
    skill_dir.mkdir()
    body = "\n".join(f"Linha {i}" for i in range(501))
    (skill_dir / "SKILL.md").write_text(
        f"---\nname: long-skill\ndescription: Descricao valida.\n---\n{body}",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="excedendo o limite maximo de 500 linhas"):
        validate_skill_directory(skill_dir)


def test_validate_skill_directory_rejects_file_uri_and_windows_paths(
    tmp_path: Path,
) -> None:
    """Rejeita links file:/// e caminhos em estilo Windows nos arquivos Markdown."""
    skill_uri = tmp_path / "uri-skill"
    skill_uri.mkdir()
    (skill_uri / "SKILL.md").write_text(
        "---\nname: uri-skill\ndescription: Descricao valida.\n---\n"
        "Veja [ref](file:///c:/repo/references/guia.md).\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Caminho absoluto local proibido"):
        validate_skill_directory(skill_uri)

    skill_win = tmp_path / "win-skill"
    skill_win.mkdir()
    (skill_win / "SKILL.md").write_text(
        "---\nname: win-skill\ndescription: Descricao valida.\n---\n"
        "Execute `scripts\\helper.py`.\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="estilo Windows proibido"):
        validate_skill_directory(skill_win)


def test_validate_skill_directory_warns_long_reference_without_toc(
    tmp_path: Path,
) -> None:
    """Emite UserWarning para arquivo de referencia > 100 linhas sem sumario."""
    skill_dir = tmp_path / "toc-skill"
    refs_dir = skill_dir / "references"
    refs_dir.mkdir(parents=True)
    (skill_dir / "SKILL.md").write_text(
        "---\nname: toc-skill\ndescription: Descricao valida.\n---\n# Docs\n",
        encoding="utf-8",
    )
    long_ref = refs_dir / "guia.md"
    long_ref.write_text(
        "# Guia\n\n" + "\n".join(f"Linha {i}" for i in range(110)),
        encoding="utf-8",
    )

    with pytest.warns(UserWarning, match="sem sumario no topo"):
        validate_skill_directory(skill_dir)
    assert len(check_skill_warnings(skill_dir)) == 1

    long_ref.write_text(
        "# Guia\n\n## Sumário\n- [Secao 1](#secao-1)\n\n"
        + "\n".join(f"Linha {i}" for i in range(110)),
        encoding="utf-8",
    )
    assert check_skill_warnings(skill_dir) == []


def test_validate_skill_evals_enforces_balance(tmp_path: Path) -> None:
    """Garante minimo de 3 casos positivos e 1 negativo em evals.json."""
    skill_dir = tmp_path / "eval-skill"
    skill_dir.mkdir()
    bad_payload = {
        "skill": "eval-skill",
        "version": "1.0",
        "cases": [
            {
                "id": f"pos-0{i}",
                "should_trigger": True,
                "query": f"Pedido realista de teste numero {i} para a skill.",
                "expected_behavior": ["Comportamento esperado"],
            }
            for i in range(1, 5)
        ],
    }
    (skill_dir / "evals.json").write_text(
        json.dumps(bad_payload), encoding="utf-8"
    )

    with pytest.raises(ValidationError, match="caso negativo"):
        validate_skill_evals(skill_dir)


def test_repository_skills_have_no_warnings_and_valid_evals() -> None:
    """Garante zero alertas de TOC e evals.json validos em todas as skills."""
    repo_skills_dir = Path(__file__).resolve().parent.parent / "skills"
    skill_dirs = sorted(
        item
        for item in repo_skills_dir.iterdir()
        if item.is_dir() and not item.name.startswith((".", "_"))
    )
    assert len(skill_dirs) >= 14

    for skill_dir in skill_dirs:
        assert check_skill_warnings(skill_dir) == []
        suite = validate_skill_evals(skill_dir)
        assert suite.skill == skill_dir.name
        assert sum(1 for c in suite.cases if c.should_trigger) >= 3
        assert sum(1 for c in suite.cases if not c.should_trigger) >= 1
