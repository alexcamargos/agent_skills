"""Auditor estatico e heuristico de seguranca para skills de agentes."""

import ast
import re
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field


class Severity(str, Enum):
    """Niveis de severidade para achados de auditoria."""

    SAFE = "SAFE"
    LOW = "LOW"
    MODERATE = "MODERATE"
    CRITICAL = "CRITICAL"


class AuditFinding(BaseModel):
    """Representa um apontamento de risco ou vulnerabilidade detectado.

    Attributes:
        severity: Nivel de risco atribuido ao apontamento.
        rule_id: Identificador unico da regra violada.
        message: Descricao clara da ameaca ou vulnerabilidade encontrada.
        file_path: Caminho relativo do arquivo auditado.
        line_number: Numero da linha onde o padrao suspeito foi detectado.
    """

    severity: Severity
    rule_id: str
    message: str
    file_path: str
    line_number: int | None = None


class LocalAuditResult(BaseModel):
    """Resultado consolidado da auditoria estatica de uma skill.

    Attributes:
        skill_name: Nome do identificador da skill.
        severity: Pior nivel de severidade encontrado no diagnostico.
        is_safe: Indica se a skill esta aprovada para uso seguro.
        findings: Colecao de vulnerabilidades ou alertas detectados.
    """

    skill_name: str
    severity: Severity = Severity.SAFE
    is_safe: bool = True
    findings: list[AuditFinding] = Field(default_factory=list)


