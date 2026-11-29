"""Modelos de dados fortemente tipados para a skill analytical-reasoning-framework."""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator


class CausalRung(str, Enum):
    """Degraus da Escada de Causalidade de Judea Pearl."""

    RUNG_1_ASSOCIATION = "Rung 1: Associação / Observação P(Y|X)"
    RUNG_2_INTERVENTION = "Rung 2: Intervenção / Ação P(Y|do(X))"
    RUNG_3_COUNTERFACTUAL = "Rung 3: Contrafactual / Retrospecção P(Y_x|X',Y')"


class HypothesisStatus(str, Enum):
    """Estados canônicos de avaliação de uma hipótese concorrente."""

    CONFIRMED = "CONFIRMED"
    PLAUSIBLE = "PLAUSIBLE"
    REFUTED = "REFUTED"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    ELIMINATED = "ELIMINATED"


class DiagnosticityLevel(str, Enum):
    """Capacidade discriminante da evidência em diferenciar hipóteses."""

    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW_OR_NEUTRAL = "LOW_OR_NEUTRAL"


class EvidenceRelation(str, Enum):
    """Relação entre uma evidência observada e uma hipótese concorrente."""

    CONSISTENT = "C"
    INCONSISTENT = "I"
    NEUTRAL = "N"


class BiasTrapType(str, Enum):
    """Tipologia de armadilhas estatísticas e vieses metodológicos."""

    SIMPSONS_PARADOX = "Paradoxo de Simpson"
    BERKSONS_BIAS = "Viés de Berkson (Colisor)"
    SURVIVORSHIP_BIAS = "Viés de Sobrevivência"
    BASE_RATE_FALLACY = "Falácia da Taxa Base"
    REGRESSION_TO_MEAN = "Regressão à Média"
    SELECTION_BIAS = "Viés de Seleção Adversa"
    CONFOUNDING_VARIABLE = "Variável de Confusão Oculta"


class BiasRiskLevel(str, Enum):
    """Nível de gravidade atribuído ao risco de distorção por viés."""

    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PriorityLevel(str, Enum):
    """Priorização estratégica e operacional de recomendações analíticas."""

    P1_IMMEDIATE = "P1: Imediato / Alto Impacto"
    P2_MEDIUM_TERM = "P2: Médio Prazo / Estrutural"
    P3_OPPORTUNISTIC = "P3: Oportunístico / Baixo Esforço"


class EvidenceItem(BaseModel):
    """Registro atômico de evidência ou dado empírico no Ledger Analítico.

    Attributes:
        id: Identificador alfanumérico único da evidência (ex.: 'E01').
        description: Enunciado claro do fato, métrica ou dado coletado.
        source: Origem documental, banco de dados ou relatório.
        observed_value: Valor quantitativo ou qualitativo apurado.
        diagnosticity: Grau de poder discriminante entre hipóteses.
        causal_rung: Nível na escada causal de Judea Pearl.
        notes: Observações adicionais ou ressalvas de amostragem.
    """

    id: str = Field(..., pattern=r"^E\d+$")
    description: str = Field(..., min_length=5)
    source: str = Field(..., min_length=2)
    observed_value: Any | None = None
    diagnosticity: DiagnosticityLevel = DiagnosticityLevel.HIGH
    causal_rung: CausalRung = CausalRung.RUNG_1_ASSOCIATION
    notes: str | None = None


