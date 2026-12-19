"""Testes de integracao cross-skill para contratos compartilhados e fronteiras."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = REPO_ROOT / "skills"


def _load_script(module_name: str, rel_path: str) -> ModuleType:
    """Carrega dinamicamente um script CLI de skill pelo caminho relativo.

    Args:
        module_name: Nome interno atribuido ao modulo carregado.
        rel_path: Caminho relativo ao repositorio para o arquivo `.py`.

    Returns:
        Modulo Python carregado e pronto para chamada direta.
    """
    script_path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(module_name, script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_data_arch_scaffold_passes_python_quality_audit(tmp_path: Path) -> None:
    """Garante que o scaffold de data-project-architecture passa em quality_audit."""
    data_cli = _load_script(
        "cross_data_arch_cli",
        "skills/data-project-architecture/scripts/data_arch_cli.py",
    )
    pqa_cli = _load_script(
        "cross_quality_audit_cli",
        "skills/python-quality-audit/scripts/quality_audit_cli.py",
    )

    target = tmp_path / "analytics-clean"
    data_cli.scaffold_project(output_dir=target, project_name="analytics-clean")

    report = pqa_cli.audit_project(target)
    assert report.approved is True, f"Achados inesperados: {report.findings}"
    assert report.findings == []


def test_api_impl_scaffold_passes_python_quality_audit(tmp_path: Path) -> None:
    """Garante que os scaffolds de api-impl-modularization passam em quality_audit."""
    boundary_cli = _load_script(
        "cross_boundary_cli",
        "skills/api-impl-modularization/scripts/boundary_cli.py",
    )
    pqa_cli = _load_script(
        "cross_quality_audit_cli",
        "skills/python-quality-audit/scripts/quality_audit_cli.py",
    )

    for enforcer in ("import-linter", "tach"):
        target = tmp_path / f"svc-{enforcer}"
        boundary_cli.scaffold_modular_project(
            output_dir=target,
            project_name=f"svc-{enforcer}",
            enforcer=enforcer,
        )
        pyproject_text = (target / "pyproject.toml").read_text(encoding="utf-8")
        assert "[dependency-groups]" in pyproject_text
        assert "[tool.hatch.build.targets.wheel]" in pyproject_text
        assert '"UP"' in pyproject_text
        assert "[tool.mypy]" in pyproject_text

        report = pqa_cli.audit_project(target)
        assert report.approved is True, f"Achados ({enforcer}): {report.findings}"
        assert report.findings == []


def test_medallion_and_api_impl_coexist_without_arch_008_false_positive(
    tmp_path: Path,
) -> None:
    """Valida coexistencia Medallion + api/impl e elimina falsos positivos ARCH-008."""
    data_cli = _load_script(
        "cross_data_arch_cli",
        "skills/data-project-architecture/scripts/data_arch_cli.py",
    )
    boundary_cli = _load_script(
        "cross_boundary_cli",
        "skills/api-impl-modularization/scripts/boundary_cli.py",
    )

    repo = tmp_path / "hybrid-data-svc"
    data_cli.scaffold_project(output_dir=repo, project_name="hybrid-data-svc")

    pkg = repo / "src" / "hybrid_data_svc"
    (pkg / "api").mkdir(parents=True)
    (pkg / "impl").mkdir(parents=True)
    (repo / "tach.toml").write_text('source_roots = ["src"]\n', encoding="utf-8")

    (pkg / "api" / "__init__.py").write_text('"""Contratos."""\n', encoding="utf-8")
    (pkg / "api" / "ingestion_contract.py").write_text(
        '"""Contrato de ingestao referenciando camada raw."""\n\n'
        "from typing import Protocol\n\n\n"
        "class RawReader(Protocol):\n"
        '    """Leitor da camada data/raw."""\n\n'
        "    def load(self, path: str = 'data/raw/sample.csv') -> str:\n"
        '        """Carrega o arquivo bruto."""\n'
        "        ...\n",
        encoding="utf-8",
    )
    (pkg / "impl" / "__init__.py").write_text('"""Adapters."""\n', encoding="utf-8")
    (pkg / "impl" / "mapping.py").write_text(
        '"""Modulo cujo nome contem substring app sem ser app de producao."""\n\n'
        'RAW_HINT = "data/raw/ref.csv"\n',
        encoding="utf-8",
    )
    (pkg / "impl" / "wrapper.py").write_text(
        '"""Modulo cujo nome contem substring app sem ser app de producao."""\n\n'
        'RAW_HINT = "data/raw/ref2.csv"\n',
        encoding="utf-8",
    )
    (pkg / "bootstrap.py").write_text(
        '"""Composition Root."""\n\n'
        "from hybrid_data_svc.impl.mapping import RAW_HINT\n\n"
        "__all__ = ['RAW_HINT']\n",
        encoding="utf-8",
    )

    data_report = data_cli.audit_repository(repo)
    arch_008 = [f for f in data_report.findings if f.rule_id == "ARCH-008"]
    assert arch_008 == [], f"Falso positivo ARCH-008: {arch_008}"

    boundary_report = boundary_cli.audit_boundaries(repo)
    assert boundary_report.approved is True
    assert boundary_report.error_count == 0

    # Superficie real de dashboard lendo data/raw continua sendo bloqueada
    (pkg / "dashboard").mkdir(parents=True)
    (pkg / "dashboard" / "app.py").write_text(
        '"""Dashboard irregular."""\n\nSRC = "data/raw/vendas.csv"\n',
        encoding="utf-8",
    )
    dirty_report = data_cli.audit_repository(repo)
    assert any(f.rule_id == "ARCH-008" for f in dirty_report.findings)


def test_shared_experiments_schema_and_seed_consistency(tmp_path: Path) -> None:
    """Verifica alinhamento de EXPERIMENTS.md e DEFAULT_RANDOM_SEED entre Data e ML."""
    data_cli = _load_script(
        "cross_data_arch_cli",
        "skills/data-project-architecture/scripts/data_arch_cli.py",
    )

    target = tmp_path / "ml-repo"
    data_cli.scaffold_project(output_dir=target, project_name="ml-repo")

    config_text = (target / "src" / "ml_repo" / "config.py").read_text(encoding="utf-8")
    assert "DEFAULT_RANDOM_SEED = 42" in config_text

    exp_scaffold = (target / "EXPERIMENTS.md").read_text(encoding="utf-8")
    for col in ("Dataset / SHA-256", "Split", "Seed", "Comando", "Decisao"):
        assert col in exp_scaffold

    data_ref = (
        SKILLS_ROOT
        / "data-project-architecture"
        / "references"
        / "reprodutibilidade-e-relatorios.md"
    ).read_text(encoding="utf-8")
    ml_ref = (
        SKILLS_ROOT
        / "ml-modeling-lifecycle"
        / "references"
        / "metricas-rastreabilidade-e-promocao.md"
    ).read_text(encoding="utf-8")
    ml_skill = (SKILLS_ROOT / "ml-modeling-lifecycle" / "SKILL.md").read_text(
        encoding="utf-8"
    )

    canonical_header = (
        "| ID | Data | Commit | Dataset / SHA-256 | Split | Modelo e Parâmetros | "
        "Seed | Comando | Métricas (Val / Holdout + Incerteza) | Decisão |"
    )
    assert canonical_header in data_ref
    assert canonical_header in ml_ref
    assert "DEFAULT_RANDOM_SEED" in ml_ref
    assert "DEFAULT_RANDOM_SEED" in ml_skill
    assert "Promovido" in data_ref
    assert "Promovido" in ml_skill


def test_bilateral_boundary_references_are_symmetric() -> None:
    """Confirma que todos os pares inter-skills declaram fronteiras bilateralmente."""
    pairs = [
        ("humanizer", "scientific-writing"),
        ("humanizer", "asd-ste100-ptbr"),
        ("scientific-writing", "asd-ste100-ptbr"),
        ("fluxo-editorial", "humanizer"),
        ("fluxo-editorial", "scientific-writing"),
        ("fluxo-editorial", "asd-ste100-ptbr"),
        ("data-project-architecture", "ml-modeling-lifecycle"),
        ("data-project-architecture", "api-impl-modularization"),
        ("data-project-architecture", "python-quality-audit"),
        ("data-project-architecture", "python-performance-optimization"),
        ("ml-modeling-lifecycle", "python-performance-optimization"),
        ("python-quality-audit", "python-performance-optimization"),
        ("sdd-pipeline", "python-performance-optimization"),
        ("analytical-reasoning-framework", "fact-check"),
        ("grill-me", "conselho"),
        ("sdd-pipeline", "ml-modeling-lifecycle"),
        ("sdd-onboarding", "sdd-pipeline"),
        ("sdd-onboarding", "grill-me"),
        ("sdd-pipeline", "grill-me"),
    ]

    for skill_a, skill_b in pairs:
        text_a = (SKILLS_ROOT / skill_a / "SKILL.md").read_text(encoding="utf-8")
        text_b = (SKILLS_ROOT / skill_b / "SKILL.md").read_text(encoding="utf-8")
        assert skill_b in text_a, f"{skill_a}/SKILL.md nao cita {skill_b}"
        assert skill_a in text_b, f"{skill_b}/SKILL.md nao cita {skill_a}"


def test_perf_profile_cli_passes_python_quality_audit(tmp_path: Path) -> None:
    """Garante que a CLI de python-performance-optimization passa em quality_audit."""
    pqa_cli = _load_script(
        "cross_quality_audit_cli",
        "skills/python-quality-audit/scripts/quality_audit_cli.py",
    )

    sandbox = tmp_path / "perf-cli-check"
    (sandbox / "scripts").mkdir(parents=True)
    (sandbox / "pyproject.toml").write_text(
        pqa_cli.generate_pyproject_snippet("py310"), encoding="utf-8"
    )
    cli_path = (
        SKILLS_ROOT
        / "python-performance-optimization"
        / "scripts"
        / "perf_profile_cli.py"
    )
    cli_src = cli_path.read_text(encoding="utf-8")
    (sandbox / "scripts" / "perf_profile_cli.py").write_text(
        cli_src, encoding="utf-8"
    )

    report = pqa_cli.audit_project(sandbox)
    assert report.approved is True, f"Achados inesperados: {report.findings}"
    assert report.findings == []


def test_data_and_api_impl_scaffolds_pass_perf_static_scan(tmp_path: Path) -> None:
    """Garante que scaffolds de dados e modulares passam sem achados PERF-*."""
    data_cli = _load_script(
        "cross_data_arch_cli",
        "skills/data-project-architecture/scripts/data_arch_cli.py",
    )
    boundary_cli = _load_script(
        "cross_boundary_cli",
        "skills/api-impl-modularization/scripts/boundary_cli.py",
    )
    perf_cli = _load_script(
        "cross_perf_profile_cli",
        "skills/python-performance-optimization/scripts/perf_profile_cli.py",
    )

    data_repo = tmp_path / "medallion-perf"
    data_cli.scaffold_project(output_dir=data_repo, project_name="medallion-perf")
    data_scan = perf_cli.scan_path(data_repo)
    assert data_scan.approved is True, f"Achados em data scaffold: {data_scan.findings}"
    assert data_scan.findings == []

    api_repo = tmp_path / "modular-perf"
    boundary_cli.scaffold_modular_project(
        output_dir=api_repo,
        project_name="modular-perf",
        enforcer="tach",
    )
    api_scan = perf_cli.scan_path(api_repo)
    assert api_scan.approved is True, (
        f"Achados em api-impl scaffold: {api_scan.findings}"
    )
    assert api_scan.findings == []


def test_sdd_onboarding_handoff_passes_sdd_pipeline_preflight(tmp_path: Path) -> None:
    """Garante que artefatos aprovados no sdd-onboarding passam no sdd-pipeline."""
    onboarding_cli = _load_script(
        "cross_sdd_onboarding_cli",
        "skills/sdd-onboarding/scripts/sdd_onboarding_cli.py",
    )
    sdd_cli = _load_script(
        "cross_sdd_gate_cli",
        "skills/sdd-pipeline/scripts/sdd_gate_cli.py",
    )

    repo = tmp_path / "legacy-fullstack"
    repo.mkdir()
    (repo / "app.py").write_text("def health() -> str:\n    return 'ok'\n", "utf-8")
    (repo / "AGENTS.md").write_text(
        "# AGENTS\n\n- Testes: `uv run pytest`\n",
        encoding="utf-8",
    )
    (repo / "docs").mkdir()
    (repo / "docs" / "spec.md").write_text(
        "# Spec\n\n- [ALTA] Healthcheck retorna 'ok': `app.py:1-2`\n",
        encoding="utf-8",
    )
    (repo / "docs" / "tasks.md").write_text(
        "# Tasks\n\n- [ ] Adicionar teste de caracterizacao para healthcheck\n",
        encoding="utf-8",
    )
    (repo / "docs" / "decisions.md").write_text(
        "# Decisoes\n\n- DEC-001: Onboarding completo.\n",
        encoding="utf-8",
    )

    handoff = onboarding_cli.run_handoff_check(repo)
    assert handoff.approved is True, f"Handoff bloqueado: {handoff.findings}"

    preflight = sdd_cli.run_preflight(repo)
    assert preflight.approved is True, f"Preflight bloqueado: {preflight.findings}"
    assert preflight.recommended_skill is None
    assert preflight.next_slice is not None
    assert "caracterizacao" in preflight.next_slice.title


def test_sdd_pipeline_preflight_redirects_to_sdd_onboarding_when_missing_base(
    tmp_path: Path,
) -> None:
    """Garante que sdd-pipeline recomenda sdd-onboarding quando faltam docs base."""
    sdd_cli = _load_script(
        "cross_sdd_gate_cli",
        "skills/sdd-pipeline/scripts/sdd_gate_cli.py",
    )

    legacy_repo = tmp_path / "legacy-without-sdd"
    legacy_repo.mkdir()
    (legacy_repo / "app.py").write_text("print('legacy')\n", encoding="utf-8")

    preflight = sdd_cli.run_preflight(legacy_repo)
    assert preflight.approved is False
    assert preflight.recommended_skill == "sdd-onboarding"
    formatted = sdd_cli._format_preflight_text(preflight)
    assert "sdd-onboarding" in formatted


def test_sdd_onboarding_cli_passes_python_quality_audit(tmp_path: Path) -> None:
    """Garante que a CLI de sdd-onboarding passa limpa em python-quality-audit."""
    pqa_cli = _load_script(
        "cross_quality_audit_cli",
        "skills/python-quality-audit/scripts/quality_audit_cli.py",
    )

    sandbox = tmp_path / "onboarding-cli-check"
    (sandbox / "scripts").mkdir(parents=True)
    (sandbox / "pyproject.toml").write_text(
        pqa_cli.generate_pyproject_snippet("py310"), encoding="utf-8"
    )
    cli_path = SKILLS_ROOT / "sdd-onboarding" / "scripts" / "sdd_onboarding_cli.py"
    (sandbox / "scripts" / "sdd_onboarding_cli.py").write_text(
        cli_path.read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    report = pqa_cli.audit_project(sandbox)
    assert report.approved is True, f"Achados inesperados: {report.findings}"
    assert report.findings == []


def test_fluxo_editorial_lint_cli_passes_python_quality_audit(
    tmp_path: Path,
) -> None:
    """Garante que channel_lint.py passa limpo em python-quality-audit."""
    pqa_cli = _load_script(
        "cross_quality_audit_cli",
        "skills/python-quality-audit/scripts/quality_audit_cli.py",
    )

    sandbox = tmp_path / "eco-cli-check"
    (sandbox / "scripts").mkdir(parents=True)
    (sandbox / "pyproject.toml").write_text(
        pqa_cli.generate_pyproject_snippet("py310"), encoding="utf-8"
    )
    cli_path = (
        SKILLS_ROOT
        / "fluxo-editorial"
        / "scripts"
        / "channel_lint.py"
    )
    (sandbox / "scripts" / "channel_lint.py").write_text(
        cli_path.read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    report = pqa_cli.audit_project(sandbox)
    assert report.approved is True, f"Achados inesperados: {report.findings}"
    assert report.findings == []
