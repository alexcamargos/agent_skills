"""Testes unitarios, de contrato e seguranca para python-performance-optimization."""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import (
    check_skill_warnings,
    validate_skill_directory,
    validate_skill_evals,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "python-performance-optimization"


def _load_cli_module() -> ModuleType:
    """Carrega dinamicamente o modulo standalone perf_profile_cli.py da skill.

    Returns:
        Modulo Python carregado com as funcoes de varredura, profiling e comparacao.
    """
    module_path = SKILL_DIR / "scripts" / "perf_profile_cli.py"
    spec = importlib.util.spec_from_file_location(
        "python_performance_optimization_cli", module_path
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["python_performance_optimization_cli"] = module
    spec.loader.exec_module(module)
    return module


def test_python_performance_optimization_metadata_and_topology() -> None:
    """Valida topologia plana, frontmatter, evals e ausencia de alertas de TOC."""
    assert SKILL_DIR.is_dir()
    assert (SKILL_DIR / "SKILL.md").is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "evals.json").is_file()
    assert (SKILL_DIR / "references" / "profiling-and-benchmarking.md").is_file()
    assert (SKILL_DIR / "references" / "optimization-patterns.md").is_file()
    assert (SKILL_DIR / "scripts" / "perf_profile_cli.py").is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "python-performance-optimization"
    desc_lower = metadata.description.lower()
    assert "cprofile" in desc_lower
    assert "tracemalloc" in desc_lower
    assert "uv" in desc_lower
    assert check_skill_warnings(SKILL_DIR) == []

    suite = validate_skill_evals(SKILL_DIR)
    assert suite.skill == "python-performance-optimization"
    assert sum(1 for case in suite.cases if case.should_trigger) >= 3
    assert sum(1 for case in suite.cases if not case.should_trigger) >= 1


def test_python_performance_optimization_security_audit() -> None:
    """Garante aprovacao integral da skill pelo auditor estatico de seguranca."""
    result = LocalSecurityAuditor.audit_skill(SKILL_DIR)
    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert result.findings == []


def test_skill_markdown_and_references_follow_project_rules() -> None:
    """Verifica secoes canonicas, exclusividade uv e ausencia de palavras reservadas."""
    skill_text = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    lowered = skill_text.lower()

    assert "claude" not in lowered
    assert "anthropic" not in lowered
    assert "pip install" not in lowered or "nunca sugira `pip install`" in lowered

    for token in (
        "## Quando Usar",
        "## Metodologia Passo a Passo",
        "## Regras e Boas Praticas",
        "## Formato de Saida",
        "python-quality-audit",
        "perf_profile_cli.py scan",
        "perf_profile_cli.py profile",
        "perf_profile_cli.py compare",
        "time.perf_counter()",
        "tracemalloc",
        "uv run",
    ):
        assert token in skill_text

    prof_ref = (SKILL_DIR / "references" / "profiling-and-benchmarking.md").read_text(
        encoding="utf-8"
    )
    assert "pip install" not in prof_ref.lower()
    for token in ("cProfile", "py-spy", "tracemalloc", "memray", "pytest-benchmark"):
        assert token in prof_ref

    opt_ref = (SKILL_DIR / "references" / "optimization-patterns.md").read_text(
        encoding="utf-8"
    )
    assert "pip install" not in opt_ref.lower()
    for token in (
        "collections.deque",
        "@dataclass(slots=True)",
        "WeakValueDictionary",
        "ProcessPoolExecutor",
        "asyncio.Semaphore",
        "executemany",
    ):
        assert token in opt_ref


def test_scan_path_approves_clean_performant_code(tmp_path: Path) -> None:
    """Aprova repositorio Python limpo sem antipadroes de desempenho."""
    cli = _load_cli_module()
    repo = tmp_path / "fast-app"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "pipeline.py").write_text(
        '"""Modulo idiomático e eficiente."""\n\n'
        "from collections import deque\n"
        "from pathlib import Path\n"
        "import time\n\n\n"
        "def join_items(items: list[int]) -> str:\n"
        '    """Concatena inteiros em tempo linear."""\n'
        '    return ",".join(str(item) for item in items)\n\n\n'
        "def drain_queue(items: list[str]) -> list[str]:\n"
        '    """Drena fila com deque em O(1)."""\n'
        "    queue = deque(items)\n"
        "    out: list[str] = []\n"
        "    while queue:\n"
        "        out.append(queue.popleft())\n"
        "    return out\n\n\n"
        "def count_non_empty(path: Path) -> int:\n"
        '    """Conta linhas via streaming."""\n'
        "    t0 = time.perf_counter()\n"
        "    with path.open(encoding='utf-8') as handle:\n"
        "        total = sum(1 for line in handle if line.strip())\n"
        "    _elapsed = time.perf_counter() - t0\n"
        "    return total\n",
        encoding="utf-8",
    )

    report = cli.scan_path(repo)
    assert report.approved is True
    assert report.critical_count == 0
    assert report.high_count == 0
    assert report.medium_count == 0
    assert report.low_count == 0
    assert report.scanned_files == 1
    assert report.findings == []


