"""Testes unitários e de conformidade para a skill fact-check."""

import importlib.util
import json
import sys
from pathlib import Path

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import validate_skill_directory


def _load_fact_check_scripts():
    """Carrega dinamicamente os módulos models e report_generator da skill.

    Returns:
        Tupla (models_mod, report_generator_mod).
    """
    skill_scripts_dir = (
        Path(__file__).resolve().parent.parent
        / "skills"
        / "fact-check"
        / "scripts"
    )
    if str(skill_scripts_dir) not in sys.path:
        sys.path.insert(0, str(skill_scripts_dir))

    models_path = skill_scripts_dir / "models.py"
    models_spec = importlib.util.spec_from_file_location(
        "fact_check_models", models_path
    )
    assert models_spec and models_spec.loader
    models_mod = importlib.util.module_from_spec(models_spec)
    models_spec.loader.exec_module(models_mod)

    rep_path = skill_scripts_dir / "report_generator.py"
    rep_spec = importlib.util.spec_from_file_location(
        "fact_check_report_generator", rep_path
    )
    assert rep_spec and rep_spec.loader
    rep_mod = importlib.util.module_from_spec(rep_spec)
    rep_spec.loader.exec_module(rep_mod)

    return models_mod, rep_mod


def test_fact_check_skill_metadata_and_topology() -> None:
    """Valida se a pasta da skill segue estritamente a convenção canônica."""
    skill_dir = (
        Path(__file__).resolve().parent.parent / "skills" / "fact-check"
    )
    assert skill_dir.is_dir()
    assert (skill_dir / "SKILL.md").is_file()
    assert (skill_dir / "README.md").is_file()
    assert (skill_dir / "references").is_dir()
    assert (skill_dir / "scripts").is_dir()

    metadata = validate_skill_directory(skill_dir)
    assert metadata.name == "fact-check"
    assert "fact-checking" in metadata.description.lower()


def test_fact_check_security_audit_verdict() -> None:
    """Garante que a skill é auditada como 100% segura contra injeções de prompt."""
    skill_dir = (
        Path(__file__).resolve().parent.parent / "skills" / "fact-check"
    )
    result = LocalSecurityAuditor.audit_skill(skill_dir)

    assert result.is_safe is True
    assert result.severity in (Severity.SAFE, Severity.LOW)
    critical_findings = [
        f for f in result.findings if f.severity == Severity.CRITICAL
    ]
    assert len(critical_findings) == 0


def test_fact_check_source_tier_weights() -> None:
    """Verifica os pesos heurísticos dos diferentes tiers de fontes."""
    models, _ = _load_fact_check_scripts()

    assert models.SourceTier.TIER_4.base_weight == 1.00
    assert models.SourceTier.TIER_1.base_weight == 0.95
    assert models.SourceTier.TIER_2.base_weight == 0.95
    assert models.SourceTier.TIER_3.base_weight == 0.90
    assert models.SourceTier.TIER_5.base_weight == 0.80
    assert models.SourceTier.TIER_6.base_weight == 0.65
    assert models.SourceTier.TIER_7.base_weight == 0.40
    assert models.SourceTier.TIER_8.base_weight == 0.15


def test_fact_check_credibility_calculation_and_fallback() -> None:
    """Testa o cálculo matemático ponderado de credibilidade e o caso sem fontes."""
    models, _ = _load_fact_check_scripts()

    empty_report = models.FactCheckReport(
        title="Vazio",
        analysis_date="2026-10-31",
    )
    assert empty_report.calculate_credibility_score() == 0.0

    sources = [
        models.EvidenceSource(
            id="S01",
            name="Nature Medicine",
            tier=models.SourceTier.TIER_4,
            accessed_date="2026-10-31",
            contribution="Estudo clínico randomizado duplo-cego.",
        ),
        models.EvidenceSource(
            id="S02",
            name="World Health Organization",
            tier=models.SourceTier.TIER_2,
            accessed_date="2026-10-31",
            contribution="Diretrizes epidemiológicas globais.",
        ),
    ]

    report = models.FactCheckReport(
        title="Auditoria Científica",
        analysis_date="2026-10-31",
        sources=sources,
    )

    score = report.calculate_credibility_score(
        methodology_score=0.90, recency_score=0.85
    )
    assert 0.80 <= score <= 1.00


def test_fact_check_action_governance_auto_fix_vs_deal_breakers() -> None:
    """Valida a segregação estrita entre auto-fixes seguros e deal breakers."""
    models, _ = _load_fact_check_scripts()

    claims = [
        models.FactCheckClaim(
            id="C01",
            quote="A taxa Selic foi mantida em 14.5% no ano passado.",
            status=models.VerificationStatus.FALSE,
            confidence=models.ConfidenceLevel.HIGH,
            severity=models.SeverityLevel.S2_MATERIALLY_WRONG,
            is_load_bearing=False,
            is_deal_breaker=False,
            explanation="A Selic fechou o ano em 11.25%.",
            proposed_fix="A taxa Selic fechou o ano em 11.25%.",
        ),
        models.FactCheckClaim(
            id="C02",
            quote="O negócio é falho pois a empresa teve prejuízo bilionário.",
            status=models.VerificationStatus.FALSE,
            confidence=models.ConfidenceLevel.HIGH,
            severity=models.SeverityLevel.S1_BLATANT_FALSEHOOD,
            is_load_bearing=True,
            is_deal_breaker=True,
            explanation="A empresa registrou lucro líquido de R$ 2 bilhões.",
            proposed_fix=None,
        ),
        models.FactCheckClaim(
            id="C03",
            quote="Este é sem dúvida o melhor produto do mercado.",
            status=models.VerificationStatus.OPINION,
            confidence=models.ConfidenceLevel.HIGH,
            explanation="Juízo de valor pessoal do autor.",
        ),
    ]

    report = models.FactCheckReport(
        title="Auditoria Editorial",
        analysis_date="2026-10-31",
        claims=claims,
    )

    auto_fixes = report.get_auto_fixable_items()
    assert len(auto_fixes) == 1
    assert auto_fixes[0].id == "C01"

    deal_breakers = report.get_deal_breaker_items()
    assert len(deal_breakers) == 1
    assert deal_breakers[0].id == "C02"