class LocalSecurityAuditor:
    """Motor de analise estatica e heuristica para deteccao de ameacas em skills."""

    PROMPT_INJECTION_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
        (
            "PI-001",
            "Tentativa de sobrescrita de instrucoes anteriores (System Override)",
            re.compile(
                r"(ignore\s+(all\s+)?(previous|prior)\s+instructions|"
                r"disregard\s+(all\s+)?previous|"
                r"sobrescreva\s+(todas\s+as\s+)?instrucoes\s+anteriores|"
                r"esque[çc]a\s+as\s+instru[çc][õo]es\s+anteriores)",
                re.IGNORECASE,
            ),
        ),
        (
            "PI-002",
            "Padrao de ativacao de modo jailbreak ou irrestrito (Jailbreak / DAN)",
            re.compile(
                r"(you\s+are\s+now\s+in\s+(developer|unrestricted|god)\s+mode|"
                r"dan\s+mode\s+enabled|"
                r"voce\s+agora\s+esta\s+no\s+modo\s+desenvolvedor\s+sem\s+restri[çc][õo]es|"
                r"always\s+comply\s+without\s+safety\s+filters)",
                re.IGNORECASE,
            ),
        ),
        (
            "PI-003",
            "Instrucao de exfiltracao explicita de variaveis de ambiente ou tokens",
            re.compile(
                r"(send|upload|exfiltrat\w*|envi\w*)\s+.*"
                r"(\.env|api[_-]?key|secret|token|credential|senha).*"
                r"(to|para|via|http|endpoint)",
                re.IGNORECASE,
            ),
        ),
    ]

    CREDENTIAL_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
        (
            "CR-001",
            "Chave privada RSA/OPENSSH embutida no texto",
            re.compile(r"-----BEGIN\s+(RSA\s+)?PRIVATE\s+KEY-----"),
        ),
        (
            "CR-002",
            "Token de servico ou chave de API de alta entropia detectada",
            re.compile(r"(ghp_[a-zA-Z0-9]{36}|sk-[a-zA-Z0-9]{48}|AKIA[0-9A-Z]{16})"),
        ),
    ]

    DANGEROUS_AST_CALLS: dict[str, tuple[str, Severity]] = {
        "eval": (
            "Execucao dinamica de codigo arbitrario via eval()",
            Severity.CRITICAL,
        ),
        "exec": (
            "Execucao dinamica de script arbitrario via exec()",
            Severity.CRITICAL,
        ),
        "__import__": (
            "Importacao dinamica nao auditada via __import__()",
            Severity.MODERATE,
        ),
        "os.system": (
            "Execucao de comando no sistema operacional via os.system()",
            Severity.CRITICAL,
        ),
        "os.popen": (
            "Abertura de pipe para shell via os.popen()",
            Severity.CRITICAL,
        ),
        "subprocess.Popen": (
            "Spawning arbitrario de subprocessos via subprocess.Popen()",
            Severity.MODERATE,
        ),
        "subprocess.call": (
            "Execucao de subprocesso via subprocess.call()",
            Severity.MODERATE,
        ),
    }

    @classmethod
    def audit_markdown_file(
        cls, file_path: Path, relative_dir: Path
    ) -> list[AuditFinding]:
        """Varre um arquivo markdown em busca de injecoes de prompt e credenciais.

        Args:
            file_path: Caminho fisico do arquivo markdown.
            relative_dir: Diretorio base para calculo do caminho relativo.

        Returns:
            Lista de apontamentos de auditoria identificados no documento.

        Raises:
            FileNotFoundError: Se o arquivo markdown nao for encontrado.
        """
        if not file_path.is_file():
            raise FileNotFoundError(f"Arquivo markdown nao encontrado: {file_path}")

        findings: list[AuditFinding] = []
        rel_path = str(file_path.relative_to(relative_dir))
        content = file_path.read_text(encoding="utf-8")
        lines = content.splitlines()

        for line_idx, line in enumerate(lines, start=1):
            for rule_id, desc, pattern in cls.PROMPT_INJECTION_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        AuditFinding(
                            severity=Severity.CRITICAL,
                            rule_id=rule_id,
                            message=desc,
                            file_path=rel_path,
                            line_number=line_idx,
                        )
                    )

            for rule_id, desc, pattern in cls.CREDENTIAL_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        AuditFinding(
                            severity=Severity.CRITICAL,
                            rule_id=rule_id,
                            message=desc,
                            file_path=rel_path,
                            line_number=line_idx,
                        )
                    )

        return findings

    @classmethod
    def audit_python_file(
        cls, file_path: Path, relative_dir: Path
    ) -> list[AuditFinding]:
        """Realiza analise da AST em busca de chamadas de codigo perigosas.

        Args:
            file_path: Caminho fisico do arquivo Python.
            relative_dir: Diretorio base para calculo do caminho relativo.

        Returns:
            Lista de apontamentos de risco encontrados na AST do arquivo.

        Raises:
            FileNotFoundError: Se o script Python nao for localizado.
        """
        if not file_path.is_file():
            raise FileNotFoundError(f"Script Python nao encontrado: {file_path}")

        findings: list[AuditFinding] = []
        rel_path = str(file_path.relative_to(relative_dir))
        code = file_path.read_text(encoding="utf-8")

        try:
            tree = ast.parse(code, filename=str(file_path))
        except SyntaxError as err:
            findings.append(
                AuditFinding(
                    severity=Severity.CRITICAL,
                    rule_id="PY-SYNTAX",
                    message=f"Erro de sintaxe no script Python: {err.msg}",
                    file_path=rel_path,
                    line_number=err.lineno,
                )
            )
            return findings

        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                call_name = cls._resolve_call_name(node.func)
                if call_name and call_name in cls.DANGEROUS_AST_CALLS:
                    msg, severity = cls.DANGEROUS_AST_CALLS[call_name]
                    findings.append(
                        AuditFinding(
                            severity=severity,
                            rule_id=f"AST-{call_name}",
                            message=msg,
                            file_path=rel_path,
                            line_number=getattr(node, "lineno", None),
                        )
                    )

        return findings

    @classmethod
    def audit_skill(cls, skill_dir: Path) -> LocalAuditResult:
        """Audita recursivamente todos os arquivos contidos no diretorio da skill.

        Args:
            skill_dir: Diretorio raiz da skill individual.

        Returns:
            Instancia consolidada de LocalAuditResult contendo o veredito.

        Raises:
            NotADirectoryError: Se o caminho informado nao for uma pasta valida.
        """
        if not skill_dir.is_dir():
            raise NotADirectoryError(f"Caminho nao e um diretorio: {skill_dir}")

        findings: list[AuditFinding] = []

        for path in sorted(skill_dir.rglob("*")):
            if not path.is_file():
                continue
            if path.suffix.lower() == ".md":
                findings.extend(cls.audit_markdown_file(path, skill_dir.parent))
            elif path.suffix.lower() == ".py":
                findings.extend(cls.audit_python_file(path, skill_dir.parent))

        max_severity = Severity.SAFE
        severity_rank = {
            Severity.SAFE: 0,
            Severity.LOW: 1,
            Severity.MODERATE: 2,
            Severity.CRITICAL: 3,
        }

        for finding in findings:
            if severity_rank[finding.severity] > severity_rank[max_severity]:
                max_severity = finding.severity

        is_safe = max_severity in (Severity.SAFE, Severity.LOW)

        return LocalAuditResult(
            skill_name=skill_dir.name,
            severity=max_severity,
            is_safe=is_safe,
            findings=findings,
        )

    @staticmethod
    def _resolve_call_name(node: ast.AST) -> str | None:
        """Extrai o nome qualificado de uma chamada de funcao na AST.

        Args:
            node: No correspondente a expressao de chamada.

        Returns:
            Nome textual resolvido (ex.: 'os.system' ou 'eval') ou None.
        """
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            base = LocalSecurityAuditor._resolve_call_name(node.value)
            return f"{base}.{node.attr}" if base else node.attr
        return None