class HypothesisEvaluation(BaseModel):
    """Avaliação estruturada de uma hipótese concorrente via método ACH.

    Attributes:
        id: Identificador alfanumérico da hipótese (ex.: 'H01').
        title: Título sintético da hipótese de causa ou solução.
        description: Detalhamento explicativo da premissa.
        status: Veredito resultante da análise de consistência.
        inconsistencies_count: Quantidade de evidências contrárias (I).
        consistencies_count: Quantidade de evidências congruentes (C).
        evidence_relations: Mapeamento de cada evidence_id para C, I ou N.
        rationale: Justificativa lógica do descarte ou retenção.
    """

    id: str = Field(..., pattern=r"^H\d+$")
    title: str = Field(..., min_length=3)
    description: str = Field(..., min_length=10)
    status: HypothesisStatus = HypothesisStatus.PLAUSIBLE
    inconsistencies_count: int = Field(default=0, ge=0)
    consistencies_count: int = Field(default=0, ge=0)
    evidence_relations: dict[str, EvidenceRelation] = Field(default_factory=dict)
    rationale: str = ""

    @model_validator(mode="after")
    def _sync_evidence_scores(self) -> "HypothesisEvaluation":
        """Recalcula automaticamente contadores ACH quando ha relacoes de evidencia.

        Returns:
            Instancia atualizada de HypothesisEvaluation.
        """
        if self.evidence_relations:
            self.calculate_scores()
        return self

    def calculate_scores(self) -> None:
        """Recalcula contadores de consistência e inconsistência da hipótese."""
        inconsistencies = 0
        consistencies = 0
        for relation in self.evidence_relations.values():
            if relation == EvidenceRelation.INCONSISTENT:
                inconsistencies += 1
            elif relation == EvidenceRelation.CONSISTENT:
                consistencies += 1
        self.inconsistencies_count = inconsistencies
        self.consistencies_count = consistencies


class MetricNode(BaseModel):
    """Nó hierárquico de uma árvore de métricas estruturada em formato MECE.

    Attributes:
        id: Identificador do nó na árvore (ex.: 'M01', 'M01.1').
        name: Rótulo representativo da métrica ou driver.
        formula: Equação algébrica que compõe o nó a partir dos filhos.
        current_value: Valor quantitativo apurado no período recente.
        previous_value: Valor de referência anterior para comparação temporal.
        unit: Unidade de medida (ex.: 'R$', '%', 'unidades', 'horas').
        is_lever: Booleano indicando se o nó é uma alavanca operacional direta.
        children: Subcomponentes mutuamente exclusivos que decompõem este nó.
    """

    id: str
    name: str = Field(..., min_length=2)
    formula: str | None = None
    current_value: float
    previous_value: float | None = None
    unit: str = ""
    is_lever: bool = False
    children: list["MetricNode"] = Field(default_factory=list)

    def delta_absolute(self) -> float | None:
        """Calcula a variação absoluta entre o valor recente e o anterior.

        Returns:
            Diferença numérica simples ou None se previous_value for ausente.
        """
        if self.previous_value is None:
            return None
        return self.current_value - self.previous_value

    def delta_percent(self) -> float | None:
        """Calcula a variação percentual relativa ao valor anterior.

        Returns:
            Variação percentual como float (ex.: 12.5 para +12.5%) ou None.
        """
        if self.previous_value is None or self.previous_value == 0:
            return None
        delta = self.current_value - self.previous_value
        return (delta / abs(self.previous_value)) * 100.0

    def flatten(self) -> list["MetricNode"]:
        """Percorre a árvore em profundidade e retorna todos os nós em lista.

        Returns:
            Lista contendo o nó raiz e todos os seus descendentes.
        """
        result = [self]
        for child in self.children:
            result.extend(child.flatten())
        return result


class BiasCheckFinding(BaseModel):
    """Apontamento de risco de armadilha estatística ou viés amostral.

    Attributes:
        trap: Tipo canônico da armadilha metodológica identificada.
        risk: Nível de severidade do impacto sobre as conclusões.
        flagged_variables: Nomes das variáveis ou métricas afetadas pelo viés.
        rationale: Explicação técnica de como a distorção se manifesta.
        mitigation: Ação corretiva recomendada para neutralizar o viés.
    """

    trap: BiasTrapType
    risk: BiasRiskLevel
    flagged_variables: list[str] = Field(default_factory=list)
    rationale: str = Field(..., min_length=10)
    mitigation: str = Field(..., min_length=10)