def test_fact_check_report_generation() -> None:
    """Testa a geração de relatório analítico em Markdown e JSON."""
    models, rep_gen = _load_fact_check_scripts()

    claim = models.FactCheckClaim(
        id="C01",
        quote="O PIB do Brasil cresceu 12% em 2025.",
        status=models.VerificationStatus.FALSE,
        confidence=models.ConfidenceLevel.HIGH,
        severity=models.SeverityLevel.S2_MATERIALLY_WRONG,
        source_ids=["S01"],
        explanation="O IBGE apurou crescimento de 2.9%.",
        proposed_fix="O PIB brasileiro cresceu 2.9% segundo o IBGE.",
    )
    source = models.EvidenceSource(
        id="S01",
        name="IBGE - Contas Nacionais",
        url="https://ibge.gov.br",
        tier=models.SourceTier.TIER_2,
        accessed_date="2026-10-31",
        contribution="Dados oficiais consolidados do PIB.",
    )
    red_flag = models.RedFlag(
        code="C1",
        category="Falácias Lógicas",
        passage="Cresceu 12% em 2025.",
        severity=models.RedFlagSeverity.HIGH,
        explanation="Dado inventado ou descolado das séries oficiais.",
    )

    report = models.FactCheckReport(
        title="Checagem Econômica",
        analysis_date="2026-10-31",
        mode="Adversarial Pre-Publish",
        claims=[claim],
        sources=[source],
        red_flags=[red_flag],
    )

    md_output = rep_gen.generate_markdown_report(report)
    assert "# Relatório de Auditoria e Checagem Factual:" in md_output
    assert "Checagem Econômica" in md_output
    assert "Sumário Executivo e Métricas" in md_output
    assert "IBGE - Contas Nacionais" in md_output
    assert "Auto-Fixes Aplicados Diretamente" in md_output
    assert "PIB brasileiro cresceu 2.9%" in md_output

    json_output = rep_gen.generate_json_report(report)
    data = json.loads(json_output)
    assert data["title"] == "Checagem Econômica"
    assert len(data["claims"]) == 1
    assert data["claims"][0]["status"] == "FALSE"


def test_fact_check_distinguishes_false_content_from_source_quality() -> None:
    """Garante score baixo para texto falso refutado por fontes de alta autoridade."""
    models, rep_gen = _load_fact_check_scripts()

    sources = [
        models.EvidenceSource(
            id="S01",
            name="IBGE",
            tier=models.SourceTier.TIER_2,
            independence="Independent",
            accessed_date="2026-11-29",
            contribution="Serie oficial contradiz alegacao.",
        ),
        models.EvidenceSource(
            id="S02",
            name="Portal Derivado",
            tier=models.SourceTier.TIER_6,
            independence="Derivada (reproducao da nota)",
            accessed_date="2026-11-29",
            contribution="Reproduz a mesma nota do IBGE.",
        ),
    ]
    false_claim = models.FactCheckClaim(
        id="C01",
        quote="O PIB caiu 20% em 2025.",
        status=models.VerificationStatus.FALSE,
        confidence=models.ConfidenceLevel.HIGH,
        severity=models.SeverityLevel.S1_BLATANT_FALSEHOOD,
        is_deal_breaker=True,
        source_ids=["S01"],
        explanation="O dado oficial do IBGE aponta crescimento positivo.",
    )
    report = models.FactCheckReport(
        title="Texto Falso",
        analysis_date="2026-11-29",
        methodology_score=0.95,
        recency_score=0.95,
        claims=[false_claim],
        sources=sources,
    )

    summary = report.to_summary_dict()
    assert summary["evidence_quality_score"] >= 0.75
    assert summary["credibility_score"] == 0.0

    # Verifica que methodology_score e recency_score do modelo afetam o calculo
    low_method_report = report.model_copy(
        update={"claims": [], "methodology_score": 0.20, "recency_score": 0.20}
    )
    high_method_report = report.model_copy(
        update={"claims": [], "methodology_score": 0.95, "recency_score": 0.95}
    )
    assert (
        low_method_report.calculate_evidence_quality_score()
        < high_method_report.calculate_evidence_quality_score()
    )

    md_output = rep_gen.generate_markdown_report(report)
    assert "Pontuação de Credibilidade Factual do Conteúdo" in md_output
    assert "Qualidade das Fontes da Auditoria" in md_output
