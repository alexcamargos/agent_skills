# /// script
# requires-python = ">=3.10"
# dependencies = ["pydantic>=2.6.0"]
# ///
"""Gerador de relatórios analíticos formatados para a skill fact-check."""

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

try:
    from .models import FactCheckReport
except ImportError:
    from models import FactCheckReport  # type: ignore[no-redef]


def generate_markdown_report(report: FactCheckReport) -> str:
    """Renderiza um relatório estruturado em GitHub Flavored Markdown.

    Args:
        report: Instância preenchida do relatório de verificação factual.

    Returns:
        String formatada em markdown com sumário, alegações, ledger e ações.
    """
    summary = report.to_summary_dict()
    credibility = summary["credibility_score"]
    evidence_quality = summary["evidence_quality_score"]

    status_str = ", ".join(f"`{k}: {v}`" for k, v in summary["status_counts"].items())
    severity_str = (
        ", ".join(f"`{k}: {v}`" for k, v in summary["severity_counts"].items())
        if summary["severity_counts"]
        else "Nenhuma inconformidade grave"
    )

    lines: list[str] = [
        f"# Relatório de Auditoria e Checagem Factual: {report.title}",
        "",
        f"- **Data da Análise:** {report.analysis_date}",
        f"- **Modo Operacional:** {report.mode}",
        (
            "- **Pontuação de Credibilidade Factual do Conteúdo:** "
            f"`{credibility:.3f} / 1.000`"
        ),
        f"- **Qualidade das Fontes da Auditoria:** `{evidence_quality:.3f} / 1.000`",
        "",
        "---",
        "",
        "## 1. Sumário Executivo e Métricas",
        "",
        f"- **Total de Alegações Auditadas:** {summary['total_claims']}",
        f"- **Distribuição de Vereditos:** {status_str}",
        f"- **Distribuição por Gravidade (S1-S6):** {severity_str}",
        f"- **Sinais de Alerta (Red Flags):** {summary['red_flags_count']}",
        f"- **Ações de Auto-Fix Seguras:** {summary['auto_fixable_count']}",
        f"- **Decisões Mandatórias (Deal Breakers):** {summary['deal_breaker_count']}",
        "",
        "---",
        "",
        "## 2. Auditoria Detalhada de Alegações",
        "",
    ]

    for claim in report.claims:
        badge = f"**[{claim.status.value}]** (Confiança: `{claim.confidence.value}`)"
        sev_info = f" | Severidade: `{claim.severity.value}`" if claim.severity else ""
        db_alert = " | 🚨 **DEAL BREAKER**" if claim.is_deal_breaker else ""

        sources_repr = (
            ", ".join(f"`{sid}`" for sid in claim.source_ids)
            if claim.source_ids
            else "Nenhuma fonte primária identificada"
        )

        lines.extend(
            [
                f"### Alegação `{claim.id}`: {badge}{sev_info}{db_alert}",
                "",
                f"> *\"{claim.quote}\"*",
                "",
                f"- **Tipo de Alegação:** {claim.claim_type}",
                f"- **Fontes Relacionadas:** {sources_repr}",
                f"- **Diagnóstico Analítico:** {claim.explanation}",
            ]
        )

        if claim.proposed_fix:
            lines.append(f"- **Proposta de Correção:** {claim.proposed_fix}")

        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 3. Ledger de Evidências (Fontes Consultadas)",
            "",
            "| ID | Fonte | Nível (Tier) | Independência | Acesso | Contribuição |",
            "| :---: | :--- | :--- | :--- | :---: | :--- |",
        ]
    )

    for src in report.sources:
        link_str = f"[{src.name}]({src.url})" if src.url else src.name
        lines.append(
            f"| `{src.id}` | {link_str} | {src.tier.name} | "
            f"{src.independence} | {src.access_status} | {src.contribution} |"
        )

    lines.append("")

    if report.red_flags:
        lines.extend(
            [
                "---",
                "",
                "## 4. Mapeamento de Sinais de Alerta e Manipulação",
                "",
                "| Código | Categoria | Gravidade | Excerto Citado | Explicação |",
                "| :---: | :--- | :---: | :--- | :--- |",
            ]
        )
        for rf in report.red_flags:
            clean_passage = rf.passage.replace("\n", " ").strip()
            lines.append(
                f"| `{rf.code}` | {rf.category} | `{rf.severity.value}` | "
                f"*\"{clean_passage}\"* | {rf.explanation} |"
            )
        lines.append("")

    lines.extend(
        [
            "---",
            "",
            "## 5. Governança de Ações e Intervenções",
            "",
            "### 🛠️ Auto-Fixes Aplicados Diretamente (Sem Deslocamento de Opinião)",
            "",
        ]
    )

    auto_fixes = report.get_auto_fixable_items()
    if auto_fixes:
        for af in auto_fixes:
            lines.append(
                f"- [`{af.id}` - {af.severity.value if af.severity else ''}] "
                f"Trecho: *\"{af.quote}\"* -> Ajuste: {af.proposed_fix}"
            )
    else:
        lines.append("- Nenhum item qualificado para auto-fix nesta rodada.")

    lines.extend(
        [
            "",
            "### 🛑 Confirm Before Rewriting (Deal Breakers Mandatórios)",
            "",
        ]
    )

    deal_breakers = report.get_deal_breaker_items()
    if deal_breakers:
        for db in deal_breakers:
            lines.append(
                f"- **Alegação `{db.id}`:** A verificação factual colide com a "
                "premissa da conclusão do autor.\n"
                f"  - *Afirmação original:* \"{db.quote}\"\n"
                f"  - *Confronto factual:* {db.explanation}\n"
                "  - *Ação requerida:* Autor deve confirmar se reformula a "
                "tese ou explicita a divergência."
            )
    else:
        lines.append("- Nenhuma divergência estrutural (deal breaker) encontrada.")

    lines.append("")
    return "\n".join(lines)


