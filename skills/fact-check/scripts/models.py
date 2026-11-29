"""Modelos de dados fortemente tipados para a skill fact-check."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class SourceTier(str, Enum):
    """Níveis hierárquicos de confiabilidade para fontes de informação."""

    TIER_1 = "Tier 1: Fact-Checking Certificado (IFCN)"
    TIER_2 = "Tier 2: Dados Oficiais e Estatísticas Governamentais"
    TIER_3 = "Tier 3: Agências Noticiosas e Imprensa de Referência"
    TIER_4 = "Tier 4: Ciência Revisada por Pares (Peer-Reviewed)"
    TIER_5 = "Tier 5: Institutos de Pesquisa e Sociedades Científicas"
    TIER_6 = "Tier 6: Mídia Comercial com Padrões Editoriais"
    TIER_7 = "Tier 7: Blogs Especializados e Redes Sociais"
    TIER_8 = "Tier 8: Fontes Anônimas e Mídia Não Verificada"

    @property
    def base_weight(self) -> float:
        """Retorna o peso base de confiabilidade atribuído ao nível da fonte.

        Returns:
            Valor float entre 0.0 e 1.0 representando o peso epistemológico.
        """
        weights = {
            SourceTier.TIER_1: 0.95,
            SourceTier.TIER_2: 0.95,
            SourceTier.TIER_3: 0.90,
            SourceTier.TIER_4: 1.00,
            SourceTier.TIER_5: 0.80,
            SourceTier.TIER_6: 0.65,
            SourceTier.TIER_7: 0.40,
            SourceTier.TIER_8: 0.15,
        }
        return weights[self]


class VerificationStatus(str, Enum):
    """Vereditos canônicos para uma alegação factual analisada."""

    TRUE = "TRUE"
    FALSE = "FALSE"
    PARTIALLY_TRUE = "PARTIALLY_TRUE"
    UNVERIFIED = "UNVERIFIED"
    OPINION = "OPINION"


class ConfidenceLevel(str, Enum):
    """Nível de certeza atribuído ao diagnóstico da alegação."""

    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class SeverityLevel(str, Enum):
    """Taxonomia de gravidade decrescente para não conformidades do texto."""

    S1_BLATANT_FALSEHOOD = "S1: Falsidade Flagrante"
    S2_MATERIALLY_WRONG = "S2: Erro Material Concreto"
    S3_MISLEADING = "S3: Enganoso / Descontextualizado"
    S4_UNSUPPORTED = "S4: Alegação Sem Sustentação"
    S5_LOGIC_FALLACY = "S5: Falha Lógica ou Consistência"
    S6_NITPICK = "S6: Imprecisão Menor ou Detalhe"


class RedFlagSeverity(str, Enum):
    """Nível de gravidade para marcadores de manipulação retórica."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class EvidenceSource(BaseModel):
    """Registro individual de fonte no Ledger de Evidências.

    Attributes:
        id: Identificador alfanumérico estável (ex.: 'S01').
        name: Nome oficial da entidade ou publicação.
        url: Endereço web de consulta da fonte primária.
        tier: Nível hierárquico na escala de credibilidade.
        independence: Avaliação de desvinculação da fonte.
        accessed_date: Data de acesso no formato ISO AAAA-MM-DD.
        contribution: Descrição do que a fonte corrobora ou refuta.
        access_status: Condição de acesso ao conteúdo original.
    """

    id: str = Field(..., pattern=r"^S\d+$")
    name: str = Field(..., min_length=2)
    url: str | None = None
    tier: SourceTier
    independence: str = "Independent"
    accessed_date: str
    contribution: str
    access_status: str = "Full Access"


class RedFlag(BaseModel):
    """Marcador heurístico de distorção retórica ou desinformação.

    Attributes:
        code: Código alfanumérico da categoria (ex.: 'A1', 'C6', 'F2').
        category: Descrição textual do agrupamento taxonômico.
        passage: Excerto exato do texto onde o sinal foi detectado.
        severity: Escala de impacto do marcador.
        explanation: Justificativa analítica da sinalização.
    """

    code: str = Field(..., pattern=r"^[A-F]\d+$")
    category: str
    passage: str
    severity: RedFlagSeverity
    explanation: str


