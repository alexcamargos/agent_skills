# /// script
# requires-python = ">=3.10"
# dependencies = ["pydantic>=2.6.0"]
# ///
"""Gerador de relatórios executivos em Markdown e JSON para a skill analítica."""

import argparse
import json
import sys
from pathlib import Path

from pydantic import ValidationError

try:
    from .models import (
        AnalyticalReport,
        MetricNode,
    )
except ImportError:
    from models import (  # type: ignore[no-redef]
        AnalyticalReport,
        MetricNode,
    )


def _render_metric_row(node: MetricNode, depth: int = 0) -> list[str]:
    """Renderiza recursivamente uma linha de tabela para um nó de métrica.

    Args:
        node: O nó de métrica a ser convertido.
        depth: Nível de profundidade na árvore (0 para raiz).

    Returns:
        Lista de linhas de texto formatadas como colunas da tabela Markdown.
    """
    indent = "&nbsp;&nbsp;" * depth
    prefix = "↳ " if depth > 0 else ""
    if depth == 0:
        name_display = f"{indent}{prefix}**{node.name}**"
    else:
        name_display = f"{indent}{prefix}{node.name}"

    current_str = f"{node.current_value:,.2f} {node.unit}".strip()
    previous_str = (
        f"{node.previous_value:,.2f} {node.unit}".strip()
        if node.previous_value is not None
        else "-"
    )

    delta_pct = node.delta_percent()
    if delta_pct is not None:
        sign = "+" if delta_pct > 0 else ""
        delta_str = f"{sign}{delta_pct:.2f}%"
    else:
        delta_str = "-"

    lever_str = "Sim (Alavanca)" if node.is_lever else "Composição"

    row = (
        f"| `{node.id}` | {name_display} | {current_str} | {previous_str} "
        f"| {delta_str} | {lever_str} |"
    )
    rows = [row]

    for child in node.children:
        rows.extend(_render_metric_row(child, depth=depth + 1))

    return rows


