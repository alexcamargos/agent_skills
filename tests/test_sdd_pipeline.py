"""Testes unitarios, de conformidade, seguranca e CLI para a skill sdd-pipeline."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import (
    MAX_SKILL_BODY_LINES,
    RESERVED_NAME_WORDS,
    check_skill_warnings,
    validate_skill_directory,
    validate_skill_evals,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "sdd-pipeline"
SKILL_FILE = SKILL_DIR / "SKILL.md"
GATES_REF = SKILL_DIR / "references" / "gates-and-review-checklists.md"
DOCS_REF = SKILL_DIR / "references" / "living-docs-and-improve.md"
CLI_PATH = SKILL_DIR / "scripts" / "sdd_gate_cli.py"


def _load_cli_module() -> ModuleType:
    """Carrega dinamicamente o modulo standalone sdd_gate_cli.py da skill.

    Returns:
        Modulo Python carregado com as funcoes de portoes do SDD.
    """
    spec = importlib.util.spec_from_file_location("sdd_pipeline_gate_cli", CLI_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["sdd_pipeline_gate_cli"] = module
    spec.loader.exec_module(module)
    return module


def _run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    """Executa sdd_gate_cli.py em subprocesso isolado.

    Args:
        *args: Argumentos posicionais e flags de linha de comando.

    Returns:
        CompletedProcess contendo stdout, stderr e returncode.
    """
    return subprocess.run(
        [sys.executable, str(CLI_PATH), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def _init_git_repo(repo_dir: Path) -> None:
    """Inicializa um repositorio Git temporario com configuracao minima local.

    Args:
        repo_dir: Diretorio do repositorio temporario.
    """
    repo_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", str(repo_dir)], check=True, capture_output=True)
    subprocess.run(
        ["git", "-C", str(repo_dir), "config", "user.email", "tester@example.com"],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(repo_dir), "config", "user.name", "Test Runner"],
        check=True,
        capture_output=True,
    )


def test_sdd_pipeline_topology_metadata_and_evals() -> None:
    """Valida topologia plana, frontmatter, evals e ausencia de alertas de TOC."""
    assert SKILL_DIR.is_dir()
    assert SKILL_FILE.is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert (SKILL_DIR / "evals.json").is_file()
    assert GATES_REF.is_file()
    assert DOCS_REF.is_file()
    assert CLI_PATH.is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "sdd-pipeline"
    assert "tdd" in metadata.description.lower()
    assert check_skill_warnings(SKILL_DIR) == []

    suite = validate_skill_evals(SKILL_DIR)
    assert suite.skill == "sdd-pipeline"
    assert sum(1 for case in suite.cases if case.should_trigger) >= 3
    assert sum(1 for case in suite.cases if not case.should_trigger) >= 1


def test_sdd_pipeline_security_audit() -> None:
    """Garante aprovacao integral da skill pelo auditor estatico de seguranca."""
    result = LocalSecurityAuditor.audit_skill(SKILL_DIR)
    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert result.findings == []


def test_sdd_pipeline_is_standalone_and_ecc_free() -> None:
    """Garante ausencia de acoplamento ao ECC, palavras reservadas e limite."""
    content = SKILL_FILE.read_text(encoding="utf-8")
    _, _, body = content.split("---", 2)
    assert len(body.splitlines()) <= MAX_SKILL_BODY_LINES

    for md_file in (SKILL_FILE, SKILL_DIR / "README.md", GATES_REF, DOCS_REF):
        lowered = md_file.read_text(encoding="utf-8").lower()
        for word in RESERVED_NAME_WORDS:
            assert word not in lowered, f"Palavra reservada '{word}' em {md_file.name}"
        assert "everything-claude-code" not in lowered
        assert "ecc-plan-canvas" not in lowered
        assert "ecc-memory-mcp" not in lowered
        assert "codehealth-mcp" not in lowered
        assert "gateguard" not in lowered
        assert "continuous-learning-v2" not in lowered

    for token in (
        "## Quando Usar",
        "## Quando Não Usar",
        "## Protocolo Detalhado das 7 Fases",
        "## Regras Inegociáveis",
        "## Matriz de Recursos Internos e Composições Opcionais",
        "## Formato de Saída",
        "sdd_gate_cli.py preflight",
        "sdd_gate_cli.py impact",
        "sdd_gate_cli.py diff-guard",
        "references/gates-and-review-checklists.md",
        "references/living-docs-and-improve.md",
    ):
        assert token in content, f"Token obrigatorio ausente em SKILL.md: {token}"


def test_preflight_approves_complete_repo_and_picks_next_slice(tmp_path: Path) -> None:
    """Valida preflight aprovado e selecao exata da primeira fatia pendente [ ]."""
    repo = tmp_path / "app"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "spec.md").write_text("# Spec\nContrato v1.\n", encoding="utf-8")
    (repo / "docs" / "tasks.md").write_text(
        "# Tasks\n- [x] Fatia 1 concluida\n- [ ] Fatia 2 pendente\n- [ ] Fatia 3\n",
        encoding="utf-8",
    )
    (repo / "AGENTS.md").write_text("# Regras\nuv run pytest\n", encoding="utf-8")

    res = _run_cli("preflight", str(repo), "--json")
    assert res.returncode == 0
    payload = json.loads(res.stdout)
    assert payload["approved"] is True
    assert payload["total_tasks"] == 3
    assert payload["completed_tasks"] == 1
    assert payload["pending_tasks"] == 2
    assert payload["next_slice"]["title"] == "Fatia 2 pendente"
    assert payload["next_slice"]["line"] == 3


def test_preflight_blocks_missing_artifacts_and_empty_tasks(tmp_path: Path) -> None:
    """Bloqueia preflight quando faltam artefatos obrigatorios ou checklist."""
    repo = tmp_path / "incomplete"
    (repo / "docs").mkdir(parents=True)
    (repo / "docs" / "spec.md").write_text("# Spec\n", encoding="utf-8")
    (repo / "docs" / "tasks.md").write_text("# Tasks sem checklist\n", encoding="utf-8")

    res = _run_cli("preflight", str(repo), "--json")
    assert res.returncode == 1
    payload = json.loads(res.stdout)
    assert payload["approved"] is False
    rule_ids = {item["rule_id"] for item in payload["findings"]}
    assert "SDD-003" in rule_ids
    assert "SDD-004" in rule_ids


def test_impact_collects_symbols_importers_and_duplicates(tmp_path: Path) -> None:
    """Coleta consumidores, simbolos publicos e duplicatas antes da edicao."""
    repo = tmp_path / "project"
    (repo / "src" / "billing").mkdir(parents=True)
    (repo / "src" / "legacy").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)

    (repo / "src" / "billing" / "invoice.py").write_text(
        '"""Modulo de faturas."""\n\n'
        "class InvoiceService:\n    pass\n\n"
        "def create_invoice() -> None:\n    pass\n\n"
        "def _private_helper() -> None:\n    pass\n",
        encoding="utf-8",
    )
    (repo / "src" / "billing" / "api.py").write_text(
        "from billing.invoice import create_invoice\n",
        encoding="utf-8",
    )
    (repo / "src" / "legacy" / "invoice.py").write_text(
        "# duplicata com mesmo stem\n",
        encoding="utf-8",
    )
    (repo / "tests" / "test_invoice.py").write_text(
        "from billing.invoice import InvoiceService\n",
        encoding="utf-8",
    )

    res = _run_cli("impact", str(repo), "src/billing/invoice.py", "--json")
    assert res.returncode == 0
    payload = json.loads(res.stdout)
    assert payload["exists"] is True
    assert payload["public_symbols"] == ["class InvoiceService", "def create_invoice"]
    assert "src/billing/api.py" in payload["importers"]
    assert "tests/test_invoice.py" in payload["importers"]
    assert payload["duplicate_stem_files"] == ["src/legacy/invoice.py"]


def test_impact_rejects_path_outside_repository(tmp_path: Path) -> None:
    """Retorna codigo 2 quando o alvo informado escapa do diretorio do repositorio."""
    repo = tmp_path / "repo"
    repo.mkdir()
    res = _run_cli("impact", str(repo), "../fora.py")
    assert res.returncode == 2
    assert "fora do repositorio" in res.stderr


def test_diff_guard_approves_clean_git_slice(tmp_path: Path) -> None:
    """Aprova diff limpo com excecao especifica, sem segredos e sem debug."""
    repo = tmp_path / "clean-git"
    _init_git_repo(repo)
    (repo / "app.py").write_text(
        '"""App inicial."""\n\ndef add(a: int, b: int) -> int:\n    return a + b\n',
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(repo), "add", "app.py"], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-m", "feat: inicial"],
        check=True,
        capture_output=True,
    )

    (repo / "app.py").write_text(
        '"""App atualizado."""\n\n'
        "def add(a: int, b: int) -> int:\n    return a + b\n\n"
        "def parse_int(raw: str) -> int:\n"
        "    try:\n"
        "        return int(raw)\n"
        "    except ValueError as err:\n"
        '        raise ValueError("valor invalido") from err\n',
        encoding="utf-8",
    )

    res = _run_cli("diff-guard", str(repo), "--json")
    assert res.returncode == 0
    payload = json.loads(res.stdout)
    assert payload["approved"] is True
    assert payload["findings"] == []


def test_diff_guard_blocks_secrets_debug_broad_except_and_env(tmp_path: Path) -> None:
    """Bloqueia diff com arquivo .env, credencial literal, breakpoint e except amplo."""
    repo = tmp_path / "dirty-git"
    _init_git_repo(repo)
    (repo / "service.py").write_text('"""Base."""\n', encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "service.py"], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-m", "chore: base"],
        check=True,
        capture_output=True,
    )

    (repo / ".env").write_text("DATABASE_URL=postgres://local\n", encoding="utf-8")
    (repo / "service.py").write_text(
        '"""Servico com problemas."""\n\n'
        'api_key = "super_secret_token_value_123456"\n\n'
        "def run() -> None:\n"
        "    breakpoint()\n"
        "    try:\n"
        "        int('x')\n"
        "    except Exception:\n"
        "        pass\n",
        encoding="utf-8",
    )

    res = _run_cli("diff-guard", str(repo), "--json")
    assert res.returncode == 1
    payload = json.loads(res.stdout)
    assert payload["approved"] is False
    rule_ids = {item["rule_id"] for item in payload["findings"]}
    assert "SDD-SEC-001" in rule_ids
    assert "SDD-SEC-002" in rule_ids
    assert "SDD-HYG-001" in rule_ids
    assert "SDD-HLTH-001" in rule_ids


def test_diff_guard_staged_mode_ignores_unstaged_dirty_files(tmp_path: Path) -> None:
    """Em modo --staged, avalia somente arquivos adicionados ao indice Git."""
    repo = tmp_path / "staged-git"
    _init_git_repo(repo)
    (repo / "ok.py").write_text(
        '"""Modulo limpo."""\n\ndef ping() -> str:\n    return "pong"\n',
        encoding="utf-8",
    )
    (repo / ".env").write_text("SECRET=1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "ok.py"], check=True)

    staged_res = _run_cli("diff-guard", str(repo), "--staged", "--json")
    assert staged_res.returncode == 0
    staged_payload = json.loads(staged_res.stdout)
    assert staged_payload["approved"] is True
    assert staged_payload["changed_files"] == ["ok.py"]


def test_python_health_detects_long_function_and_deep_nesting(tmp_path: Path) -> None:
    """Valida deteccao de funcoes longas e aninhamento profundo na saude local."""
    cli = _load_cli_module()
    body_lines = "\n".join(f"    x_{i} = {i}" for i in range(65))
    code = (
        "def deep_and_long(a: bool) -> int:\n"
        "    if a:\n"
        "        for i in range(2):\n"
        "            while i < 1:\n"
        "                if i == 0:\n"
        "                    try:\n"
        "                        return i\n"
        "                    except ValueError:\n"
        "                        return -1\n"
        f"{body_lines}\n"
        "    return 0\n"
    )
    target = tmp_path / "complex.py"
    target.write_text(code, encoding="utf-8")

    findings = cli._audit_python_health(target, "complex.py")
    rule_ids = {item.rule_id for item in findings}
    assert "SDD-HLTH-002" in rule_ids
    assert "SDD-HLTH-003" in rule_ids


def test_diff_guard_untracked_subdir_staged_index_legacy_and_broad_except(
    tmp_path: Path,
) -> None:
    """Valida -uall, leitura do index em --staged, escopo do diff e SDD-HLTH-001."""
    repo = tmp_path / "edge-git"
    _init_git_repo(repo)

    # Arquivo legado ja commitado com except Exception que NAO sera tocado na fatia
    (repo / "legacy.py").write_text(
        '"""Legado."""\n\n'
        "def old_fn() -> None:\n"
        "    try:\n"
        "        int('1')\n"
        "    except Exception:\n"
        "        return\n\n"
        "def new_fn() -> int:\n"
        "    return 1\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "-C", str(repo), "add", "legacy.py"], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "commit", "-m", "chore: legado"],
        check=True,
        capture_output=True,
    )

    # Edicao limpa em new_fn nao deve ser bloqueada por except Exception legado
    (repo / "legacy.py").write_text(
        '"""Legado."""\n\n'
        "def old_fn() -> None:\n"
        "    try:\n"
        "        int('1')\n"
        "    except Exception:\n"
        "        return\n\n"
        "def new_fn() -> int:\n"
        "    return 2\n",
        encoding="utf-8",
    )
    clean_edit = _run_cli("diff-guard", str(repo), "--json")
    assert clean_edit.returncode == 0
    assert json.loads(clean_edit.stdout)["approved"] is True

    # Stage limpo, mas working tree sujo: --staged deve ler o index (aprovado)
    subprocess.run(["git", "-C", str(repo), "add", "legacy.py"], check=True)
    (repo / "legacy.py").write_text(
        '"""Sujo no worktree."""\n\n'
        "def new_fn() -> int:\n"
        "    try:\n"
        "        return int('2')\n"
        "    except (ValueError, Exception):\n"
        "        return 0\n",
        encoding="utf-8",
    )
    staged_clean = _run_cli("diff-guard", str(repo), "--staged", "--json")
    assert staged_clean.returncode == 0
    assert json.loads(staged_clean.stdout)["approved"] is True

    # Novo subdiretorio untracked com .env e .py com tupla/silenciamento
    new_dir = repo / "novo_pacote"
    new_dir.mkdir()
    (new_dir / ".env").write_text("TOKEN=abc\n", encoding="utf-8")
    (new_dir / "mod.py").write_text(
        "import builtins\n\n"
        "def f1() -> None:\n"
        "    try:\n"
        "        int('x')\n"
        "    except (ValueError, Exception):\n"
        "        return\n\n"
        "def f2() -> None:\n"
        "    try:\n"
        "        int('x')\n"
        "    except builtins.BaseException:\n"
        "        return\n\n"
        "def f3() -> None:\n"
        "    try:\n"
        "        int('x')\n"
        "    except ValueError:\n"
        "        pass\n",
        encoding="utf-8",
    )
    untracked_res = _run_cli("diff-guard", str(repo), "--json")
    assert untracked_res.returncode == 1
    payload = json.loads(untracked_res.stdout)
    sec_paths = {
        f["path"] for f in payload["findings"] if f["rule_id"] == "SDD-SEC-001"
    }
    assert "novo_pacote/.env" in sec_paths
    hlth_in_mod = [
        f
        for f in payload["findings"]
        if f["rule_id"] == "SDD-HLTH-001" and f["path"] == "novo_pacote/mod.py"
    ]
    assert len(hlth_in_mod) == 3
