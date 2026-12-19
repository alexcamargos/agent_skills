"""Testes unitarios para o scanner do Gen Agent Trust Hub."""

import io
import urllib.error

import pytest
from pytest_mock import MockerFixture

from agent_skills.gen_scanner import GenScanResult, GenTrustHubScanner


def test_generate_badge_markdown_variants() -> None:
    """Valida a emissao de badges com cores e rotulos corretos."""
    safe_badge = GenTrustHubScanner.generate_badge_markdown("SAFE")
    assert "Agent_Trust_Hub-SAFE-brightgreen" in safe_badge

    low_badge = GenTrustHubScanner.generate_badge_markdown("LOW")
    assert "Agent_Trust_Hub-LOW_RISK-yellowgreen" in low_badge

    mod_badge = GenTrustHubScanner.generate_badge_markdown("MODERATE")
    assert "Agent_Trust_Hub-MODERATE_RISK-orange" in mod_badge

    crit_badge = GenTrustHubScanner.generate_badge_markdown("CRITICAL")
    assert "Agent_Trust_Hub-CRITICAL_RISK-red" in crit_badge


def test_scan_url_success_safe(mocker: MockerFixture) -> None:
    """Verifica resposta bem-sucedida de skill classificada como SAFE."""
    mock_response = io.BytesIO(b'{"severity": "SAFE", "isSafe": true, "threats": []}')
    mock_urlopen = mocker.patch("urllib.request.urlopen")
    mock_urlopen.return_value.__enter__.return_value = mock_response

    result = GenTrustHubScanner.scan_url(
        skill_url="https://github.com/org/repo/tree/main/skills/safe-skill"
    )

    assert isinstance(result, GenScanResult)
    assert result.is_safe is True
    assert result.severity == "SAFE"
    assert "Agent_Trust_Hub-SAFE-brightgreen" in result.badge_markdown
    sent_request = mock_urlopen.call_args.args[0]
    assert sent_request.get_header("User-agent") == "AgentSkills-Auditor/0.1.0"


def test_scan_url_success_critical(mocker: MockerFixture) -> None:
    """Verifica resposta de skill classificada com severidade CRITICAL."""
    mock_response = io.BytesIO(
        b'{"severity": "CRITICAL", "isSafe": false, "threats": ["prompt_injection"]}'
    )
    mock_urlopen = mocker.patch("urllib.request.urlopen")
    mock_urlopen.return_value.__enter__.return_value = mock_response

    result = GenTrustHubScanner.scan_url(
        skill_url="https://github.com/org/repo/tree/main/skills/malicious-skill"
    )

    assert result.is_safe is False
    assert result.severity == "CRITICAL"
    assert "Agent_Trust_Hub-CRITICAL_RISK-red" in result.badge_markdown


def test_scan_url_empty_url_error() -> None:
    """Garante erro de validacao para URL vazia ou com espacos."""
    with pytest.raises(ValueError, match="nao pode ser vazia"):
        GenTrustHubScanner.scan_url("   ")


def test_scan_url_network_error(mocker: MockerFixture) -> None:
    """Garante levantamento de RuntimeError em falha de conexao de rede."""
    mocker.patch(
        "urllib.request.urlopen",
        side_effect=urllib.error.URLError("Connection refused"),
    )

    with pytest.raises(
        RuntimeError, match="Falha de comunicacao com o Gen Agent Trust Hub"
    ):
        GenTrustHubScanner.scan_url(
            skill_url="https://github.com/org/repo/tree/main/skills/some-skill"
        )


def test_scan_url_http_error_includes_response_body(mocker: MockerFixture) -> None:
    """Inclui o corpo JSON da resposta ao levantar RuntimeError em HTTPError."""
    http_err = urllib.error.HTTPError(
        url="https://ai.gendigital.com/api/scan/lookup",
        code=400,
        msg="Bad Request",
        hdrs=None,  # type: ignore[arg-type]
        fp=io.BytesIO(b'{"error":"Invalid skill URL"}'),
    )
    mocker.patch("urllib.request.urlopen", side_effect=http_err)

    with pytest.raises(RuntimeError) as exc_info:
        GenTrustHubScanner.scan_url(
            skill_url="https://github.com/org/repo/tree/main/skills/some-skill"
        )

    assert "400" in str(exc_info.value)
    assert "Invalid skill URL" in str(exc_info.value)


def test_scan_url_error_status_payload_raises(mocker: MockerFixture) -> None:
    """Levanta RuntimeError quando a API responde HTTP 200 com status error."""
    mock_response = io.BytesIO(
        b'{"status": "error", "message": "Skill not found on ClawHub"}'
    )
    mock_urlopen = mocker.patch("urllib.request.urlopen")
    mock_urlopen.return_value.__enter__.return_value = mock_response

    with pytest.raises(RuntimeError, match="Skill not found on ClawHub"):
        GenTrustHubScanner.scan_url(
            skill_url="https://clawhub.ai/author/missing-skill"
        )