class FactCheckClaim(BaseModel):
    """Representa uma unidade mínima de alegação factual auditada.

    Attributes:
        id: Identificador único da alegação (ex.: 'C01').
        quote: Trecho literal analisado extraído do conteúdo original.
        claim_type: Classificação (Factual, Estatística, Implícita, Opinião).
        status: Veredito factual atribuído após confronto com fontes.
        confidence: Grau de certeza do veredito.
        severity: Gravidade da inconformidade detectada (caso exista).
        is_load_bearing: Indica se a alegação é alicerce central do argumento.
        is_deal_breaker: Se inválida, derruba a conclusão do autor.
        source_ids: Identificadores das fontes consultadas no Ledger.
        explanation: Racional analítico detalhado do veredito.
        proposed_fix: Sugestão cirúrgica de reparo factual.
    """

    id: str = Field(..., pattern=r"^C\d+$")
    quote: str = Field(..., min_length=3)
    claim_type: str = "Factual"
    status: VerificationStatus
    confidence: ConfidenceLevel
    severity: SeverityLevel | None = None
    is_load_bearing: bool = False
    is_deal_breaker: bool = False
    source_ids: list[str] = Field(default_factory=list)
    explanation: str
    proposed_fix: str | None = None


_DEPENDENT_SOURCE_MARKERS = (
    "dependent",
    "derivad",
    "secund",
    "reprodu",
    "syndicated",
    "mirror",
    "copy",
)


def _is_independent_source(independence: str) -> bool:
    """Indica se o marcador textual de independencia representa fonte desvinculada.

    Args:
        independence: Descricao de independencia registrada em EvidenceSource.

    Returns:
        True quando a fonte nao for marcada como dependente, derivada ou reproducao.
    """
    lowered = independence.strip().lower()
    if not lowered:
        return True
    if "independent" in lowered and "non-independent" not in lowered:
        return True
    return not any(marker in lowered for marker in _DEPENDENT_SOURCE_MARKERS)


