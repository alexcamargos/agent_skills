"""Integracao com a API de auditoria de skills do Gen Agent Trust Hub."""

import json
import urllib.error
import urllib.request
from typing import Any

from pydantic import BaseModel, Field


class GenScanResult(BaseModel):
    """Resultado da consulta a API de auditoria do Gen Agent Trust Hub.

    Attributes:
        skill_url: URL publica da skill enviada para analise.
        severity: Severidade retornada (ex.: SAFE, LOW, MODERATE, CRITICAL).
        is_safe: Indica se a avaliacao da Gen considerou a skill segura.
        details: Payload completo retornado pelo Gen Threat Labs.
        badge_markdown: Marcacao em Markdown do selo oficial de seguranca.
    """

    skill_url: str
    severity: str = Field(..., description="Classificacao de severidade do scan")
    is_safe: bool = Field(..., description="Veredito de seguranca do scan")
    details: dict[str, Any] = Field(default_factory=dict)
    badge_markdown: str = Field(..., description="Selo formatado em Markdown")


class GenTrustHubScanner:
    """Cliente para a API de varredura do Gen Digital Agent Trust Hub."""

    DEFAULT_ENDPOINT: str = "https://ai.gendigital.com/api/scan/lookup"

    @classmethod
    def generate_badge_markdown(cls, severity: str) -> str:
        """Gera o selo visual de seguranca no formato de badge Markdown.

        Args:
            severity: Grau de severidade retornado (SAFE, LOW, CRITICAL, etc.).

        Returns:
            String contendo a sintaxe de badge Markdown com link oficial.
        """
        sev_upper = severity.upper()
        if sev_upper in ("SAFE", "CLEAN"):
            color = "brightgreen"
            label = "SAFE"
        elif sev_upper in ("LOW", "LOW_RISK"):
            color = "yellowgreen"
            label = "LOW_RISK"
        elif sev_upper in ("MODERATE", "MEDIUM"):
            color = "orange"
            label = "MODERATE_RISK"
        else:
            color = "red"
            label = "CRITICAL_RISK"

        return (
            f"[![Agent Trust Hub: {label}]"
            f"(https://img.shields.io/badge/Agent_Trust_Hub-{label}-{color}?logo=shield)]"
            f"(https://ai.gendigital.com/skill-scanner)"
        )

    @classmethod
    def scan_url(
        cls,
        skill_url: str,
        endpoint: str | None = None,
        timeout: float = 15.0,
    ) -> GenScanResult:
        """Envia a URL da skill para a API remota de auditoria do Gen Trust Hub.

        Args:
            skill_url: URL remota acessivel da skill (GitHub ou ClawHub).
            endpoint: URL opcional para sobrepor o endpoint padrao da API.
            timeout: Tempo limite em segundos para a requisicao HTTP.

        Returns:
            Instancia de GenScanResult com o veredito e o selo gerado.

        Raises:
            ValueError: Se a URL da skill fornecida estiver vazia.
            RuntimeError: Se houver falha de conexao ou resposta HTTP invalida.
        """
        if not skill_url or not skill_url.strip():
            raise ValueError("A URL da skill nao pode ser vazia.")

        target_endpoint = endpoint or cls.DEFAULT_ENDPOINT
        payload = json.dumps({"skillUrl": skill_url.strip()}).encode("utf-8")

        req = urllib.request.Request(
            target_endpoint,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "User-Agent": "AgentSkills-Auditor/0.1.0",
                "Accept": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=timeout) as response:
                raw_body = response.read().decode("utf-8")
                data = json.loads(raw_body) if raw_body else {}
        except urllib.error.HTTPError as err:
            try:
                body = (
                    err.read().decode("utf-8", errors="replace").strip()
                    if err.fp is not None
                    else ""
                )
            except OSError:
                body = ""
            detail = f"{err} ({body})" if body else str(err)
            raise RuntimeError(
                f"Falha de comunicacao com o Gen Agent Trust Hub: {detail}"
            ) from err
        except (urllib.error.URLError, TimeoutError, OSError) as err:
            raise RuntimeError(
                f"Falha de comunicacao com o Gen Agent Trust Hub: {err}"
            ) from err
        except json.JSONDecodeError as err:
            raise RuntimeError(
                f"Resposta invalida recebida do Gen Agent Trust Hub: {err}"
            ) from err

        if str(data.get("status", "")).lower() == "error":
            message = data.get("message") or "Erro retornado pela API"
            raise RuntimeError(
                f"Gen Agent Trust Hub retornou erro para {skill_url}: {message}"
            )

        raw_severity = str(
            data.get("severity") or data.get("status") or "UNKNOWN"
        ).upper()

        is_safe = (
            data.get("isSafe")
            if "isSafe" in data
            else raw_severity in ("SAFE", "CLEAN", "LOW")
        )

        badge_md = cls.generate_badge_markdown(raw_severity)

        return GenScanResult(
            skill_url=skill_url,
            severity=raw_severity,
            is_safe=bool(is_safe),
            details=data,
            badge_markdown=badge_md,
        )