class StrategicRecommendation(BaseModel):
    """Recomendação estratégica ou intervenção prioritária resultante da análise.

    Attributes:
        id: Identificador único da ação (ex.: 'R01').
        action: Descrição acionável da medida a ser implementada.
        priority: Classificação de urgência e impacto.
        expected_impact: Estimativa quantitativa ou qualitativa de ganho.
        effort: Grau de complexidade ou recurso necessário (Baixo, Médio, Alto).
        owner_or_area: Time ou responsável pela execução da alavanca.
    """

    id: str = Field(..., pattern=r"^R\d+$")
    action: str = Field(..., min_length=5)
    priority: PriorityLevel = PriorityLevel.P1_IMMEDIATE
    expected_impact: str
    effort: str
    owner_or_area: str


class ProblemFraming(BaseModel):
    """Enquadramento inicial do problema seguindo a arquitetura SCQA.

    Attributes:
        situation: Contexto factual incontroverso de partida.
        complication: O evento desestabilizador, gargalo ou anomalia.
        core_question: A pergunta analítica que direciona a investigação.
        governing_answer: A resposta principal e tese orientada a ação.
    """

    situation: str = Field(..., min_length=10)
    complication: str = Field(..., min_length=10)
    core_question: str = Field(..., min_length=10)
    governing_answer: str = Field(..., min_length=10)


class AnalyticalReport(BaseModel):
    """Relatório analítico consolidado e auditável para tomada de decisão.

    Attributes:
        title: Título executivo da peça analítica.
        analysis_date: Data de emissão no formato ISO AAAA-MM-DD.
        framing: Estrutura SCQA de contextualização do problema.
        primary_metric_tree: Árvore hierárquica MECE de métricas, se aplicável.
        hypotheses: Coleção de hipóteses concorrentes avaliadas via ACH.
        evidence_ledger: Registro rastreável de todas as evidências coletadas.
        bias_findings: Auditoria de sanidade estatística e armadilhas.
        recommendations: Conjunto de recomendações priorizadas.
    """

    title: str = Field(..., min_length=3)
    analysis_date: str
    framing: ProblemFraming
    primary_metric_tree: MetricNode | None = None
    hypotheses: list[HypothesisEvaluation] = Field(default_factory=list)
    evidence_ledger: list[EvidenceItem] = Field(default_factory=list)
    bias_findings: list[BiasCheckFinding] = Field(default_factory=list)
    recommendations: list[StrategicRecommendation] = Field(default_factory=list)

    def get_winning_hypothesis(self) -> HypothesisEvaluation | None:
        """Retorna a hipótese vencedora segundo os critérios do método ACH.

        Prioriza a hipótese explicitamente com status CONFIRMED. Caso nenhuma
        esteja confirmada, seleciona entre as PLAUSIBLE aquela com o menor
        número de inconsistências registradas.

        Returns:
            A instância de HypothesisEvaluation eleita ou None se lista vazia.
        """
        if not self.hypotheses:
            return None

        # 1. Checa se alguma foi marcada como confirmada
        for hyp in self.hypotheses:
            if hyp.status == HypothesisStatus.CONFIRMED:
                return hyp

        # 2. Filtra hipóteses plausíveis
        plausible = [
            h for h in self.hypotheses if h.status == HypothesisStatus.PLAUSIBLE
        ]
        if not plausible:
            return None

        # 3. Retorna a que possui menor número de inconsistências
        return min(
            plausible,
            key=lambda h: (h.inconsistencies_count, -h.consistencies_count),
        )

    def count_critical_biases(self) -> int:
        """Conta quantos riscos críticos ou altos de viés foram apontados.

        Returns:
            Número total de armadilhas com severidade HIGH ou CRITICAL.
        """
        return sum(
            1
            for b in self.bias_findings
            if b.risk in (BiasRiskLevel.HIGH, BiasRiskLevel.CRITICAL)
        )
