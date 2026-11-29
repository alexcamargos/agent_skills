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
