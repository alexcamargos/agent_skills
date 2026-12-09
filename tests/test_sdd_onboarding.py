"""Testes unitarios da skill sdd-onboarding e sua CLI deterministica."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI_PATH = REPO_ROOT / "skills/sdd-onboarding/scripts/sdd_onboarding_cli.py"


def _load_cli() -> ModuleType:
    """Carrega dinamicamente a CLI `sdd_onboarding_cli.py`.

    Returns:
        Modulo Python carregado da CLI de onboarding SDD.
    """
    spec = importlib.util.spec_from_file_location("sdd_onboarding_cli", CLI_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["sdd_onboarding_cli"] = module
    spec.loader.exec_module(module)
    return module


def test_inventory_detects_python_and_web_fullstack_repo(tmp_path: Path) -> None:
    """Valida deteccao de stacks Python + Web, frameworks, entrypoints e hotspots."""
    cli = _load_cli()

    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "legacy-app"\ndependencies = ["fastapi", "pytest"]\n',
        encoding="utf-8",
    )
    (tmp_path / "package.json").write_text(
        json.dumps(
            {
                "name": "legacy-web",
                "main": "web/src/main.tsx",
                "dependencies": {"react": "^18.0.0", "react-dom": "^18.0.0"},
                "devDependencies": {"vite": "^5.0.0", "vitest": "^1.0.0"},
                "scripts": {"test": "vitest run", "build": "vite build"},
            }
        ),
        encoding="utf-8",
    )

    backend = tmp_path / "backend"
    backend.mkdir()
    (backend / "main.py").write_text(
        "from fastapi import FastAPI\napp = FastAPI()\n" + "# linha\n" * 40,
        encoding="utf-8",
    )

    web_src = tmp_path / "web" / "src"
    web_src.mkdir(parents=True)
    (tmp_path / "index.html").write_text("<html><body>App</body></html>\n", "utf-8")
    (web_src / "App.tsx").write_text(
        "export function App() { return null; }\n",
        encoding="utf-8",
    )
    (web_src / "styles.css").write_text("body { margin: 0; }\n", "utf-8")

    tests_dir = tmp_path / "tests"
    tests_dir.mkdir()
    (tests_dir / "test_smoke.py").write_text("def test_ok(): assert True\n", "utf-8")

    # Diretorios ignorados nao devem contaminar contagem
    node_mod = tmp_path / "node_modules" / "pkg"
    node_mod.mkdir(parents=True)
    (node_mod / "index.js").write_text("module.exports = {};\n", encoding="utf-8")

    report = cli.run_inventory(tmp_path)

    assert report.stacks == ["python", "web"]
    assert "fastapi" in report.python_frameworks
    assert "pytest" in report.python_frameworks
    assert "react" in report.web_frameworks
    assert "vite" in report.web_frameworks
    assert "vitest" in report.web_frameworks
    assert "backend/main.py" in report.entrypoints
    assert "index.html" in report.entrypoints
    assert "uv run pytest" in report.candidate_commands
    assert "npm run test" in report.candidate_commands
    assert report.total_test_files == 1
    assert report.total_code_files == 4
    assert report.hotspots[0].path == "backend/main.py"
    assert report.recommended_mode == "completo"


def test_inventory_recommends_incremental_mode_for_large_repo(tmp_path: Path) -> None:
    """Confirma que repositorios acima do limiar recomendam modo incremental."""
    cli = _load_cli()
    src = tmp_path / "src"
    src.mkdir()
    for idx in range(26):
        (src / f"mod_{idx}.py").write_text("VALUE = 1\n", encoding="utf-8")

    report = cli.run_inventory(tmp_path)
    assert report.total_code_files == 26
    assert report.recommended_mode == "incremental"


def test_verify_traceability_approves_valid_references_and_tags(tmp_path: Path) -> None:
    """Valida aprovacao quando referencias arquivo:linha e tags sao validas."""
    cli = _load_cli()

    (tmp_path / "app.py").write_text("a = 1\nb = 2\nc = 3\nd = 4\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "spec.md").write_text(
        "# Spec\n\n"
        "- [ALTA] Soma inicial — Evidencia: `app.py:1-3`\n"
        "- [MEDIA] Fluxo secundario — Evidencia: `app.py:4`\n"
        "- [BAIXA] Regra ambigua — Evidencia: `app.py:2`\n\n"
        "## Lacunas e Ambiguidades\n"
        "- LAC-01: confirmar valor de `b`.\n",
        encoding="utf-8",
    )

    report = cli.run_verify_traceability(tmp_path)

    assert report.approved is True
    assert report.total_references == 3
    assert report.valid_references == 3
    assert report.confidence_counts == {"ALTA": 1, "MEDIA": 1, "BAIXA": 1}
    assert report.findings == []


def test_verify_traceability_blocks_broken_file_or_line_range(tmp_path: Path) -> None:
    """Bloqueia referencias para arquivo inexistente ou linha fora do intervalo."""
    cli = _load_cli()

    (tmp_path / "script.js").write_text("const x = 1;\nconst y = 2;\n", "utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "spec.md").write_text(
        "# Spec\n\n"
        "- [MEDIA] Arquivo ausente: `missing.py:10`\n"
        "- [MEDIA] Linha fora do limite: `script.js:1-99`\n",
        encoding="utf-8",
    )

    report = cli.run_verify_traceability(tmp_path)

    assert report.approved is False
    assert report.valid_references == 0
    rule_ids = {finding.rule_id for finding in report.findings}
    assert "ONB-TRC-001" in rule_ids
    assert "ONB-TRC-002" in rule_ids


def test_handoff_check_approves_ready_repo_and_blocks_incomplete(
    tmp_path: Path,
) -> None:
    """Confirma que handoff-check bloqueia repo incompleto e aprova repo pronto."""
    cli = _load_cli()

    blocked = cli.run_handoff_check(tmp_path)
    assert blocked.approved is False
    assert any(f.rule_id == "ONB-HND-001" for f in blocked.findings)

    (tmp_path / "index.html").write_text("<h1>Legacy</h1>\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text("# AGENTS\n- `npm test`\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "spec.md").write_text(
        "# Spec\n- [ALTA] Titulo principal: `index.html:1`\n",
        encoding="utf-8",
    )
    (tmp_path / "docs" / "tasks.md").write_text(
        "# Tasks\n- [ ] Caracterizar tela inicial\n",
        encoding="utf-8",
    )

    ready = cli.run_handoff_check(tmp_path)
    assert ready.approved is True
    assert ready.total_tasks == 1
    assert ready.pending_tasks == 1
    assert ready.traceability is not None
    assert ready.traceability.approved is True


def test_cli_main_json_and_exit_codes(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Valida codigos de saida 0, 1 e 2 e formato JSON na CLI."""
    cli = _load_cli()

    (tmp_path / "app.py").write_text("print('ok')\n", encoding="utf-8")

    assert cli.main(["inventory", str(tmp_path), "--json"]) == 0
    inv_payload = json.loads(capsys.readouterr().out)
    assert inv_payload["stacks"] == ["python"]

    assert cli.main(["handoff-check", str(tmp_path), "--json"]) == 1
    hnd_payload = json.loads(capsys.readouterr().out)
    assert hnd_payload["approved"] is False

    missing = tmp_path / "nao-existe"
    assert cli.main(["inventory", str(missing)]) == 2
    assert "Erro:" in capsys.readouterr().err
