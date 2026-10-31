"""Interface de linha de comando para auditoria e gestao de skills."""

import argparse
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from agent_skills.auditor import AuditMode, audit_skill
from agent_skills.validator import validate_skills_directory


def build_parser() -> argparse.ArgumentParser:
    """Cria e configura o analisador de argumentos da CLI.

    Returns:
        Instancia de ArgumentParser configurada com comandos e opcoes.
    """
    parser = argparse.ArgumentParser(
        prog="agent-skills",
        description="Auditoria de seguranca e conformidade de skills de IA.",
    )

    parser.add_argument(
        "--skill",
        type=str,
        default=None,
        help="Nome de uma skill especifica a ser auditada.",
    )
    parser.add_argument(
        "--mode",
        type=str,
        choices=["local", "remote", "both"],
        default="local",
        help="Modo de auditoria: local (estatico), remote (API Gen) ou both.",
    )
    parser.add_argument(
        "--repo-url",
        type=str,
        default=None,
        help="URL base do repositorio remoto no GitHub para o modo remoto.",
    )
    parser.add_argument(
        "--branch",
        type=str,
        default="main",
        help="Nome da branch para construcao da URL remota da skill.",
    )
    parser.add_argument(
        "--no-readme-update",
        action="store_true",
        help="Desabilita a criacao/atualizacao automatica de badge no README.",
    )
    parser.add_argument(
        "--skills-dir",
        type=str,
        default="skills",
        help="Caminho relativo ou absoluto da pasta raiz de skills.",
    )

    return parser


def run_audit(args: argparse.Namespace) -> int:
    """Executa a auditoria nas skills conforme os argumentos fornecidos.

    Args:
        args: Argumentos parseados da linha de comando.

    Returns:
        Codigo de saida: 0 se todas as skills forem seguras, 1 se houver risco.
    """
    console = Console()
    skills_root = Path(args.skills_dir).resolve()

    if not skills_root.exists():
        console.print(f"[bold red]Erro:[/bold red] Pasta nao encontrada: {skills_root}")
        return 1

    mode = AuditMode(args.mode)
    update_readme = not args.no_readme_update

    skills_to_audit: list[Path] = []
    if args.skill:
        target_dir = skills_root / args.skill
        if not target_dir.is_dir():
            console.print(
                f"[bold red]Erro:[/bold red] Skill '{args.skill}' nao encontrada "
                f"em {skills_root}."
            )
            return 1
        skills_to_audit.append(target_dir)
    else:
        try:
            valid_map = validate_skills_directory(skills_root)
        except Exception as err:
            console.print(f"[bold red]Erro de estrutura:[/bold red] {err}")
            return 1

        for name in valid_map:
            skills_to_audit.append(skills_root / name)

    table = Table(title="Agent Trust Hub - Relatório de Auditoria de Skills")
    table.add_column("Skill", style="cyan", no_wrap=True)
    table.add_column("Modo", style="magenta")
    table.add_column("Severidade", style="bold")
    table.add_column("Status", style="bold")
    table.add_column("README", style="green")

    has_failures = False

    for s_dir in skills_to_audit:
        try:
            report = audit_skill(
                skill_dir=s_dir,
                mode=mode,
                repo_url=args.repo_url,
                branch=args.branch,
                update_readme=update_readme,
            )
        except Exception as err:
            console.print(
                f"[bold red]Erro ao auditar {s_dir.name}:[/bold red] {err}"
            )
            return 1

        status_str = (
            "[green]APROVADA[/green]"
            if report.is_safe
            else "[red]REPROVADA[/red]"
        )
        sev_color = "green" if report.is_safe else "red"
        readme_status = "Atualizado" if report.readme_updated else "Ignorado"

        table.add_row(
            report.skill_name,
            report.mode.value,
            f"[{sev_color}]{report.severity}[/{sev_color}]",
            status_str,
            readme_status,
        )

        if not report.is_safe:
            has_failures = True

    console.print(table)

    if has_failures:
        console.print(
            "\n[bold red]Falha na auditoria:[/bold red] Foram detectadas "
            "vulnerabilidades ou riscos criticos em uma ou mais skills."
        )
        return 1

    console.print(
        "\n[bold green]Sucesso:[/bold green] Todas as skills auditadas foram "
        "aprovadas e os selos foram atualizados nos respectivos READMEs."
    )
    return 0


def main() -> None:
    """Ponto de entrada da CLI."""
    parser = build_parser()
    args = parser.parse_args()
    sys.exit(run_audit(args))


if __name__ == "__main__":
    main()
