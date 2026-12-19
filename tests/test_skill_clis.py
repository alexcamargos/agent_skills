"""Testes de integracao para as CLIs executaveis das skills."""

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run_script(script_rel_path: str, *args: str, stdin_text: str | None = None):
    """Executa um script de skill como subprocesso Python isolado.

    Args:
        script_rel_path: Caminho relativo ao repositorio do script Python.
        *args: Argumentos posicionais e flags de linha de comando.
        stdin_text: Texto opcional enviado pela entrada padrao.

    Returns:
        Instancia de subprocess.CompletedProcess com stdout, stderr e returncode.
    """
    script_path = REPO_ROOT / script_rel_path
    return subprocess.run(
        [sys.executable, str(script_path), *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def test_scientific_writing_cli_scan_json_and_errors(tmp_path: Path) -> None:
    """Valida execucao CLI do diagnostic_scanner para texto limpo, viciado e erro."""
    clean_file = tmp_path / "limpo.md"
    clean_file.write_text(
        "Coletaram-se 120 amostras em 5 h com massa media de 10 kg.",
        encoding="utf-8",
    )
    ok = _run_script(
        "skills/scientific-writing/scripts/diagnostic_scanner.py",
        str(clean_file),
        "--section",
        "metodologia",
        "--json",
    )
    assert ok.returncode == 0
    payload = json.loads(ok.stdout)
    assert payload["is_approved"] is True
    assert payload["issues"] == []

    bad = _run_script(
        "skills/scientific-writing/scripts/diagnostic_scanner.py",
        "-",
        "--json",
        stdin_text=(
            "Este metodo e um divisor de águas que pesa 10 kgs e atua como "
            "um mecanismo para resultados revolucionários."
        ),
    )
    assert bad.returncode == 1
    bad_payload = json.loads(bad.stdout)
    assert bad_payload["is_approved"] is False
    assert any(issue["rule_id"] == "SCI-010" for issue in bad_payload["issues"])

    missing = _run_script(
        "skills/scientific-writing/scripts/diagnostic_scanner.py",
        str(tmp_path / "inexistente.md"),
    )
    assert missing.returncode == 2
    assert "Erro ao ler entrada" in missing.stderr

    text_ok = _run_script(
        "skills/scientific-writing/scripts/diagnostic_scanner.py",
        str(clean_file),
        "--section",
        "metodologia",
    )
    assert text_ok.returncode == 0
    assert "Densidade: 0.00 apontamentos / 100 palavras" in text_ok.stdout

    text_bad = _run_script(
        "skills/scientific-writing/scripts/diagnostic_scanner.py",
        "-",
        stdin_text="Este metodo e um divisor de águas que pesa 10 kgs.",
    )
    assert text_bad.returncode == 1
    assert "Densidade:" in text_bad.stdout
    assert "SCI-010" in text_bad.stdout


def test_fact_check_cli_schema_render_and_validation(tmp_path: Path) -> None:
    """Valida --schema, renderizacao Markdown e erro de schema no fact-check."""
    schema_res = _run_script(
        "skills/fact-check/scripts/report_generator.py", "--schema"
    )
    assert schema_res.returncode == 0
    schema = json.loads(schema_res.stdout)
    assert "properties" in schema
    assert "claims" in schema["properties"]

    sample_report = {
        "title": "Auditoria Teste",
        "analysis_date": "2026-11-29",
        "mode": "quick_check",
        "sources": [
            {
                "id": "S1",
                "name": "IBGE",
                "url": "https://www.ibge.gov.br",
                "tier": "Tier 2: Dados Oficiais e Estatísticas Governamentais",
                "independence": "Primaria",
                "accessed_date": "2026-11-29",
                "contribution": "Serie historica oficial.",
            }
        ],
        "claims": [
            {
                "id": "C1",
                "quote": "A inflacao acumulada foi de 4,5%.",
                "claim_type": "S",
                "status": "TRUE",
                "confidence": "HIGH",
                "explanation": "Confirmado pela serie do IPCA.",
                "source_ids": ["S1"],
            }
        ],
    }
    in_file = tmp_path / "fact.json"
    out_file = tmp_path / "fact.md"
    in_file.write_text(json.dumps(sample_report), encoding="utf-8")

    render_res = _run_script(
        "skills/fact-check/scripts/report_generator.py",
        "--input",
        str(in_file),
        "--format",
        "markdown",
        "--output",
        str(out_file),
    )
    assert render_res.returncode == 0
    assert "Auditoria Teste" in out_file.read_text(encoding="utf-8")

    err_res = _run_script(
        "skills/fact-check/scripts/report_generator.py",
        "--input",
        "-",
        stdin_text='{"title": "Incompleto"}',
    )
    assert err_res.returncode == 2
    assert "Erro de validacao em FactCheckReport" in err_res.stderr


def test_analytical_reasoning_cli_schema_and_render(tmp_path: Path) -> None:
    """Valida --schema, renderizacao e erro de validacao no analytical-reasoning."""
    schema_res = _run_script(
        "skills/analytical-reasoning-framework/scripts/report_generator.py",
        "--schema",
    )
    assert schema_res.returncode == 0
    schema = json.loads(schema_res.stdout)
    assert "framing" in schema["properties"]

    sample_report = {
        "title": "Queda de Receita Q3",
        "analysis_date": "2026-11-29",
        "framing": {
            "situation": "Receita estavel em R$ 1M nos ultimos 4 trimestres.",
            "complication": "Queda de 10% no Q3.",
            "core_question": "Qual driver explica a queda?",
            "governing_answer": "Queda concentrada na conversao mobile.",
        },
        "primary_metric_tree": {
            "id": "M01",
            "name": "Receita",
            "current_value": 900000.0,
            "previous_value": 1000000.0,
            "unit": "BRL",
            "is_lever": False,
        },
    }
    in_file = tmp_path / "analise.json"
    in_file.write_text(json.dumps(sample_report), encoding="utf-8")

    render_res = _run_script(
        "skills/analytical-reasoning-framework/scripts/report_generator.py",
        "--input",
        str(in_file),
        "--format",
        "markdown",
    )
    assert render_res.returncode == 0
    assert "Queda de Receita Q3" in render_res.stdout
    assert "-10.00%" in render_res.stdout


def test_youtube_study_cli_subcommands(tmp_path: Path) -> None:
    """Valida subcomandos schema, parse-meta, segments, rank e render do study_cli."""
    schema_res = _run_script(
        "skills/youtube-study/scripts/study_cli.py", "schema", "candidate"
    )
    assert schema_res.returncode == 0
    assert "authority_tier" in json.loads(schema_res.stdout)["properties"]

    yt_payload = {
        "id": "dQw4w9WgXcQ",
        "title": "Aula de Autovalores",
        "channel": "IMPA",
        "duration": 1800,
        "upload_date": "20250410",
        "language": "pt",
        "subtitles": {"pt": []},
        "chapters": [{"start_time": 0, "end_time": 300, "title": "Definicao"}],
    }
    meta_res = _run_script(
        "skills/youtube-study/scripts/study_cli.py",
        "parse-meta",
        "-",
        stdin_text=json.dumps(yt_payload),
    )
    assert meta_res.returncode == 0
    parsed_meta = json.loads(meta_res.stdout)
    assert parsed_meta["video_id"] == "dQw4w9WgXcQ"
    assert parsed_meta["upload_date"] == "2025-04-10"

    vtt_file = tmp_path / "aula.vtt"
    vtt_file.write_text(
        "WEBVTT\n\n00:00:10.000 --> 00:00:25.000\n"
        "Hoje vamos provar autovalores e diagonalizacao de matrizes.\n",
        encoding="utf-8",
    )
    seg_res = _run_script(
        "skills/youtube-study/scripts/study_cli.py",
        "segments",
        str(vtt_file),
        "--topics",
        "autovalores,diagonalizacao",
    )
    assert seg_res.returncode == 0
    segments = json.loads(seg_res.stdout)
    assert len(segments) == 1
    assert segments[0]["start_seconds"] == 10

    candidate = {
        "video_id": "abc12345678",
        "title": "Autovalores e Autovetores",
        "url": "https://www.youtube.com/watch?v=abc12345678",
        "channel_name": "UNIVESP",
        "authority_tier": "Tier 1: Institucional e Academico",
        "authority_evidence": "Canal oficial listado em univesp.br.",
        "language": "pt",
        "duration_seconds": 2400,
        "validation_method": "chapters_and_transcript",
        "study_role": "Base conceitual",
        "depth_score": 0.9,
        "structure_score": 0.85,
        "recency_score": 0.8,
        "subtitles": {"manual_langs": ["pt"], "auto_langs": []},
    }
    rank_res = _run_script(
        "skills/youtube-study/scripts/study_cli.py",
        "rank",
        "-",
        stdin_text=json.dumps([candidate]),
    )
    assert rank_res.returncode == 0
    ranked = json.loads(rank_res.stdout)
    assert len(ranked["approved"]) == 1
    assert ranked["approved"][0]["video_id"] == "abc12345678"

    session = {
        "topic": "Autovalores",
        "analysis_date": "2026-11-29",
        "is_local_env": True,
        "ffmpeg_available": True,
        "candidates": [candidate],
        "rejected": [],
    }
    render_res = _run_script(
        "skills/youtube-study/scripts/study_cli.py",
        "render",
        "-",
        "--base-dir",
        str(tmp_path),
        stdin_text=json.dumps(session),
    )
    assert render_res.returncode == 0
    rendered = json.loads(render_res.stdout)
    assert Path(rendered["study_guide"]).is_file()
    assert Path(rendered["study_manifest"]).is_file()

    custom_session = {
        **session,
        "topic": "Bancos de Dados Distribuidos",
        "destination_dir": "bd-distribuidos",
    }
    custom_res = _run_script(
        "skills/youtube-study/scripts/study_cli.py",
        "render",
        "-",
        "--base-dir",
        str(tmp_path),
        stdin_text=json.dumps(custom_session),
    )
    assert custom_res.returncode == 0
    custom_rendered = json.loads(custom_res.stdout)
    assert Path(custom_rendered["study_guide"]).parent == (
        tmp_path / "bd-distribuidos"
    ).resolve()


def test_data_project_architecture_cli_subcommands(tmp_path: Path) -> None:
    """Valida subcomandos scaffold, audit e manifest do data_arch_cli."""
    project_dir = tmp_path / "vendas-medallion"
    scaffold_res = _run_script(
        "skills/data-project-architecture/scripts/data_arch_cli.py",
        "scaffold",
        "--name",
        "vendas-medallion",
        "--output",
        str(project_dir),
        "--json",
    )
    assert scaffold_res.returncode == 0
    scaffold_payload = json.loads(scaffold_res.stdout)
    assert scaffold_payload["file_count"] >= 20
    assert (project_dir / "src" / "vendas_medallion" / "config.py").is_file()

    audit_ok = _run_script(
        "skills/data-project-architecture/scripts/data_arch_cli.py",
        "audit",
        str(project_dir),
        "--json",
    )
    assert audit_ok.returncode == 0
    audit_payload = json.loads(audit_ok.stdout)
    assert audit_payload["approved"] is True
    assert audit_payload["error_count"] == 0

    raw_file = project_dir / "data" / "raw" / "erp" / "2026" / "vendas_2026_1t.csv"
    raw_file.parent.mkdir(parents=True, exist_ok=True)
    raw_file.write_text("id,valor\n1,100.0\n", encoding="utf-8")
    manifest_file = project_dir / "data" / "raw" / "manifest.sha256.json"

    create_res = _run_script(
        "skills/data-project-architecture/scripts/data_arch_cli.py",
        "manifest",
        "create",
        str(project_dir / "data" / "raw"),
        "--output",
        str(manifest_file),
        "--json",
    )
    assert create_res.returncode == 0
    assert json.loads(create_res.stdout)["file_count"] == 1

    verify_ok = _run_script(
        "skills/data-project-architecture/scripts/data_arch_cli.py",
        "manifest",
        "verify",
        str(project_dir / "data" / "raw"),
        "--manifest",
        str(manifest_file),
        "--json",
    )
    assert verify_ok.returncode == 0
    assert json.loads(verify_ok.stdout)["ok"] is True

    raw_file.write_text("id,valor\n1,999.0\n", encoding="utf-8")
    verify_fail = _run_script(
        "skills/data-project-architecture/scripts/data_arch_cli.py",
        "manifest",
        "verify",
        str(project_dir / "data" / "raw"),
        "--manifest",
        str(manifest_file),
        "--json",
    )
    assert verify_fail.returncode == 1
    assert json.loads(verify_fail.stdout)["modified"] == ["erp/2026/vendas_2026_1t.csv"]

    missing_dir = _run_script(
        "skills/data-project-architecture/scripts/data_arch_cli.py",
        "audit",
        str(tmp_path / "inexistente"),
    )
    assert missing_dir.returncode == 2
    assert "Erro:" in missing_dir.stderr


def test_api_impl_modularization_cli_subcommands(tmp_path: Path) -> None:
    """Valida subcomandos scaffold, audit e config do boundary_cli."""
    project_dir = tmp_path / "payments-service"
    scaffold_res = _run_script(
        "skills/api-impl-modularization/scripts/boundary_cli.py",
        "scaffold",
        "--name",
        "payments-service",
        "--output",
        str(project_dir),
        "--enforcer",
        "import-linter",
        "--json",
    )
    assert scaffold_res.returncode == 0
    scaffold_payload = json.loads(scaffold_res.stdout)
    assert scaffold_payload["file_count"] >= 12
    assert (project_dir / "src" / "payments_service" / "bootstrap.py").is_file()

    audit_ok = _run_script(
        "skills/api-impl-modularization/scripts/boundary_cli.py",
        "audit",
        str(project_dir),
        "--json",
    )
    assert audit_ok.returncode == 0
    ok_payload = json.loads(audit_ok.stdout)
    assert ok_payload["approved"] is True
    assert ok_payload["error_count"] == 0

    bad_impl = project_dir / "src" / "payments_service" / "impl" / "workflow_service.py"
    bad_impl.write_text(
        "from payments_service.impl.memory_repository import InMemoryRepository\n",
        encoding="utf-8",
    )
    audit_fail = _run_script(
        "skills/api-impl-modularization/scripts/boundary_cli.py",
        "audit",
        str(project_dir),
        "--json",
    )
    assert audit_fail.returncode == 1
    fail_payload = json.loads(audit_fail.stdout)
    assert fail_payload["approved"] is False
    assert any(item["rule_id"] == "MOD-003" for item in fail_payload["findings"])

    cfg_res = _run_script(
        "skills/api-impl-modularization/scripts/boundary_cli.py",
        "config",
        "--tool",
        "tach",
        "--package",
        "payments_service",
    )
    assert cfg_res.returncode == 0
    assert 'path = "payments_service.bootstrap"' in cfg_res.stdout

    missing = _run_script(
        "skills/api-impl-modularization/scripts/boundary_cli.py",
        "audit",
        str(tmp_path / "nao-existe"),
    )
    assert missing.returncode == 2
    assert "Erro:" in missing.stderr


def test_python_quality_audit_cli_subcommands(tmp_path: Path) -> None:
    """Valida subcomandos config e audit do quality_audit_cli."""
    cfg_res = _run_script(
        "skills/python-quality-audit/scripts/quality_audit_cli.py",
        "config",
        "--target-version",
        "py312",
    )
    assert cfg_res.returncode == 0
    assert "BLE001" in cfg_res.stdout
    assert "B014" in cfg_res.stdout
    assert 'target-version = "py312"' in cfg_res.stdout

    project_dir = tmp_path / "sample-py"
    (project_dir / "src").mkdir(parents=True)
    (project_dir / "pyproject.toml").write_text(cfg_res.stdout, encoding="utf-8")
    (project_dir / "src" / "ok.py").write_text(
        '"""Modulo valido."""\n\n\n'
        "def add(a: int, b: int) -> int:\n"
        '    """Soma dois inteiros."""\n'
        "    return a + b\n",
        encoding="utf-8",
    )

    audit_ok = _run_script(
        "skills/python-quality-audit/scripts/quality_audit_cli.py",
        "audit",
        str(project_dir),
        "--json",
    )
    assert audit_ok.returncode == 0
    ok_payload = json.loads(audit_ok.stdout)
    assert ok_payload["approved"] is True
    assert ok_payload["findings"] == []

    (project_dir / "src" / "bad.py").write_text(
        '"""Modulo irregular."""\n\n'
        "import unittest\n\n\n"
        "def risky() -> None:\n"
        '    """Captura generica silenciada."""\n'
        "    try:\n"
        "        int('x')\n"
        "    except Exception:\n"
        "        pass\n",
        encoding="utf-8",
    )
    audit_fail = _run_script(
        "skills/python-quality-audit/scripts/quality_audit_cli.py",
        "audit",
        str(project_dir),
        "--json",
    )
    assert audit_fail.returncode == 1
    fail_payload = json.loads(audit_fail.stdout)
    assert fail_payload["approved"] is False
    found_rules = {item["rule_id"] for item in fail_payload["findings"]}
    assert {"PQA-003", "PQA-004", "PQA-005"}.issubset(found_rules)

    missing = _run_script(
        "skills/python-quality-audit/scripts/quality_audit_cli.py",
        "audit",
        str(tmp_path / "inexistente"),
    )
    assert missing.returncode == 2
    assert "Erro:" in missing.stderr


def test_python_performance_optimization_cli_subcommands(tmp_path: Path) -> None:
    """Valida subcomandos scan, profile e compare do perf_profile_cli."""
    script_rel = "skills/python-performance-optimization/scripts/perf_profile_cli.py"

    sample_dir = tmp_path / "perf-sample"
    sample_dir.mkdir()
    clean_py = sample_dir / "clean_mod.py"
    clean_py.write_text(
        '"""Modulo limpo para profiling."""\n\n\n'
        "def compute_fast() -> int:\n"
        '    """Soma rapida."""\n'
        "    return sum(i * i for i in range(4000))\n",
        encoding="utf-8",
    )

    scan_ok = _run_script(script_rel, "scan", str(sample_dir), "--json")
    assert scan_ok.returncode == 0
    scan_payload = json.loads(scan_ok.stdout)
    assert scan_payload["approved"] is True
    assert scan_payload["findings"] == []

    bad_py = sample_dir / "slow_mod.py"
    bad_py.write_text(
        '"""Modulo com antipadrao bloqueante."""\n\n\n'
        "def build_str(n: int) -> str:\n"
        '    """Concatenacao em loop."""\n'
        '    out = ""\n'
        "    for i in range(n):\n"
        "        out += str(i)\n"
        "    return out\n",
        encoding="utf-8",
    )
    scan_fail = _run_script(script_rel, "scan", str(sample_dir), "--json")
    assert scan_fail.returncode == 1
    fail_payload = json.loads(scan_fail.stdout)
    assert fail_payload["approved"] is False
    assert any(item["rule_id"] == "PERF-001" for item in fail_payload["findings"])

    base_out = tmp_path / "baseline.json"
    cand_out = tmp_path / "candidate.json"
    prof_res = _run_script(
        script_rel,
        "profile",
        f"{clean_py}:compute_fast",
        "--warmup",
        "1",
        "--runs",
        "3",
        "--top",
        "5",
        "--output",
        str(base_out),
        "--json",
    )
    assert prof_res.returncode == 0
    prof_payload = json.loads(prof_res.stdout)
    assert prof_payload["target"] == "clean_mod.py:compute_fast"
    assert base_out.is_file()

    cand_out.write_text(
        json.dumps(
            {
                "target": "clean_mod.py:compute_fast",
                "median_ms": max(prof_payload["median_ms"] / 2.0, 0.0001),
                "peak_memory_kib": prof_payload["peak_memory_kib"],
            }
        ),
        encoding="utf-8",
    )
    comp_ok = _run_script(
        script_rel,
        "compare",
        str(base_out),
        str(cand_out),
        "--min-speedup",
        "1.5",
        "--json",
    )
    assert comp_ok.returncode == 0
    comp_payload = json.loads(comp_ok.stdout)
    assert comp_payload["approved"] is True
    assert comp_payload["verdict"] == "IMPROVED"

    missing = _run_script(script_rel, "scan", str(tmp_path / "nao-existe"))
    assert missing.returncode == 2
    assert "Erro:" in missing.stderr

    for subcmd in ("scan", "profile", "compare"):
        help_res = _run_script(script_rel, subcmd, "--help")
        assert help_res.returncode == 0
        assert "usage:" in help_res.stdout.lower()


def test_fluxo_editorial_cli_subcommands(tmp_path: Path) -> None:
    """Valida CLI channel_lint.py para arquivo, stdin, JSON, erro e --help."""
    script_rel = (
        "skills/fluxo-editorial/scripts/channel_lint.py"
    )

    help_res = _run_script(script_rel, "--help")
    assert help_res.returncode == 0
    assert "usage:" in help_res.stdout.lower()

    clean_comment = (
        "Separar regra de calculo da interface reduz falhas silenciosas quando "
        "uma coluna muda na origem. Em paineis com dezenas de graficos sem uso, "
        "o custo real esta na manutencao invisivel. Antes de adicionar metricas "
        "em tempo real, vale auditar logs de acesso e definir qual decisao "
        "depende de cada numero."
    )
    ok_file = tmp_path / "comentario.md"
    ok_file.write_text(clean_comment, encoding="utf-8")

    ok_res = _run_script(
        script_rel, "--channel", "comentario", str(ok_file), "--json"
    )
    assert ok_res.returncode == 0
    ok_payload = json.loads(ok_res.stdout)
    assert ok_payload["approved"] is True
    assert ok_payload["error_count"] == 0

    bad_res = _run_script(
        script_rel,
        "--channel",
        "email",
        "-",
        stdin_text="Manda pra mim ate sexta #Dados",
    )
    assert bad_res.returncode == 1
    assert "ECO-011" in bad_res.stdout
    assert "ECO-012" in bad_res.stdout
    assert "ECO-002" in bad_res.stdout

    missing_res = _run_script(
        script_rel,
        "--channel",
        "blog",
        str(tmp_path / "inexistente.md"),
    )
    assert missing_res.returncode == 2
    assert "Erro:" in missing_res.stderr