def generate_markdown_report(report: AnalyticalReport) -> str:
    """Gera um parecer executivo estruturado segundo o Princípio da Pirâmide.

    Apresenta enquadramento SCQA, decomposição da árvore de métricas, matriz
    ACH de hipóteses concorrentes, auditoria de vieses amostrais e plano de ação.

    Args:
        report: Instância de AnalyticalReport contendo a análise compilada.

    Returns:
        String formatada em GitHub Flavored Markdown pronta para publicação.
    """
    lines: list[str] = []

    # 1. Cabeçalho Executivo
    lines.append(f"# Parecer Analítico: {report.title}")
    lines.append(
        f"**Data da Análise:** `{report.analysis_date}` | "
        "**Metodologia:** MECE / ACH / Pearl"
    )
    lines.append("")

    # 2. Enquadramento Estruturado SCQA
    lines.append("## 🧭 1. Enquadramento do Problema (SCQA)")
    lines.append(f"- **Situação (Situation):** {report.framing.situation}")
    lines.append(f"- **Complicação (Complication):** {report.framing.complication}")
    lines.append(
        f"- **Pergunta Central (Core Question):** {report.framing.core_question}"
    )
    lines.append(
        "- **Tese Central / Resposta (Governing Answer):** "
        f"{report.framing.governing_answer}"
    )
    lines.append("")

    # 3. Sumário Executivo / Hipótese Vencedora
    winning_hyp = report.get_winning_hypothesis()
    lines.append("## 🎯 2. Diagnóstico Central (Governing Thought)")
    if winning_hyp:
        lines.append(
            f"> **Hipótese Prevalecente:** `{winning_hyp.id}` - "
            f"**{winning_hyp.title}**"
        )
        lines.append(
            f"> **Status:** `{winning_hyp.status.value}` | "
            f"**Inconsistências:** {winning_hyp.inconsistencies_count}"
        )
        rationale_text = winning_hyp.rationale or winning_hyp.description
        lines.append(f">\n> {rationale_text}")
    elif report.hypotheses:
        lines.append(
            "> *Nenhuma hipótese prevalecente: todas as hipóteses avaliadas "
            "foram refutadas ou possuem dados insuficientes.*"
        )
    else:
        lines.append("> *Nenhuma hipótese formal cadastrada para a decisão.*")
    lines.append("")

    # 4. Decomposição MECE de Métricas
    if report.primary_metric_tree:
        lines.append("## 🌳 3. Decomposição da Árvore de Métricas (MECE)")
        lines.append(
            "| ID | Métrica / Driver | Valor Atual | Valor Anterior | "
            "Delta (%) | Tipo |"
        )
        lines.append("| :--- | :--- | :---: | :---: | :---: | :--- |")
        lines.extend(_render_metric_row(report.primary_metric_tree))
        lines.append("")

    # 5. Matriz ACH de Hipóteses Concorrentes
    if report.hypotheses:
        lines.append("## ⚖️ 4. Matriz de Hipóteses Concorrentes (ACH)")
        lines.append(
            "| ID | Hipótese | Status | Consistências (C) | "
            "Inconsistências (I) | Racional do Veredito |"
        )
        lines.append("| :---: | :--- | :---: | :---: | :---: | :--- |")
        for hyp in report.hypotheses:
            status_badge = f"`{hyp.status.value}`"
            lines.append(
                f"| `{hyp.id}` | **{hyp.title}** | {status_badge} | "
                f"{hyp.consistencies_count} | {hyp.inconsistencies_count} | "
                f"{hyp.rationale} |"
            )
        lines.append("")

    if report.evidence_ledger:
        lines.append("### Ledger de Evidências (ACH)")
        lines.append(
            "| ID | Fonte | Evidência | Valor Observado | Poder Diagnóstico |"
        )
        lines.append("| :---: | :--- | :--- | :---: | :---: |")
        for ev in report.evidence_ledger:
            obs_str = str(ev.observed_value) if ev.observed_value is not None else "-"
            lines.append(
                f"| `{ev.id}` | {ev.source} | {ev.description} | "
                f"{obs_str} | `{ev.diagnosticity.value}` |"
            )
        lines.append("")

    # 6. Auditoria de Sanidade Estatística e Vieses
    if report.bias_findings:
        lines.append("## 🛡️ 5. Auditoria de Sanidade Estatística e Vieses")
        lines.append(
            "| Armadilha Metodológica | Risco | Variáveis Afetadas | "
            "Mitigação Obrigatória |"
        )
        lines.append("| :--- | :---: | :--- | :--- |")
        for bias in report.bias_findings:
            vars_str = (
                ", ".join(bias.flagged_variables)
                if bias.flagged_variables
                else "Geral"
            )
            lines.append(
                f"| **{bias.trap.value}** | `{bias.risk.value.upper()}` | "
                f"{vars_str} | {bias.mitigation} |"
            )
        lines.append("")

    # 7. Recomendações Priorizadas (Plano de Ação)
    if report.recommendations:
        lines.append("## 🚀 6. Recomendações Priorizadas e Próximos Passos")
        lines.append(
            "| Prioridade | Ação Recomendada | Impacto Esperado | "
            "Esforço | Área Responsável |"
        )
        lines.append("| :---: | :--- | :--- | :---: | :--- |")
        for rec in report.recommendations:
            lines.append(
                f"| `{rec.priority.value}` | **{rec.action}** | "
                f"{rec.expected_impact} | {rec.effort} | {rec.owner_or_area} |"
            )
        lines.append("")

    return "\n".join(lines)


def generate_json_report(report: AnalyticalReport) -> str:
    """Gera a representação serializada do relatório em formato JSON estruturado.

    Args:
        report: Instância de AnalyticalReport a ser convertida.

    Returns:
        String contendo o JSON formatado e indentado do relatório.
    """
    return report.model_dump_json(indent=2)


def _format_validation_error(err: ValidationError) -> str:
    """Resume falhas de validacao Pydantic com caminho de cada campo.

    Args:
        err: Excecao ValidationError capturada.

    Returns:
        Mensagem estruturada para stderr.
    """
    lines = ["Erro de validacao em AnalyticalReport:"]
    for item in err.errors():
        loc = ".".join(str(part) for part in item.get("loc", ())) or "raiz"
        lines.append(f"- Campo '{loc}': {item.get('msg', 'valor invalido')}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Cria o parser CLI para validacao e renderizacao de pareceres analiticos.

    Returns:
        Instancia configurada de ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        prog="analytical_report",
        description=(
            "Valida um JSON de analise (AnalyticalReport), calcula deltas MECE "
            "e pontuacoes ACH, e renderiza Markdown ou JSON."
        ),
    )
    parser.add_argument(
        "--schema",
        action="store_true",
        help="Imprime o JSON Schema de AnalyticalReport e encerra.",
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
    """Ponto de entrada CLI do gerador de pareceres analiticos.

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
                AnalyticalReport.model_json_schema(),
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
        report = AnalyticalReport.model_validate(payload)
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