def generate_json_report(report: FactCheckReport) -> str:
    """Serializa o relatório completo de verificação em formato JSON indentado.

    Args:
        report: Instância preenchida do relatório de verificação factual.

    Returns:
        Representação JSON serializada com indentação de 2 espaços.
    """
    return json.dumps(report.model_dump(), indent=2, ensure_ascii=False)


def _format_validation_error(err: ValidationError) -> str:
    """Resume falhas de validacao Pydantic com caminho de cada campo.

    Args:
        err: Excecao ValidationError capturada.

    Returns:
        Mensagem estruturada para stderr.
    """
    lines = ["Erro de validacao em FactCheckReport:"]
    for item in err.errors():
        loc = ".".join(str(part) for part in item.get("loc", ())) or "raiz"
        lines.append(f"- Campo '{loc}': {item.get('msg', 'valor invalido')}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Cria o parser CLI para validacao e renderizacao de relatorios fact-check.

    Returns:
        Instancia configurada de ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        prog="fact_check_report",
        description=(
            "Valida um JSON de verificacao factual (FactCheckReport), calcula "
            "credibilidade ponderada e renderiza Markdown ou JSON."
        ),
    )
    parser.add_argument(
        "--schema",
        action="store_true",
        help="Imprime o JSON Schema de FactCheckReport e encerra.",
    )
    parser.add_argument(
        "--input",
        dest="input_file",
        default=None,
        help="Arquivo JSON de entrada ou '-' para ler da entrada padrao.",
    )
    parser.add_argument(
        "--format",
        dest="output_format",
        choices=["markdown", "json"],
        default="markdown",
        help="Formato da saida renderizada (padrao: markdown).",
    )
    parser.add_argument(
        "--output",
        dest="output_file",
        default=None,
        help="Caminho opcional de saida; quando omitido imprime no stdout.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada CLI do gerador de relatorios fact-check.

    Args:
        argv: Lista opcional de argumentos (usa sys.argv[1:] se omitida).

    Returns:
        Codigo de saida: 0 em sucesso, 2 em erro de entrada ou validacao.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.schema:
        print(
            json.dumps(
                FactCheckReport.model_json_schema(),
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0

    if not args.input_file:
        print(
            "Erro: informe --input <arquivo.json|-> ou use --schema.",
            file=sys.stderr,
        )
        return 2

    try:
        raw_text = (
            sys.stdin.read()
            if args.input_file == "-"
            else Path(args.input_file).read_text(encoding="utf-8")
        )
        payload = json.loads(raw_text)
        report = FactCheckReport.model_validate(payload)
    except ValidationError as err:
        print(_format_validation_error(err), file=sys.stderr)
        return 2
    except (OSError, json.JSONDecodeError, ValueError) as err:
        print(f"Erro ao carregar entrada '{args.input_file}': {err}", file=sys.stderr)
        return 2

    rendered = (
        generate_markdown_report(report)
        if args.output_format == "markdown"
        else generate_json_report(report)
    )

    if args.output_file:
        try:
            out_path = Path(args.output_file)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(rendered, encoding="utf-8")
        except OSError as err:
            print(
                f"Erro ao gravar saida '{args.output_file}': {err}",
                file=sys.stderr,
            )
            return 2
    else:
        print(rendered)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
