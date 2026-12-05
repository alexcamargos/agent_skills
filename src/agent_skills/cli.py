"""Interface de linha de comando para validacao e auditoria do Agent Skills."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import ValidationError
from rich.console import Console
from rich.table import Table

from agent_skills.auditor import AuditMode, audit_skill
from agent_skills.validator import (
    validate_skill_directory,
    validate_skill_evals,
    validate_skills_directory,
)


def build_parser() -> argparse.ArgumentParser:
    """Cria e configura o analisador de argumentos da CLI.

    Returns:
        Instancia de ArgumentParser configurada com os subcomandos
        ``audit`` e ``validate``.
    """
    parser = argparse.ArgumentParser(
        prog="agent-skills",
        description=(
            "CLI do Agent Skills para validacao de contrato e auditoria "
            "de seguranca das skills."
        ),
    )

    subparsers = parser.add_subparsers(
        dest="command",
        title="subcomandos",
        required=True,
    )

    audit_parser = subparsers.add_parser(
        "audit",
        help="Executa auditoria de seguranca local e/ou remota e atualiza selos.",
        description=(
            "Audita seguranca estatica (local) e/ou via Gen Agent Trust Hub "
            "(remota) e atualiza os selos nos READMEs das skills."
        ),
    )
    audit_parser.add_argument(
        "--skill",
        type=str,
        default=None,
        help="Nome de uma skill especifica a ser auditada.",
    )
    audit_parser.add_argument(
        "--mode",
        type=str,
        choices=["local", "remote", "both"],
        default="local",
        help=(
            "Modo de auditoria: local (estatico), remote (Gen Agent Trust Hub) "
            "ou both."
        ),
    )
    audit_parser.add_argument(
        "--repo-url",
        type=str,
        default=None,
        help="URL base do repositorio remoto no GitHub para o modo remoto.",
    )
    audit_parser.add_argument(
        "--branch",
        type=str,
        default="main",
        help="Nome da branch para construcao da URL remota da skill.",
    )
    audit_parser.add_argument(
        "--no-readme-update",
        action="store_true",
        help="Desabilita a criacao/atualizacao automatica de badge no README.",
    )
    audit_parser.add_argument(
        "--skills-dir",
        type=str,
        default="skills",
        help="Caminho relativo ou absoluto da pasta raiz de skills.",
    )

    validate_parser = subparsers.add_parser(
        "validate",
        help="Valida topologia plana, contrato de SKILL.md e evals.json.",
        description=(
            "Valida a conformidade estrutural de SKILL.md, portabilidade de "
            "caminhos e cobertura de evals.json nas skills."
        ),
    )
    validate_parser.add_argument(
        "--skill",
        type=str,
        default=None,
        help="Nome de uma skill especifica a ser validada.",
    )
    validate_parser.add_argument(
        "--skills-dir",
        type=str,
        default="skills",
        help="Caminho relativo ou absoluto da pasta raiz de skills.",
    )

    return parser


def run_validate(args: argparse.Namespace) -> int:
    """Valida a conformidade estrutural e os evals das skills solicitadas.

    Args:
        args: Argumentos parseados do subcomando ``validate``.

    Returns:
        Codigo de saida: 0 se todas as skills estiverem conformes, 1 caso contrario.
    """
    console = Console()
    skills_root = Path(args.skills_dir).resolve()

    if not skills_root.exists():
        console.print(f"[bold red]Erro:[/bold red] Pasta nao encontrada: {skills_root}")
        return 1

    skill_dirs: list[Path] = []
    if args.skill:
        target_dir = skills_root / args.skill
        if not target_dir.is_dir():
            console.print(
                f"[bold red]Erro:[/bold red] Skill '{args.skill}' nao encontrada "
                f"em {skills_root}."
            )
            return 1
        skill_dirs.append(target_dir)
    else:
        for item in sorted(skills_root.iterdir()):
            if item.is_dir() and not item.name.startswith((".", "_")):
                skill_dirs.append(item)

    table = Table(title="Agent Skills - Validacao de Contrato")
    table.add_column("Skill", style="cyan", no_wrap=True)
    table.add_column("SKILL.md", style="bold")
    table.add_column("evals.json", style="bold")
    table.add_column("Detalhes")

    has_failures = False

    for skill_dir in skill_dirs:
        skill_ok = True
        evals_ok = True
        details: list[str] = []

        try:
            validate_skill_directory(skill_dir)
        except (
            FileNotFoundError,
            NotADirectoryError,
            ValueError,
            ValidationError,
            OSError,
        ) as err:
            skill_ok = False
            details.append(str(err))

        try:
            suite = validate_skill_evals(skill_dir)
            if skill_ok:
                details.append(f"{len(suite.cases)} casos validos")
        except (
            FileNotFoundError,
            ValueError,
            ValidationError,
            OSError,
        ) as err:
            evals_ok = False
            details.append(str(err))

        if not (skill_ok and evals_ok):
            has_failures = True

        table.add_row(
            skill_dir.name,
            "[green]OK[/green]" if skill_ok else "[red]ERRO[/red]",
            "[green]OK[/green]" if evals_ok else "[red]ERRO[/red]",
            "; ".join(details),
        )

    console.print(table)

    if has_failures:
        console.print(
            "\n[bold red]Falha na validacao:[/bold red] Uma ou mais skills "
            "violaram o contrato estrutural ou de avaliacao."
        )
        return 1

    console.print(
        "\n[bold green]Sucesso:[/bold green] Todas as skills validadas estao "
        "conformes com o contrato do Agent Skills."
    )
    return 0


def run_audit(args: argparse.Namespace) -> int:
    """Executa a auditoria nas skills conforme os argumentos fornecidos.

    Args:
        args: Argumentos parseados do subcomando ``audit``.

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
        except (
            FileNotFoundError,
            NotADirectoryError,
            ValueError,
            ValidationError,
            OSError,
        ) as err:
            console.print(f"[bold red]Erro de estrutura:[/bold red] {err}")
            return 1

        for name in valid_map:
            skills_to_audit.append(skills_root / name)

    table = Table(title="Agent Skills - Relatório de Auditoria")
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
        except (
            FileNotFoundError,
            NotADirectoryError,
            ValueError,
            ValidationError,
            RuntimeError,
            OSError,
        ) as err:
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

    if update_readme:
        console.print(
            "\n[bold green]Sucesso:[/bold green] Todas as skills auditadas foram "
            "aprovadas e os selos foram atualizados nos respectivos READMEs."
        )
    else:
        console.print(
            "\n[bold green]Sucesso:[/bold green] Todas as skills auditadas foram "
            "aprovadas (atualizacao de README desabilitada)."
        )
    return 0


def main(argv: Sequence[str] | None = None) -> None:
    """Ponto de entrada da CLI do Agent Skills.

    Args:
        argv: Lista opcional de argumentos de linha de comando.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "validate":
        sys.exit(run_validate(args))
    sys.exit(run_audit(args))


if __name__ == "__main__":
    main()