def test_scan_path_detects_all_perf_antipatterns(tmp_path: Path) -> None:
    """Detecta deterministicamente todas as regras PERF-001..PERF-007."""
    cli = _load_cli_module()
    repo = tmp_path / "slow-app"
    (repo / "src").mkdir(parents=True)

    (repo / "src" / "bottlenecks.py").write_text(
        '"""Modulo com antipadroes classicos de desempenho."""\n\n'
        "import time\n\n\n"
        "def slow_concat(items: list[int]) -> str:\n"
        '    """PERF-001 e PERF-002."""\n'
        "    start = time.time()\n"
        '    buf = ""\n'
        "    for item in items:\n"
        "        buf += str(item)\n"
        "    _elapsed = time.time() - start\n"
        "    return buf\n\n\n"
        "def slow_file_and_db(path: str, conn, rows: list[str]) -> int:\n"
        '    """PERF-003, PERF-004 e PERF-005."""\n'
        "    with open(path, encoding='utf-8') as fh:\n"
        "        lines = fh.readlines()\n"
        "    queue = list(rows)\n"
        "    while queue:\n"
        "        item = queue.pop(0)\n"
        "        conn.execute('INSERT INTO t VALUES (?)', (item,))\n"
        "        conn.commit()\n"
        "    return len(lines)\n\n\n"
        "async def blocking_coro(requests_mod) -> None:\n"
        '    """PERF-006: chamadas bloqueantes em async def."""\n'
        "    time.sleep(0.1)\n"
        "    requests.get('https://example.com')\n",
        encoding="utf-8",
    )

    # PERF-007: erro de sintaxe e arquivo nao-UTF-8
    (repo / "src" / "broken.py").write_text(
        "def broken(:\n    pass\n", encoding="utf-8"
    )
    (repo / "src" / "latin1.py").write_bytes(b"# coment\xe1rio\nx = 1\n")

    report = cli.scan_path(repo)
    assert report.approved is False
    assert report.scanned_files == 3

    found_rules = {finding.rule_id for finding in report.findings}
    for expected in (
        "PERF-001",
        "PERF-002",
        "PERF-003",
        "PERF-004",
        "PERF-005",
        "PERF-006",
        "PERF-007",
    ):
        assert expected in found_rules

    assert report.critical_count == 2
    assert report.high_count >= 5
    assert report.medium_count >= 2

    with pytest.raises(FileNotFoundError):
        cli.scan_path(tmp_path / "inexistente")


def test_profile_and_compare_end_to_end(tmp_path: Path) -> None:
    """Executa profiling real de duas implementacoes e valida comparacao."""
    cli = _load_cli_module()
    target_file = tmp_path / "workloads.py"
    target_file.write_text(
        '"""Cargas reais para testar profiling e comparacao."""\n\n'
        "def workload_sample() -> int:\n"
        '    """Calcula soma de quadrados."""\n'
        "    data = [i * i for i in range(5000)]\n"
        "    return sum(data)\n",
        encoding="utf-8",
    )

    report = cli.profile_target(
        f"{target_file}:workload_sample",
        warmup=1,
        runs=3,
        top=5,
    )
    assert report.target == "workloads.py:workload_sample"
    assert report.runs == 3
    assert report.warmup == 1
    assert report.min_ms > 0
    assert report.min_ms <= report.median_ms <= report.max_ms
    assert report.peak_memory_kib > 0
    assert len(report.hot_functions) >= 1
    assert len(report.memory_hotspots) >= 1

    md = cli.format_profile_markdown(report)
    assert "# Perfil de Desempenho" in md
    assert "Top Funcoes (cProfile)" in md
    assert "Top Alocacoes (tracemalloc)" in md

    base_json = tmp_path / "base.json"
    fast_json = tmp_path / "fast.json"
    slow_json = tmp_path / "slow.json"

    base_json.write_text(
        json.dumps(
            {
                "target": "mod.py:run",
                "median_ms": 100.0,
                "peak_memory_kib": 1000.0,
            }
        ),
        encoding="utf-8",
    )
    fast_json.write_text(
        json.dumps(
            {
                "target": "mod.py:run",
                "median_ms": 25.0,
                "peak_memory_kib": 800.0,
            }
        ),
        encoding="utf-8",
    )
    slow_json.write_text(
        json.dumps(
            {
                "target": "mod.py:run",
                "median_ms": 140.0,
                "peak_memory_kib": 1500.0,
            }
        ),
        encoding="utf-8",
    )

    improved = cli.compare_profiles(base_json, fast_json, min_speedup=1.2)
    assert improved.approved is True
    assert improved.verdict == "IMPROVED"
    assert improved.speedup == 4.0
    assert improved.latency_delta_pct == -75.0
    assert improved.memory_delta_pct == -20.0
    assert "IMPROVED" in cli.format_comparison_markdown(improved)

    regressed = cli.compare_profiles(base_json, slow_json, min_speedup=1.0)
    assert regressed.approved is False
    assert regressed.verdict == "REGRESSED"
    assert regressed.speedup < 1.0


def test_profile_and_compare_input_validation(tmp_path: Path) -> None:
    """Valida tratamento explicito de erros para entradas invalidas."""
    cli = _load_cli_module()

    with pytest.raises(ValueError, match="Alvo invalido"):
        cli.profile_target("sem_dois_pontos.py")

    with pytest.raises(FileNotFoundError):
        cli.profile_target(f"{tmp_path / 'ausente.py'}:fn")

    with pytest.raises(ValueError, match="--runs"):
        cli.profile_target("x.py:fn", runs=0)

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{invalido", encoding="utf-8")
    with pytest.raises(ValueError, match="JSON invalido"):
        cli.compare_profiles(bad_json, bad_json)

    incomplete = tmp_path / "incomplete.json"
    incomplete.write_text('{"target": "a"}', encoding="utf-8")
    with pytest.raises(ValueError, match="campos"):
        cli.compare_profiles(incomplete, incomplete)
