"""Testes unitários e de conformidade para a skill scientific-writing."""

import importlib.util
import sys
from pathlib import Path

import pytest

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import validate_skill_directory


def _load_scientific_writing_scripts():
    """Carrega dinamicamente os módulos models e diagnostic_scanner da skill.

    Returns:
        Tupla (models_mod, scanner_mod).
    """
    skill_scripts_dir = (
        Path(__file__).resolve().parent.parent
        / "skills"
        / "scientific-writing"
        / "scripts"
    )
    if str(skill_scripts_dir) not in sys.path:
        sys.path.insert(0, str(skill_scripts_dir))

    models_path = skill_scripts_dir / "models.py"
    models_spec = importlib.util.spec_from_file_location(
        "scientific_writing_models", models_path
    )
    assert models_spec and models_spec.loader
    models_mod = importlib.util.module_from_spec(models_spec)
    sys.modules["scientific_writing_models"] = models_mod
    sys.modules["models"] = models_mod
    models_spec.loader.exec_module(models_mod)

    scanner_path = skill_scripts_dir / "diagnostic_scanner.py"
    scanner_spec = importlib.util.spec_from_file_location(
        "scientific_writing_diagnostic_scanner", scanner_path
    )
    assert scanner_spec and scanner_spec.loader
    scanner_mod = importlib.util.module_from_spec(scanner_spec)
    sys.modules["scientific_writing_diagnostic_scanner"] = scanner_mod
    scanner_spec.loader.exec_module(scanner_mod)

    return models_mod, scanner_mod


def test_scientific_writing_metadata_and_topology() -> None:
    """Valida se a pasta da skill segue estritamente a convenção canônica."""
    skill_dir = Path(__file__).resolve().parent.parent / "skills" / "scientific-writing"
    assert skill_dir.is_dir()
    assert (skill_dir / "SKILL.md").is_file()
    assert (skill_dir / "README.md").is_file()
    assert (skill_dir / "references").is_dir()
    assert (skill_dir / "scripts").is_dir()

    metadata = validate_skill_directory(skill_dir)
    assert metadata.name == "scientific-writing"
    assert "científica" in metadata.description.lower()


def test_scientific_writing_security_audit_verdict() -> None:
    """Garante que a skill é auditada como 100% segura contra injeções de prompt."""
    skill_dir = Path(__file__).resolve().parent.parent / "skills" / "scientific-writing"
    result = LocalSecurityAuditor.audit_skill(skill_dir)

    assert result.is_safe is True
    assert result.severity in (Severity.SAFE, Severity.LOW)


def test_scientific_writing_references_integrity() -> None:
    """Verifica a integridade e presença dos manuais técnicos de referência."""
    ref_dir = (
        Path(__file__).resolve().parent.parent
        / "skills"
        / "scientific-writing"
        / "references"
    )
    expected_files = [
        "academic_style_tcc_guidelines.md",
        "ai_academic_cliches_catalog.md",
        "scientific_vs_humanizer_conflicts.md",
        "source_fidelity_and_citations.md",
    ]
    for filename in expected_files:
        filepath = ref_dir / filename
        assert filepath.is_file(), f"Arquivo de referência ausente: {filename}"
        content = filepath.read_text(encoding="utf-8")
        assert len(content.strip()) > 100


def test_diagnostic_scanner_clean_text() -> None:
    """Testa o scanner em um texto técnico com redação científica exemplar."""
    _, scanner_mod = _load_scientific_writing_scripts()
    scanner = scanner_mod.AcademicDiagnosticScanner

    clean_text = (
        "A coleta de dados foi realizada por meio de uma arquitetura instrumentada. "
        "O ambiente monitorou a latência de rede durante 48 horas de carga controlada. "
        "Os registros foram exportados em formato Parquet para análise estatística."
    )

    report = scanner.scan_text(clean_text)
    assert report.total_words > 0
    assert len(report.issues) == 0
    assert report.is_approved is True
    assert report.ai_cliche_density == 0.0


def test_diagnostic_scanner_detects_ai_cliches() -> None:
    """Testa a detecção de vícios típicos de IA em texto acadêmico."""
    models_mod, scanner_mod = _load_scientific_writing_scripts()
    scanner = scanner_mod.AcademicDiagnosticScanner
    issue_cat = models_mod.IssueCategory

    dirty_text = (
        "No cenário contemporâneo, esta pesquisa destaca-se como um divisor de águas. "
        "Não se trata apenas de capturar métricas, mas sim de obter visibilidade. "
        "A solução é robusta, escalável e transparente, garantindo assim alta eficácia."
    )

    report = scanner.scan_text(dirty_text)
    categories = [i.category for i in report.issues]

    assert issue_cat.AI_CLICHE in categories
    assert issue_cat.INFLATED_SIGNIFICANCE in categories
    assert issue_cat.FALSE_CONTRAST in categories
    assert issue_cat.FORCED_TRIAD in categories
    assert issue_cat.EMPTY_GERUND_CLOSURE in categories
    assert report.is_approved is False
    assert report.ai_cliche_density > 0.0


def test_diagnostic_scanner_detects_imprecise_measurements_and_si_errors() -> None:
    """Testa detecção de termos imprecisos e unidades fora do SI."""
    models_mod, scanner_mod = _load_scientific_writing_scripts()
    scanner = scanner_mod.AcademicDiagnosticScanner
    issue_cat = models_mod.IssueCategory

    imprecise_text = (
        "Observou-se uma boa correlação nos testes com amostras de 50 kgs e "
        "duração de 30 mins, indicando rendimento alto na safra."
    )

    report = scanner.scan_text(imprecise_text)
    categories = [i.category for i in report.issues]

    assert issue_cat.IMPRECISE_MEASUREMENT in categories
    assert issue_cat.SI_UNIT_ERROR in categories


def test_diagnostic_scanner_empty_text_raises_error() -> None:
    """Garante que texto vazio levanta ValueError com mensagem descritiva."""
    _, scanner_mod = _load_scientific_writing_scripts()
    scanner = scanner_mod.AcademicDiagnosticScanner

    with pytest.raises(ValueError, match="não pode ser vazio"):
        scanner.scan_text("   ")
