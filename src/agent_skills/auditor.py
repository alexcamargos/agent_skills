"""Orquestrador de auditoria de skills e gerenciador de selos em README."""

import re
from enum import Enum
from pathlib import Path

from pydantic import BaseModel

from agent_skills.gen_scanner import GenScanResult, GenTrustHubScanner
from agent_skills.security_auditor import (
    LocalAuditResult,
    LocalSecurityAuditor,
)
from agent_skills.validator import validate_skill_directory


class AuditMode(str, Enum):
    """Modos disponiveis de execucao da auditoria."""

    LOCAL = "local"
    REMOTE = "remote"
    BOTH = "both"


class UnifiedAuditReport(BaseModel):
    """Relatorio consolidado de auditoria de uma skill.

    Attributes:
        skill_name: Identificador unico da skill auditada.
        mode: Modo de auditoria executado (local, remote ou both).
        severity: Classificacao final de severidade atribuida a skill.
        is_safe: Booleano indicando aprovacao nos criterios de seguranca.
        badge_markdown: Marcacao Markdown do selo oficial emitido.
        local_result: Dados detalhados da auditoria local, se executada.
        remote_result: Dados retornados pela API remota, se executada.
        readme_updated: Indica se o arquivo README.md da skill foi atualizado.
    """

    skill_name: str
    mode: AuditMode
    severity: str
    is_safe: bool
    badge_markdown: str
    local_result: LocalAuditResult | None = None
    remote_result: GenScanResult | None = None
    readme_updated: bool = False


BADGE_START_TAG = "<!-- AGENT_TRUST_HUB_BADGE_START -->"
BADGE_END_TAG = "<!-- AGENT_TRUST_HUB_BADGE_END -->"


def update_skill_readme_badge(skill_dir: Path, badge_markdown: str) -> Path:
    """Insere ou atualiza o bloco delimitado de selo no README.md da skill.

    Caso o arquivo README.md nao exista na pasta da skill, cria um arquivo
    padronizado utilizando os metadados do SKILL.md.

    Args:
        skill_dir: Diretorio individual da skill.
        badge_markdown: Marcacao Markdown contendo o badge oficial.

    Returns:
        Caminho fisico do arquivo README.md modificado ou criado.

    Raises:
        NotADirectoryError: Se o caminho informado nao for um diretorio.
        FileNotFoundError: Se a pasta nao contiver o arquivo SKILL.md.
    """
    if not skill_dir.is_dir():
        raise NotADirectoryError(f"Caminho nao e um diretorio: {skill_dir}")

    readme_file = skill_dir / "README.md"
    badge_block = f"{BADGE_START_TAG}\n{badge_markdown}\n{BADGE_END_TAG}"

    if not readme_file.exists():
        metadata = validate_skill_directory(skill_dir)
        title = metadata.name.replace("-", " ").replace("_", " ").title()
        new_content = (
            f"# {title}\n\n"
            f"{badge_block}\n\n"
            f"{metadata.description}\n\n"
            "---\n\n"
            "## 📋 Especificação e Uso\n\n"
            "Esta skill possui instruções operacionais detalhadas no arquivo "
            "[`SKILL.md`](./SKILL.md).\n"
        )
        readme_file.write_text(new_content, encoding="utf-8")
        return readme_file

    current_text = readme_file.read_text(encoding="utf-8")
    delimiter_pattern = re.compile(
        rf"{re.escape(BADGE_START_TAG)}.*?{re.escape(BADGE_END_TAG)}",
        re.DOTALL,
    )

    if delimiter_pattern.search(current_text):
        updated_text = delimiter_pattern.sub(badge_block, current_text)
    else:
        heading_match = re.search(r"^(#\s+[^\r\n]+)", current_text, re.MULTILINE)
        if heading_match:
            heading_end = heading_match.end()
            updated_text = (
                current_text[:heading_end]
                + f"\n\n{badge_block}"
                + current_text[heading_end:]
            )
        else:
            updated_text = f"{badge_block}\n\n{current_text}"

    readme_file.write_text(updated_text, encoding="utf-8")
    return readme_file


def audit_skill(
    skill_dir: Path,
    mode: AuditMode = AuditMode.BOTH,
    repo_url: str | None = None,
    branch: str = "main",
    update_readme: bool = True,
) -> UnifiedAuditReport:
    """Executa a auditoria em uma skill nos modos local, remoto ou ambos.

    Args:
        skill_dir: Diretorio da skill a ser auditada.
        mode: Modo de execucao (local, remote ou both).
        repo_url: URL base do repositorio remoto (necessaria para modo remoto).
        branch: Nome da branch remota do repositorio (padrao: 'main').
        update_readme: Se True, atualiza o selo no README.md da skill.

    Returns:
        Instancia de UnifiedAuditReport com o veredito unificado.

    Raises:
        ValueError: Se o modo remoto for solicitado sem fornecer repo_url.
    """
    skill_name = skill_dir.name
    local_res: LocalAuditResult | None = None
    remote_res: GenScanResult | None = None

    if mode in (AuditMode.LOCAL, AuditMode.BOTH):
        local_res = LocalSecurityAuditor.audit_skill(skill_dir)

    if mode in (AuditMode.REMOTE, AuditMode.BOTH):
        if not repo_url and mode == AuditMode.REMOTE:
            raise ValueError(
                "O modo 'remote' exige que uma 'repo_url' valida seja fornecida."
            )

        if repo_url:
            clean_repo = repo_url.rstrip("/")
            remote_skill_url = f"{clean_repo}/tree/{branch}/skills/{skill_name}"
            remote_res = GenTrustHubScanner.scan_url(skill_url=remote_skill_url)

    if local_res and remote_res:
        is_safe = local_res.is_safe and remote_res.is_safe
        if not is_safe:
            final_severity = (
                local_res.severity.value
                if not local_res.is_safe
                else remote_res.severity
            )
        else:
            final_severity = "SAFE"
        badge_md = GenTrustHubScanner.generate_badge_markdown(final_severity)
    elif local_res:
        is_safe = local_res.is_safe
        final_severity = local_res.severity.value
        badge_md = GenTrustHubScanner.generate_badge_markdown(final_severity)
    elif remote_res:
        is_safe = remote_res.is_safe
        final_severity = remote_res.severity
        badge_md = remote_res.badge_markdown
    else:
        is_safe = True
        final_severity = "SAFE"
        badge_md = GenTrustHubScanner.generate_badge_markdown("SAFE")

    readme_updated = False
    if update_readme:
        update_skill_readme_badge(skill_dir, badge_md)
        readme_updated = True

    return UnifiedAuditReport(
        skill_name=skill_name,
        mode=mode,
        severity=final_severity,
        is_safe=is_safe,
        badge_markdown=badge_md,
        local_result=local_res,
        remote_result=remote_res,
        readme_updated=readme_updated,
    )
