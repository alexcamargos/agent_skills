"""Testes unitarios, de conformidade e seguranca para a skill asd-ste100-ptbr."""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

from agent_skills.security_auditor import LocalSecurityAuditor, Severity
from agent_skills.validator import validate_skill_directory

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "asd-ste100-ptbr"


def _load_linter_module() -> ModuleType:
    """Carrega dinamicamente o modulo standalone ste_lint_pt.py da skill.

    Returns:
        Modulo Python carregado contendo ``lint``, ``main`` e constantes.
    """
    module_path = SKILL_DIR / "scripts" / "ste_lint_pt.py"
    spec = importlib.util.spec_from_file_location("asd_ste100_ptbr_linter", module_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["asd_ste100_ptbr_linter"] = module
    spec.loader.exec_module(module)
    return module


def test_asd_ste100_ptbr_metadata_and_topology() -> None:
    """Valida topologia, frontmatter YAML e integridade dos arquivos da skill."""
    assert SKILL_DIR.is_dir()
    assert (SKILL_DIR / "SKILL.md").is_file()
    assert (SKILL_DIR / "README.md").is_file()
    assert not (SKILL_DIR / "LICENSE").exists()
    assert (SKILL_DIR / "references").is_dir()
    assert (SKILL_DIR / "examples").is_dir()
    assert (SKILL_DIR / "scripts" / "ste_lint_pt.py").is_file()

    metadata = validate_skill_directory(SKILL_DIR)
    assert metadata.name == "asd-ste100-ptbr"
    assert "asd-ste100" in metadata.description.lower()


def test_asd_ste100_ptbr_security_audit_verdict() -> None:
    """Garante aprovacao integral da skill pelo auditor estatico de seguranca."""
    result = LocalSecurityAuditor.audit_skill(SKILL_DIR)
    assert result.is_safe is True
    assert result.severity == Severity.SAFE
    assert result.findings == []


def test_asd_ste100_ptbr_references_and_examples_integrity() -> None:
    """Verifica presenca e conteudo minimo dos arquivos de referencia e exemplos."""
    expected_paths = [
        SKILL_DIR / "references" / "regras-de-escrita.md",
        SKILL_DIR / "references" / "matriz-conflitos-skills.md",
        SKILL_DIR / "references" / "glossario-substituicoes-pt-br.md",
        SKILL_DIR / "examples" / "antes-depois.md",
        SKILL_DIR / "examples" / "casos-limite-linter.md",
    ]
    for file_path in expected_paths:
        assert file_path.is_file(), f"Arquivo ausente: {file_path}"
        content = file_path.read_text(encoding="utf-8")
        assert len(content.strip()) > 100


def test_linter_detects_core_structural_and_ai_noise_rules() -> None:
    """Verifica deteccao de todas as regras estruturais, lexicais e de ruido de IA."""
    linter = _load_linter_module()
    dirty = (
        "Ótima pergunta! É importante ressaltar que, no cenário atual, "
        "o painel é removido; vou estar enviando o job robusto. "
        "Realize a análise e dê um start no processo. "
        "O job tem falhado. Salve o mesmo. Fico à disposição."
    )
    findings, _ = linter.lint(dirty, mode="estrito")
    found_rules = {item["rule"] for item in findings}
    expected = {
        "introducao-vazia",
        "rodeio-vazio",
        "cliche-ia",
        "voz-passiva",
        "ponto-e-virgula",
        "gerundismo",
        "adjetivo-de-marketing",
        "verbo-suporte",
        "jargao-corporativo",
        "tempo-composto",
        "o-mesmo-pronome",
        "oferta-generica",
    }
    assert expected.issubset(found_rules)


def test_linter_never_flags_epistemic_modality() -> None:
    """Garante que marcadores reais de incerteza nunca geram alertas."""
    linter = _load_linter_module()
    text = (
        "A requisição pode ter falhado. Talvez seja um timeout. "
        "O disco deve ter enchido. O servidor teria falhado. "
        "O servidor pode estar reiniciando. Isso poderia ajudar. "
        "Provavelmente o serviço reiniciou."
    )
    findings, _ = linter.lint(text, mode="estrito")
    assert findings == []


def test_linter_calibrated_word_caps_for_portuguese() -> None:
    """Valida tetos calibrados de 22 (estrito) e 28 (estilo) palavras em PT-BR."""
    linter = _load_linter_module()
    sentence_24 = " ".join(f"termo{i}" for i in range(1, 25)) + "."
    sentence_29 = " ".join(f"termo{i}" for i in range(1, 30)) + "."

    strict_24, _ = linter.lint(sentence_24, mode="estrito")
    style_24, _ = linter.lint(sentence_24, mode="estilo")
    style_29, _ = linter.lint(sentence_29, mode="estilo")

    assert any(item["rule"] == "frase-longa" for item in strict_24)
    assert not any(item["rule"] == "frase-longa" for item in style_24)
    assert any(item["rule"] == "frase-longa" for item in style_29)


def test_linter_ignores_punctuation_code_links_entities_and_filenames() -> None:
    """Verifica masking de codigo inline, links, entidades HTML e nomes de arquivo."""
    linter = _load_linter_module()
    # 22 palavras validas com travessao espacado e codigo inline: nao excede 22
    twenty_one = " ".join(f"termo{i}" for i in range(1, 22))
    text_with_dash = f"- {twenty_one} — `cmd` termo22."
    findings, _ = linter.lint(text_with_dash, mode="estrito")
    assert not any(item["rule"] == "frase-longa" for item in findings)

    # Ponto e virgula em URL Markdown, entidade HTML e codigo multi-backtick
    markdown = (
        "Consulte [guia](https://example.com/a;b) e use ``x; y`` com espaco&nbsp;fixo."
    )
    findings, _ = linter.lint(markdown, mode="estrito")
    assert not any(item["rule"] == "ponto-e-virgula" for item in findings)

    # Nome de arquivo nao dispara rotacao de sinonimos
    code_ref = "Verifique a saida. Rode conferir-dados.py depois."
    findings, _ = linter.lint(code_ref, mode="estrito")
    assert not any(item["rule"] == "rotacao-de-sinonimos" for item in findings)


def test_linter_synonym_rotation_severity_depends_on_mode() -> None:
    """Rotacao de sinonimos e grave no modo estrito e recomendacao no estilo."""
    linter = _load_linter_module()
    text = "Verifique o arquivo de config. Depois confira a saída."

    strict_findings, _ = linter.lint(text, mode="estrito")
    style_findings, _ = linter.lint(text, mode="estilo")

    strict_rot = [f for f in strict_findings if f["rule"] == "rotacao-de-sinonimos"]
    style_rot = [f for f in style_findings if f["rule"] == "rotacao-de-sinonimos"]

    assert len(strict_rot) == 1 and strict_rot[0]["level"] == "grave"
    assert len(style_rot) == 1 and style_rot[0]["level"] == "recomendacao"


def test_linter_nuances_for_portuguese_false_positives() -> None:
    """Garante ausencia de falsos positivos comuns em portugues tecnico."""
    linter = _load_linter_module()
    clean_cases = [
        "O formato é adequado e o certificado é válido.",
        "O dado foi esperado no legado conectado.",
        "Informe o endereço IP e confira a performance.",
        "O valor é o mesmo e usamos o mesmo arquivo.",
        "O processo está rodando agora.",
        "Interrompa o job para liberar o disco.",
        "O job tem cuidado com o disco.",
        "O agente tem que terminar.",
    ]
    for case in clean_cases:
        findings, _ = linter.lint(case, mode="estilo")
        assert findings == [], f"Falso positivo em {case!r}: {findings}"


def test_linter_dangling_conjunction_fixture() -> None:
    """Confirma que a fixture casos-limite-linter.md acusa exatamente dois achados."""
    linter = _load_linter_module()
    fixture_path = SKILL_DIR / "examples" / "casos-limite-linter.md"
    content = fixture_path.read_text(encoding="utf-8")
    findings, _ = linter.lint(content, filename=str(fixture_path), mode="estrito")
    dangling = [f for f in findings if f["rule"] == "conjuncao-solta"]
    assert len(dangling) == 2
    assert [f["line"] for f in dangling] == [7, 8]


def test_linter_tables_abbreviations_and_fences() -> None:
    """Valida contagem por celula de tabela, abreviacoes PT-BR e blocos cercados."""
    linter = _load_linter_module()
    cell_27 = " ".join(f"termo{i}" for i in range(1, 28)) + "."
    table = f"| Rótulo | Detalhe |\n| --- | --- |\n| Claro | {cell_27} |"
    findings, _ = linter.lint(table, mode="estilo")
    assert not any(f["rule"] == "frase-longa" for f in findings)

    # Abreviacao nao divide frase
    twenty = " ".join(f"termo{i}" for i in range(1, 21))
    abbrev = f"Use a ferramenta, p.ex. o {twenty} linter agora mesmo."
    findings, _ = linter.lint(abbrev, mode="estrito")
    assert any(f["rule"] == "frase-longa" for f in findings)

    # Bloco cercado ignorado
    fenced = "~~~\nx = a; y = b\n- item solto e\n~~~"
    findings, _ = linter.lint(fenced, mode="estrito")
    assert findings == []


def test_linter_cli_flags_repeatable_disable_and_utf8_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Testa CLI com --json, --disable repetido, --selftest e erro de UTF-8."""
    linter = _load_linter_module()

    # --selftest passa com codigo 0
    assert linter.main(["--selftest"]) == 0
    assert "selftest OK" in capsys.readouterr().out

    # --disable repetivel acumula regras silenciadas
    sample_file = tmp_path / "doc.md"
    sample_file.write_text(
        "Ótima pergunta! O log; tem erro.\n",
        encoding="utf-8",
    )
    exit_code = linter.main(
        [
            str(sample_file),
            "--json",
            "--disable",
            "ponto-e-virgula",
            "--disable",
            "introducao-vazia",
        ]
    )
    assert exit_code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["hard_count"] == 0

    # Arquivo fora de UTF-8 retorna codigo 2 sem traceback
    bad_utf8 = tmp_path / "invalido.md"
    bad_utf8.write_bytes(b"Texto \xff invalido.\n")
    with pytest.raises(SystemExit) as exc_info:
        linter.main([str(bad_utf8)])
    assert exc_info.value.code == 2
    stderr = capsys.readouterr().err
    assert "invalido.md" in stderr
    assert "Traceback" not in stderr