class FactCheckReport(BaseModel):
    """Relatório consolidado de auditoria e verificação factual.

    Attributes:
        title: Título do documento ou matéria auditada.
        analysis_date: Data de realização da auditoria (AAAA-MM-DD).
        mode: Modo operacional de verificação utilizado.
        methodology_score: Transparência metodológica das evidências (0.0 a 1.0).
        recency_score: Adequação cronológica das evidências (0.0 a 1.0).
        claims: Lista de alegações processadas individualmente.
        sources: Conjunto estruturado de fontes no Ledger de Evidências.
        red_flags: Marcadores de manipulação ou viés identificados.
    """

    title: str
    analysis_date: str
    mode: str = "Standard Fact-Check"
    methodology_score: float = Field(default=0.85, ge=0.0, le=1.0)
    recency_score: float = Field(default=0.90, ge=0.0, le=1.0)
    claims: list[FactCheckClaim] = Field(default_factory=list)
    sources: list[EvidenceSource] = Field(default_factory=list)
    red_flags: list[RedFlag] = Field(default_factory=list)

    def calculate_evidence_quality_score(
        self,
        methodology_score: float | None = None,
        recency_score: float | None = None,
    ) -> float:
        """Calcula a qualidade do dossiê de fontes utilizadas na auditoria.

        Aplica a fórmula canônica:
        Score = (Fonte * 0.40) + (Metodologia * 0.30) +
                (Atualidade * 0.15) + (Corroboração * 0.15)

        Args:
            methodology_score: Nota de transparência metodológica (0.0 a 1.0).
            recency_score: Adequação cronológica das evidências (0.0 a 1.0).

        Returns:
            Pontuação ponderada normalizada entre 0.00 e 1.00.
        """
        if not self.sources:
            return 0.0

        eff_methodology = (
            self.methodology_score if methodology_score is None else methodology_score
        )
        eff_recency = self.recency_score if recency_score is None else recency_score

        avg_source_weight = sum(s.tier.base_weight for s in self.sources) / len(
            self.sources
        )

        independent_sources = {
            s.name.strip().lower()
            for s in self.sources
            if _is_independent_source(s.independence)
        }
        if independent_sources:
            corroboration_score = min(1.0, 0.4 + (len(independent_sources) * 0.2))
        else:
            corroboration_score = 0.2

        total_score = (
            (avg_source_weight * 0.40)
            + (eff_methodology * 0.30)
            + (eff_recency * 0.15)
            + (corroboration_score * 0.15)
        )
        return round(total_score, 3)

    def calculate_credibility_score(
        self,
        methodology_score: float | None = None,
        recency_score: float | None = None,
    ) -> float:
        """Calcula a credibilidade factual ponderada do conteúdo auditado.

        Quando o relatório contém alegações factuais verificadas, combina a
        qualidade do dossiê de fontes com a taxa de veracidade factual das
        alegações (penalizando falsidades e deal breakers). Quando não há
        alegações verificáveis cadastradas, retorna a qualidade das fontes.

        Args:
            methodology_score: Nota opcional de transparência metodológica (0.0 a 1.0).
            recency_score: Nota opcional de adequação cronológica (0.0 a 1.0).

        Returns:
            Pontuação ponderada normalizada entre 0.00 e 1.00.
        """
        evidence_quality = self.calculate_evidence_quality_score(
            methodology_score=methodology_score,
            recency_score=recency_score,
        )
        if evidence_quality == 0.0:
            return 0.0

        verdict_weights = {
            VerificationStatus.TRUE: 1.0,
            VerificationStatus.PARTIALLY_TRUE: 0.5,
            VerificationStatus.FALSE: 0.0,
        }
        verifiable_claims = [
            c for c in self.claims if c.status in verdict_weights
        ]
        if not verifiable_claims:
            return evidence_quality

        accuracy_ratio = sum(
            verdict_weights[c.status] for c in verifiable_claims
        ) / len(verifiable_claims)
        critical_penalties = sum(
            1
            for c in verifiable_claims
            if c.is_deal_breaker
            or c.severity == SeverityLevel.S1_BLATANT_FALSEHOOD
        )
        adjusted_accuracy = max(0.0, accuracy_ratio - (critical_penalties * 0.15))
        return round(evidence_quality * adjusted_accuracy, 3)

    def get_auto_fixable_items(self) -> list[FactCheckClaim]:
        """Filtra alegações que podem receber correções automáticas e seguras.

        Returns:
            Lista de claims passíveis de auto-fix sem deslocar opiniões.
        """
        safe_severities = {
            SeverityLevel.S2_MATERIALLY_WRONG,
            SeverityLevel.S4_UNSUPPORTED,
            SeverityLevel.S6_NITPICK,
        }
        return [
            c
            for c in self.claims
            if c.severity in safe_severities
            and not c.is_deal_breaker
            and c.proposed_fix is not None
        ]

    def get_deal_breaker_items(self) -> list[FactCheckClaim]:
        """Filtra alegações que configuram deal breakers mandatórios.

        Returns:
            Lista de alegações estruturais falsas ou enganosas que requerem
            confirmação explícita do autor antes de qualquer alteração.
        """
        return [c for c in self.claims if c.is_deal_breaker]

    def to_summary_dict(self) -> dict[str, Any]:
        """Gera um sumário quantitativo da auditoria factual.

        Returns:
            Dicionário com contagens agregadas por veredito e severidade.
        """
        status_counts: dict[str, int] = {}
        for c in self.claims:
            status_counts[c.status.value] = status_counts.get(c.status.value, 0) + 1

        severity_counts: dict[str, int] = {}
        for c in self.claims:
            if c.severity:
                sev_key = c.severity.name.split("_")[0]
                severity_counts[sev_key] = severity_counts.get(sev_key, 0) + 1

        return {
            "title": self.title,
            "analysis_date": self.analysis_date,
            "total_claims": len(self.claims),
            "status_counts": status_counts,
            "severity_counts": severity_counts,
            "credibility_score": self.calculate_credibility_score(),
            "evidence_quality_score": self.calculate_evidence_quality_score(),
            "auto_fixable_count": len(self.get_auto_fixable_items()),
            "deal_breaker_count": len(self.get_deal_breaker_items()),
            "red_flags_count": len(self.red_flags),
        }
