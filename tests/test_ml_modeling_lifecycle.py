"""Testes de conformidade, conteudo e seguranca para a skill ml-modeling-lifecycle."""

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
SKILL_DIR = REPO_ROOT / "skills" / "ml-modeling-lifecycle"
SKILL_FILE = SKILL_DIR / "SKILL.md"


def test_ml_modeling_lifecycle_topology_metadata_and_evals() -> None:
    """Valida topologia plana, frontmatter, limite de linhas, TOC e evals.json."""
    assert SKILL_DIR.is_dir()
    assert SKILL_FILE.is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "evals.json").is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "ml-modeling-lifecycle"
    desc_lower = metadata.description.lower()
    assert "data-project-architecture" in desc_lower
    assert "leakage" in desc_lower
    assert "baseline" in desc_lower
    assert check_skill_warnings(SKILL_DIR) == []

    skill_text = SKILL_FILE.read_text(encoding="utf-8")
    body = re.split(r"^---\r?\n.*?\r?\n---\r?\n?", skill_text, maxsplit=1, flags=re.S)[
        1
    ]
    assert len(body.splitlines()) <= MAX_SKILL_BODY_LINES

    suite = validate_skill_evals(SKILL_DIR)
    assert suite.skill == "ml-modeling-lifecycle"
    assert sum(1 for case in suite.cases if case.should_trigger) >= 3
    assert sum(1 for case in suite.cases if not case.should_trigger) >= 1
    assert any(
        "data-project-architecture" in " ".join(case.expected_behavior).lower()
        for case in suite.cases
        if not case.should_trigger
    )


def test_ml_modeling_lifecycle_security_and_platform_agnosticism() -> None:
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


def test_ml_modeling_lifecycle_template_and_complementarity() -> None:
    """Verifica secoes do template e fronteira com data-project-architecture."""
    skill_text = SKILL_FILE.read_text(encoding="utf-8")

    for section in (
        "## Quando Usar",
        "## Metodologia Passo a Passo",
        "## Regras e Boas Práticas",
        "## Formato de Saída",
        "data-project-architecture",
    ):
        assert section in skill_text

    # Nao deve duplicar comandos ou scaffolding da skill complementar
    assert "data_arch_cli.py" not in skill_text

    reference_files = [
        SKILL_DIR / "references" / "contratos-eda-e-validacao.md",
        SKILL_DIR / "references" / "metricas-rastreabilidade-e-promocao.md",
    ]
    for ref_file in reference_files:
        assert ref_file.is_file()
        ref_content = ref_file.read_text(encoding="utf-8")
        assert "## Sumário" in ref_content
        assert ref_file.relative_to(SKILL_DIR).as_posix() in skill_text


def test_ml_modeling_lifecycle_covers_five_modeling_pillars() -> None:
    """Garante cobertura dos cinco pilares exigidos de modelagem e rastreabilidade."""
    skill_text = SKILL_FILE.read_text(encoding="utf-8")
    ref_contracts = (
        SKILL_DIR / "references" / "contratos-eda-e-validacao.md"
    ).read_text(encoding="utf-8")
    ref_metrics = (
        SKILL_DIR / "references" / "metricas-rastreabilidade-e-promocao.md"
    ).read_text(encoding="utf-8")
    full_corpus = "\n".join([skill_text, ref_contracts, ref_metrics])

    required_tokens = (
        # Pilar 1: contrato e integridade empirica
        "Pandera",
        "Monte Carlo",
        "stress test",
        "tests/",
        # Pilar 2: EDA direcionada a hipotese e target leakage
        "target leakage",
        "outliers",
        "cardinalidade",
        "desbalanceamento",
        # Pilar 3: validacao sem vazamento e pipelines
        "TimeSeriesSplit",
        "StratifiedKFold",
        "GroupKFold",
        "ColumnTransformer",
        "Pipeline",
        "PyTorch",
        "model.eval()",
        # Pilar 4: baseline primeiro, metricas e calibracao
        "DummyClassifier",
        "PR-AUC",
        "Brier",
        "CalibratedClassifierCV",
        "MAE",
        "RMSE",
        "MAPE",
        # Pilar 5: rastreabilidade, explicabilidade e promocao
        "SHA-256",
        "EXPERIMENTS.md",
        "MLflow",
        "permutation_importance",
        "SHAP",
    )
    for token in required_tokens:
        assert token in full_corpus, f"Token obrigatorio ausente na skill: {token}"
