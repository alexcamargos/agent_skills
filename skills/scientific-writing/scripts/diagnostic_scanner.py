# /// script
# requires-python = ">=3.10"
# dependencies = ["pydantic>=2.6.0"]
# ///
"""Scanner heurístico e determinístico para diagnóstico de redação científica."""

import argparse
import re
import sys
from pathlib import Path
from typing import ClassVar

try:
    from .models import (
        AcademicIssue,
        AcademicReviewReport,
        AcademicSectionType,
        IssueCategory,
        IssueSeverity,
    )
except ImportError:
    from models import (  # type: ignore[no-redef]
        AcademicIssue,
        AcademicReviewReport,
        AcademicSectionType,
        IssueCategory,
        IssueSeverity,
    )


class AcademicDiagnosticScanner:
    """Motor de análise estática e heurística de vícios em textos científicos."""

    PATTERNS: ClassVar[
        list[
            tuple[
                str,
                IssueCategory,
                IssueSeverity,
                re.Pattern[str],
                str,
                str,
            ]
        ]
    ] = [
        (
            "SCI-001",
            IssueCategory.INFLATED_SIGNIFICANCE,
            IssueSeverity.HIGH,
            re.compile(
                r"\b(divisor de águas|farol de inovação|momento crucial|"
                r"testemunho vivo|impacto revolucionário|marca indelével)\b",
                re.IGNORECASE,
            ),
            "Inflação retórica e emotiva de significância típica de IA.",
            "Substitua por dados mensuráveis ou descrição factual neutra.",
        ),
        (
            "SCI-002",
            IssueCategory.FALSE_CONTRAST,
            IssueSeverity.MEDIUM,
            re.compile(
                r"\b(não se trata apenas de|não é apenas uma?|"
                r"mais do que uma? simples?)\b",
                re.IGNORECASE,
            ),
            "Falso contraste binário retórico gerado por LLMs.",
            ("Afirme diretamente o resultado ou característica sem a negação prévia."),
        ),
        (
            "SCI-003",
            IssueCategory.AI_CLICHE,
            IssueSeverity.HIGH,
            re.compile(
                r"\b(desempenha um papel crucial|no cenário contemporâneo|"
                r"é mister salientar|mergulhar a fundo|mergulhar em|"
                r"nos dias de hoje|à medida que a tecnologia avança)\b",
                re.IGNORECASE,
            ),
            "Clichê generalista com alta previsibilidade em modelos de linguagem.",
            "Inicie diretamente pelo objeto técnico ou delimite o recorte temporal.",
        ),
        (
            "SCI-004",
            IssueCategory.EMPTY_GERUND_CLOSURE,
            IssueSeverity.MEDIUM,
            re.compile(
                r",\s*(garantindo|pavimentando|assegurando|proporcionando|"
                r"promovendo)\s+assim\b",
                re.IGNORECASE,
            ),
            "Fechamento frouxo com oração participial subordinada em gerúndio.",
            (
                "Encerre a oração com ponto final ou explicite a causalidade "
                "com métricas."
            ),
        ),
        (
            "SCI-005",
            IssueCategory.COPULA_AVOIDANCE,
            IssueSeverity.LOW,
            re.compile(
                r"\b(atua como um mecanismo (?:para|com o propósito de)|"
                r"serve como uma ferramenta que|"
                r"funciona como um ecossistema para)\b",
                re.IGNORECASE,
            ),
            "Evitação pretensiosa do verbo de ligação ou de ação direta.",
            (
                "Utilize verbos fortes e objetivos como 'mede', 'calcula', "
                "'processa' ou 'é'."
            ),
        ),
        (
            "SCI-006",
            IssueCategory.EXCESSIVE_HEDGING,
            IssueSeverity.MEDIUM,
            re.compile(
                r"\b(pode-se potencialmente argumentar|talvez tenda a indicar|"
                r"é importante considerar que talvez)\b",
                re.IGNORECASE,
            ),
            "Hedging duplo ou excessivo que enfraquece desnecessariamente a tese.",
            (
                "Use cautela epistêmica simples proporcional ao dado: "
                "'os dados indicam' ou 'sugere-se'."
            ),
        ),
        (
            "SCI-007",
            IssueCategory.INFORMAL_REGISTER,
            IssueSeverity.HIGH,
            re.compile(
                r"\b(na real|como todo mundo sabe|vamos dar uma olhada|"
                r"cair na real|pra lá de bom)\b",
                re.IGNORECASE,
            ),
            "Inadequação ao registro culto da língua portuguesa e formalidade do TCC.",
            "Reescreva em norma culta com sobriedade e distanciamento acadêmico.",
        ),
        (
            "SCI-009",
            IssueCategory.IMPRECISE_MEASUREMENT,
            IssueSeverity.MEDIUM,
            re.compile(
                r"\b(boa correlação|ótima correlação|fraca correlação|"
                r"rendimento alto|produtividade alta|temperatura alta|"
                r"resultado muito bom|tempo muito longo)\b",
                re.IGNORECASE,
            ),
            (
                "Ausência de especificação quantitativa objetiva "
                "(exigência UFRGS/Camargo et al.)."
            ),
            (
                "Substitua o adjetivo impreciso pelo valor numérico ou "
                "coeficiente estatístico correspondente (ex.: 'r = 0,85', '8,2 t/ha')."
            ),
        ),
        (
            "SCI-010",
            IssueCategory.SI_UNIT_ERROR,
            IssueSeverity.HIGH,
            re.compile(
                r"\b\d+\s*(?:kgs|kilos|mins|segs|hrs|mts)\b",
                re.IGNORECASE,
            ),
            (
                "Símbolo de unidade em desconformidade com o Sistema "
                "Internacional de Unidades (SI)."
            ),
            (
                "Utilize os símbolos canônicos e invariáveis do SI com espaço "
                "(ex.: 'kg', 'min', 's', 'h', 'm'), sem pluralização."
            ),
        ),
    ]

    TRIAD_WORDS: ClassVar[str] = (
        r"(?:robust[ao]s?|resilientes?|escal[aá]ve(?:l|is)|flex[ií]ve(?:l|is)|"
        r"segur[ao]s?|eficientes?|inovador(?:a|es|as)?|transparentes?)"
    )

    TRIAD_PATTERN: ClassVar[re.Pattern[str]] = re.compile(
        rf"\b{TRIAD_WORDS},\s+{TRIAD_WORDS}\s+e\s+{TRIAD_WORDS}\b",
        re.IGNORECASE,
    )

    @classmethod
    def scan_text(
        cls,
        text: str,
        section_type: AcademicSectionType = AcademicSectionType.GENERAL,
    ) -> AcademicReviewReport:
        """Executa a varredura heurística completa de um texto acadêmico.

        Args:
            text: Conteúdo textual a ser auditado.
            section_type: Seção do TCC ou artigo à qual o texto pertence.

        Returns:
            Relatório AcademicReviewReport contendo métricas e apontamentos.

        Raises:
            ValueError: Se o texto informado for vazio ou contiver apenas espaços.
        """
        if not text or not text.strip():
            raise ValueError("O texto para análise não pode ser vazio.")

        lines = text.splitlines()
        words = text.split()
        total_words = len(words)
        total_lines = len(lines)

        issues: list[AcademicIssue] = []

        for line_idx, line in enumerate(lines, start=1):
            if not line.strip():
                continue

            for (
                rule_id,
                category,
                severity,
                pattern,
                explanation,
                suggestion,
            ) in cls.PATTERNS:
                for match in pattern.finditer(line):
                    issues.append(
                        AcademicIssue(
                            rule_id=rule_id,
                            category=category,
                            severity=severity,
                            line_number=line_idx,
                            snippet=match.group(0),
                            explanation=explanation,
                            suggestion=suggestion,
                        )
                    )

            for match in cls.TRIAD_PATTERN.finditer(line):
                issues.append(
                    AcademicIssue(
                        rule_id="SCI-008",
                        category=IssueCategory.FORCED_TRIAD,
                        severity=IssueSeverity.MEDIUM,
                        line_number=line_idx,
                        snippet=match.group(0),
                        explanation=(
                            "Tríade compulsiva de adjetivos simétricos típica de IA."
                        ),
                        suggestion=(
                            "Substitua por métricas técnicas específicas "
                            "para cada atributo."
                        ),
                    )
                )

        has_critical = any(i.severity == IssueSeverity.CRITICAL for i in issues)
        high_count = sum(1 for i in issues if i.severity == IssueSeverity.HIGH)
        is_approved = not has_critical and high_count <= 1
        status_label = "Aprovado" if is_approved else "Requer Revisão"

        summary = (
            f"Texto auditado ({total_words} palavras, {total_lines} linhas). "
            f"Detectados {len(issues)} apontamentos de estilo acadêmico. "
            f"Status de conformidade: {status_label}."
        )

        report = AcademicReviewReport(
            total_words=total_words,
            total_lines=total_lines,
            section_type=section_type,
            issues=issues,
            is_approved=is_approved,
            summary=summary,
        )
        report.calculate_density()
        return report


