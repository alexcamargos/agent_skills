"""Modelos de dados tipados para diagnóstico e revisão de redação científica."""

from enum import Enum

from pydantic import BaseModel, Field


class IssueCategory(str, Enum):
    """Categorias de desvios e vícios em textos técnico-científicos."""

    AI_CLICHE = "ai_cliche"
    INFLATED_SIGNIFICANCE = "inflated_significance"
    FALSE_CONTRAST = "false_contrast"
    FORCED_TRIAD = "forced_triad"
    EMPTY_GERUND_CLOSURE = "empty_gerund_closure"
    COPULA_AVOIDANCE = "copula_avoidance"
    EXCESSIVE_HEDGING = "excessive_hedging"
    INFORMAL_REGISTER = "informal_register"
    UNVERIFIED_GENERALIZATION = "unverified_generalization"
    IMPRECISE_MEASUREMENT = "imprecise_measurement"
    SI_UNIT_ERROR = "si_unit_error"


class IssueSeverity(str, Enum):
    """Níveis de severidade para inconformidades na escrita científica."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class AcademicSectionType(str, Enum):
    """Seções canônicas de um TCC, dissertação ou artigo acadêmico."""

    INTRODUCTION = "introducao"
    LITERATURE_REVIEW = "revisao_literatura"
    METHODOLOGY = "metodologia"
    RESULTS = "resultados"
    DISCUSSION = "discussao"
    CONCLUSION = "conclusao"
    GENERAL = "geral"


class AcademicIssue(BaseModel):
    """Representa um apontamento de vício de linguagem ou desvio metodológico.

    Attributes:
        rule_id: Identificador único da regra violada (ex.: SCI-001).
        category: Categoria temática do desvio detectado.
        severity: Gravidade do impacto do desvio no rigor do texto.
        line_number: Linha do texto em que o trecho foi detectado.
        snippet: Trecho exato contendo a inconformidade.
        explanation: Explicação epistemológica ou linguística da inadequação.
        suggestion: Recomendação de reescrita em padrão técnico-científico.
    """

    rule_id: str
    category: IssueCategory
    severity: IssueSeverity
    line_number: int | None = None
    snippet: str
    explanation: str
    suggestion: str


class AcademicReviewReport(BaseModel):
    """Relatório consolidado de auditoria diagnóstica de texto científico.

    Attributes:
        total_words: Quantidade total de palavras analisadas no texto.
        total_lines: Quantidade de linhas processadas.
        section_type: Tipo de seção acadêmica sob avaliação.
        issues: Coleção de apontamentos detectados na varredura.
        ai_cliche_density: Proporção de vícios de IA por 100 palavras.
        is_approved: Veredito indicando aprovação sem impedimentos críticos.
        summary: Síntese textual com orientações gerais de aprimoramento.
    """

    total_words: int
    total_lines: int
    section_type: AcademicSectionType = AcademicSectionType.GENERAL
    issues: list[AcademicIssue] = Field(default_factory=list)
    ai_cliche_density: float = 0.0
    is_approved: bool = True
    summary: str = ""

    def calculate_density(self) -> None:
        """Calcula a densidade de vícios de IA por 100 palavras."""
        if self.total_words > 0:
            self.ai_cliche_density = round(
                (len(self.issues) / self.total_words) * 100, 2
            )
        else:
            self.ai_cliche_density = 0.0
