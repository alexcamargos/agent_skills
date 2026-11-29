"""Testes unitários e de conformidade para a skill analytical-reasoning-framework."""

import importlib.util
import json
import sys
from pathlib import Path

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import validate_skill_directory


def _load_analytical_scripts():
    """Carrega dinamicamente os módulos models e report_generator da skill.

    Returns:
        Tupla (models_mod, report_generator_mod).
    """
    skill_scripts_dir = (
        Path(__file__).resolve().parent.parent
        / "skills"
        / "analytical-reasoning-framework"
        / "scripts"
    )

    models_path = skill_scripts_dir / "models.py"
    models_spec = importlib.util.spec_from_file_location(
        "analytical_reasoning_scripts.models", models_path
    )
    assert models_spec and models_spec.loader
    models_mod = importlib.util.module_from_spec(models_spec)
    sys.modules["analytical_reasoning_scripts.models"] = models_mod
    models_spec.loader.exec_module(models_mod)

    rep_path = skill_scripts_dir / "report_generator.py"
    rep_spec = importlib.util.spec_from_file_location(
        "analytical_reasoning_scripts.report_generator", rep_path
    )
    assert rep_spec and rep_spec.loader
    rep_mod = importlib.util.module_from_spec(rep_spec)
    sys.modules["analytical_reasoning_scripts.report_generator"] = rep_mod
    rep_spec.loader.exec_module(rep_mod)

    return models_mod, rep_mod


def test_analytical_reasoning_metadata_and_topology() -> None:
    """Valida se a pasta da skill segue estritamente a convenção canônica."""
    skill_dir = (
        Path(__file__).resolve().parent.parent
        / "skills"
        / "analytical-reasoning-framework"
    )
    assert skill_dir.is_dir()
    assert (skill_dir / "SKILL.md").is_file()
    assert (skill_dir / "README.md").is_file()
    assert (skill_dir / "references").is_dir()
    assert (skill_dir / "scripts").is_dir()

    # Valida presença dos quatro manuais de referência
    ref_dir = skill_dir / "references"
    assert (ref_dir / "issue_trees_mece.md").is_file()
    assert (ref_dir / "competing_hypotheses_ach.md").is_file()
    assert (ref_dir / "causal_inference_ladder.md").is_file()
    assert (ref_dir / "statistical_biases_paradoxes.md").is_file()

    metadata = validate_skill_directory(skill_dir)
    assert metadata.name == "analytical-reasoning-framework"
    desc = metadata.description.lower()
    assert "analitica" in desc or "raciocinio" in desc


def test_analytical_reasoning_security_audit_verdict() -> None:
    """Garante que a skill é auditada como 100% segura contra injeções de prompt."""
    skill_dir = (
        Path(__file__).resolve().parent.parent
        / "skills"
        / "analytical-reasoning-framework"
    )
    result = LocalSecurityAuditor.audit_skill(skill_dir)

    assert result.is_safe is True
    assert result.severity in (Severity.SAFE, Severity.LOW)
    critical_findings = [
        f for f in result.findings if f.severity == Severity.CRITICAL
    ]
    assert len(critical_findings) == 0


def test_metric_node_calculations_and_flatten() -> None:
    """Testa cálculos de variação e percurso da árvore de métricas MECE."""
    models, _ = _load_analytical_scripts()

    child1 = models.MetricNode(
        id="M01.1",
        name="Volume de Vendas",
        current_value=1200.0,
        previous_value=1000.0,
        unit="un",
        is_lever=True,
    )
    child2 = models.MetricNode(
        id="M01.2",
        name="Preço Médio",
        current_value=50.0,
        previous_value=50.0,
        unit="R$",
        is_lever=True,
    )
    root = models.MetricNode(
        id="M01",
        name="Receita Bruta",
        formula="Volume * Preco",
        current_value=60000.0,
        previous_value=50000.0,
        unit="R$",
        children=[child1, child2],
    )

    assert child1.delta_absolute() == 200.0
    assert child1.delta_percent() == 20.0
    assert child2.delta_absolute() == 0.0
    assert child2.delta_percent() == 0.0
    assert root.delta_percent() == 20.0

    # Teste de nó sem histórico
    no_history = models.MetricNode(
        id="M02",
        name="Nova Métrica",
        current_value=100.0,
    )
    assert no_history.delta_absolute() is None
    assert no_history.delta_percent() is None

    # Teste de achatamento da árvore
    nodes = root.flatten()
    assert len(nodes) == 3
    node_ids = [n.id for n in nodes]
    assert node_ids == ["M01", "M01.1", "M01.2"]


