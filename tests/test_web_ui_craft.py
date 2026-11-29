"""Testes de conformidade, conteudo e seguranca para a skill web-ui-craft."""

import re
from pathlib import Path

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import (
    MAX_SKILL_BODY_LINES,
    RESERVED_NAME_WORDS,
    check_skill_warnings,
    validate_skill_directory,
    validate_skill_evals,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "web-ui-craft"


def test_web_ui_craft_metadata_topology_and_evals() -> None:
    """Valida topologia plana, frontmatter YAML, tamanho, evals e TOC."""
    assert SKILL_DIR.is_dir()
    assert (SKILL_DIR / "SKILL.md").is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "evals.json").is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "web-ui-craft"
    desc_lower = metadata.description.lower()
    assert "operate" in desc_lower
    assert "read" in desc_lower
    assert "experience" in desc_lower
    assert "web-design-guidelines" in desc_lower
    assert check_skill_warnings(SKILL_DIR) == []

    skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    body = re.split(r"^---\r?\n.*?\r?\n---\r?\n?", skill_text, maxsplit=1, flags=re.S)[
        1
    ]
    assert len(body.splitlines()) <= MAX_SKILL_BODY_LINES

    suite = validate_skill_evals(SKILL_DIR)
    assert suite.skill == "web-ui-craft"
    assert sum(1 for case in suite.cases if case.should_trigger) >= 3
    assert sum(1 for case in suite.cases if not case.should_trigger) >= 1
    assert any(
        "web-design-guidelines" in " ".join(case.expected_behavior).lower()
        for case in suite.cases
        if not case.should_trigger
    )


def test_web_ui_craft_security_audit_and_platform_agnosticism() -> None:
    """Garante aprovacao na auditoria de seguranca e ausencia de palavras reservadas."""
    result = LocalSecurityAuditor.audit_skill(SKILL_DIR)
    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert result.findings == []

    for path in sorted(SKILL_DIR.rglob("*")):
        if path.is_file() and path.suffix.lower() in {".md", ".json"}:
            content_lower = path.read_text(encoding="utf-8").lower()
            for reserved in RESERVED_NAME_WORDS:
                assert reserved not in content_lower, (
                    f"Palavra reservada '{reserved}' encontrada em {path.name}."
                )


def test_web_ui_craft_covers_workflows_modes_and_microdetails() -> None:
    """Verifica cobertura dos dois fluxos, tres modos, microdetalhes e referencias."""
    skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    for section in (
        "## Quando Usar",
        "## Metodologia Passo a Passo",
        "### Fluxo 1: Criação de Interface",
        "### Fluxo 2: Auditoria UI/UX de Projeto Existente",
        "## Regras e Boas Práticas",
        "## Formato de Saída",
    ):
        assert section in skill_text

    reference_files = [
        SKILL_DIR / "references" / "modos-e-direcao-estetica.md",
        SKILL_DIR / "references" / "microdetalhes-e-impressao.md",
        SKILL_DIR / "references" / "protocolo-auditoria-ui.md",
    ]
    combined_refs = []
    for ref_file in reference_files:
        assert ref_file.is_file()
        ref_content = ref_file.read_text(encoding="utf-8")
        assert ref_content.strip()
        assert ref_file.relative_to(SKILL_DIR).as_posix() in skill_text
        combined_refs.append(ref_content)

    full_corpus = "\n".join([skill_text, *combined_refs])
    for expected_term in (
        "Operate",
        "Read",
        "Experience",
        "Raio concêntrico",
        "Alinhamento óptico",
        "tabular-nums",
        "@media print",
        "@page",
        "break-inside: avoid",
        "prefers-reduced-motion",
        "Crítico",
        "Alto",
        "Médio",
        "web-design-guidelines",
    ):
        assert expected_term in full_corpus