def _format_text_report(report: AcademicReviewReport) -> str:
    """Formata um AcademicReviewReport para exibicao legivel no terminal.

    Args:
        report: Relatorio retornado por `AcademicDiagnosticScanner.scan_text`.

    Returns:
        Resumo textual com status, densidade e lista de apontamentos.
    """
    lines = [
        report.summary,
        f"Secao: {report.section_type.value} | "
        f"Densidade: {report.density_per_100_words:.2f} apontamentos / 100 palavras",
    ]
    for issue in report.issues:
        lines.append(
            f"- L{issue.line_number} [{issue.rule_id} | {issue.severity.value}] "
            f'"{issue.snippet}": {issue.explanation} -> {issue.suggestion}'
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    """Cria o parser de argumentos da CLI do scanner academico.

    Returns:
        Instancia configurada de ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        prog="diagnostic_scanner",
        description=(
            "Audita textos tecnico-cientificos contra vicios de IA, "
            "unidades SI invalidas e imprecisao quantitativa."
        ),
    )
    parser.add_argument(
        "input_file",
        nargs="?",
        default="-",
        help="Caminho do arquivo de texto/Markdown ou '-' para ler da entrada padrao.",
    )
    parser.add_argument(
        "--section",
        choices=[section.value for section in AcademicSectionType],
        default=AcademicSectionType.GENERAL.value,
        help="Secao academica avaliada (padrao: geral).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="Emite o relatorio completo em JSON estruturado.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada CLI do scanner diagnostico de redacao cientifica.

    Args:
        argv: Lista opcional de argumentos (usa sys.argv[1:] se omitida).

    Returns:
        Codigo de saida: 0 se aprovado, 1 se requer revisao, 2 em erro de entrada.
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.input_file == "-":
            text = sys.stdin.read()
        else:
            text = Path(args.input_file).read_text(encoding="utf-8")
    except OSError as err:
        print(f"Erro ao ler entrada '{args.input_file}': {err}", file=sys.stderr)
        return 2

    try:
        report = AcademicDiagnosticScanner.scan_text(
            text=text,
            section_type=AcademicSectionType(args.section),
        )
    except ValueError as err:
        print(f"Erro de validacao da entrada: {err}", file=sys.stderr)
        return 2

    if args.as_json:
        print(report.model_dump_json(indent=2))
    else:
        print(_format_text_report(report))

    return 0 if report.is_approved else 1


if __name__ == "__main__":
    raise SystemExit(main())