def test_hypothesis_evaluation_and_ach_selection() -> None:
    """Verifica a contagem de consistências e seleção da hipótese vencedora."""
    models, _ = _load_analytical_scripts()

    h1 = models.HypothesisEvaluation(
        id="H01",
        title="Bug Técnico no Gateway",
        description="Falha interna impedindo conclusão de transações.",
        status=models.HypothesisStatus.REFUTED,
        evidence_relations={
            "E01": models.EvidenceRelation.INCONSISTENT,
            "E02": models.EvidenceRelation.INCONSISTENT,
        },
    )
    h1.calculate_scores()
    assert h1.inconsistencies_count == 2
    assert h1.consistencies_count == 0

    h2 = models.HypothesisEvaluation(
        id="H02",
        title="Tráfego Desqualificado em Campanha",
        description="Campanha recente atraiu público fora do ICP.",
        status=models.HypothesisStatus.PLAUSIBLE,
        evidence_relations={
            "E01": models.EvidenceRelation.CONSISTENT,
            "E02": models.EvidenceRelation.CONSISTENT,
            "E03": models.EvidenceRelation.NEUTRAL,
        },
    )
    h2.calculate_scores()
    assert h2.inconsistencies_count == 0
    assert h2.consistencies_count == 2

    report = models.AnalyticalReport(
        title="Auditoria de Queda de Conversão",
        analysis_date="2026-10-31",
        framing=models.ProblemFraming(
            situation="A conversão caiu 30% na última semana.",
            complication="Investimento de marketing foi mantido constante.",
            core_question="O que provocou a contração repentina na taxa?",
            governing_answer=(
                "A campanha em nova rede social trouxe tráfego não qualificado."
            ),
        ),
        hypotheses=[h1, h2],
    )

    winning = report.get_winning_hypothesis()
    assert winning is not None
    assert winning.id == "H02"


def test_bias_audit_and_report_rendering() -> None:
    """Garante a formatação executiva do relatório em Markdown e JSON."""
    models, rep_gen = _load_analytical_scripts()

    framing = models.ProblemFraming(
        situation="Métricas de engajamento caíram no agregado geral.",
        complication="Equipes de produto divergiram sobre as causas.",
        core_question="Por que o engajamento médio recuou no trimestre?",
        governing_answer=(
            "O recuo é ilusório, fruto do Paradoxo de Simpson por migração mobile."
        ),
    )

    bias = models.BiasCheckFinding(
        trap=models.BiasTrapType.SIMPSONS_PARADOX,
        risk=models.BiasRiskLevel.HIGH,
        flagged_variables=["Taxa de Engajamento", "Mix de Dispositivo"],
        rationale=(
            "O engajamento cresceu no desktop (+5%) e no mobile (+8%), "
            "mas o mix virou mobile."
        ),
        mitigation="Segmentar a apresentação por canal de acesso.",
    )

    rec = models.StrategicRecommendation(
        id="R01",
        action="Desagregar o painel executivo em abas Mobile e Desktop.",
        priority=models.PriorityLevel.P1_IMMEDIATE,
        expected_impact="Eliminação de decisões equivocadas de produto.",
        effort="Baixo (1 sprint)",
        owner_or_area="Analytics / BI",
    )

    report = models.AnalyticalReport(
        title="Diagnóstico de Engajamento 3T",
        analysis_date="2026-10-31",
        framing=framing,
        bias_findings=[bias],
        recommendations=[rec],
    )

    assert report.count_critical_biases() == 1

    md_output = rep_gen.generate_markdown_report(report)
    assert "# Parecer Analítico: Diagnóstico de Engajamento 3T" in md_output
    assert "Paradoxo de Simpson" in md_output
    assert "SCQA" in md_output
    assert "Desagregar o painel executivo" in md_output

    json_str = rep_gen.generate_json_report(report)
    parsed = json.loads(json_str)
    assert parsed["title"] == "Diagnóstico de Engajamento 3T"
    assert parsed["framing"]["situation"] == framing.situation


def test_ach_auto_scores_refuted_fallback_and_evidence_ledger() -> None:
    """Garante calculo automatico ACH, retorno None sem vencedora e ledger no MD."""
    models, rep_gen = _load_analytical_scripts()

    payload = {
        "title": "Queda de Margem",
        "analysis_date": "2026-11-29",
        "framing": {
            "situation": "Margem liquida caiu 4 p.p. no trimestre.",
            "complication": "Volume de vendas permaneceu constante.",
            "core_question": "Qual causa explica a queda?",
            "governing_answer": "Nenhuma hipotese inicial sobreviveu as evidencias.",
        },
        "evidence_ledger": [
            {
                "id": "E01",
                "description": "Logs do gateway com 99.99% de disponibilidade.",
                "source": "Datadog APM",
                "observed_value": "99.99%",
                "diagnosticity": "HIGH",
            }
        ],
        "hypotheses": [
            {
                "id": "H01",
                "title": "Falha no gateway",
                "description": "Queda causada por indisponibilidade no checkout.",
                "status": "REFUTED",
                "evidence_relations": {"E01": "I"},
                "rationale": "Refutada pelo SLA de 99.99%.",
            }
        ],
    }

    report = models.AnalyticalReport.model_validate(payload)
    assert report.hypotheses[0].inconsistencies_count == 1
    assert report.hypotheses[0].consistencies_count == 0
    assert report.get_winning_hypothesis() is None

    md_output = rep_gen.generate_markdown_report(report)
    assert "Hipótese Prevalecente" not in md_output
    assert "Nenhuma hipótese prevalecente" in md_output
    assert "### Ledger de Evidências (ACH)" in md_output
    assert "Datadog APM" in md_output
