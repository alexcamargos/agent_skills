# Skill: Analytical Reasoning Framework

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **`analytical-reasoning-framework`** é um motor abrangente de raciocínio lógico estruturado, investigação metodológica de causas-raiz, decomposição de métricas e suporte à tomada de decisão para modelos de linguagem e agentes inteligentes.

Ela foi desenhada integrando as disciplinas mais sólidas da consultoria estratégica global, da análise de inteligência governamental e da moderna ciência de dados causal.

---

## 🎯 Objetivos Centrais

- **Decomposição MECE Algébrica e Lógica:** Desmembrar métricas complexas e anomalias de negócio em subcomponentes mutuamente exclusivos e coletivamente exaustivos, evitando contagens duplas ou pontos cegos.
- **Primado da Refutação sobre a Confirmação (ACH):** Adotar a postura da CIA (*Analysis of Competing Hypotheses*) de testar e descartar ativamente hipóteses concorrentes com base em evidências inconsistentes, superando vícios cognitivos de confirmação.
- **Rigor Causal e Escada de Pearl:** Respeitar a separação epistemológica entre correlações observacionais ($P(Y|X)$), intervenções ativas ($P(Y|do(X))$) e contrafactuais ($P(Y_x|X',Y')$), controlando variáveis de confusão antes de inferir causalidade.
- **Auditoria de Armadilhas Estatísticas:** Blindar análises contra distorções clássicas como o Paradoxo de Simpson, viés de seleção adversa, viés de sobrevivência, viés de Berkson e a falácia da taxa base.
- **Comunicação Executiva Answer-First:** Estruturar conclusões analíticas de acordo com o Princípio da Pirâmide de Barbara Minto e a narrativa SCQA (*Situation, Complication, Question, Answer*).

---

## 🏛️ Topologia da Skill

Seguindo o padrão plano e modular do repositório:

```text
skills/analytical-reasoning-framework/
├── SKILL.md                          # Instruções operacionais, invariantes e workflow para o agente
├── README.md                         # Documentação técnica e guia de uso
├── references/                       # Manuais metodológicos e aprofundamento conceitual
│   ├── issue_trees_mece.md           # Árvores de problemas, decomposição MECE e framework SCQA
│   ├── competing_hypotheses_ach.md   # Metodologia ACH de Richards Heuer e matriz de inconsistências
│   ├── causal_inference_ladder.md    # Escada de causalidade de Judea Pearl e grafos causais (DAGs)
│   └── statistical_biases_paradoxes.md # Catálogo de armadilhas analíticas, vieses e paradoxos
└── scripts/                          # Modelos de dados fortemente tipados e gerador de relatórios
    ├── __init__.py
    ├── models.py                     # Modelos Pydantic v2 (MetricNode, HypothesisEvaluation, etc.)
    └── report_generator.py           # Gerador executivo de relatórios em Markdown e JSON
```

---

## 🔬 Referências Metodológicas Integradas

1. **McKinsey 7-Step Problem Solving & Barbara Minto's Pyramid Principle:**
   - Enquadramento inicial estruturado via narrativa SCQA (*Situation, Complication, Question, Answer*).
   - Árvores de problemas (*Issue Trees*) e de soluções (*How Trees*) regidas pelo princípio MECE.
   - Poda de ramos pelo Princípio de Pareto (80/20) e comunicação executiva *Answer-First*.
2. **Analysis of Competing Hypotheses (ACH - Richards J. Heuer Jr. / CIA):**
   - *The Psychology of Intelligence Analysis* (CIA, 1999).
   - Formulação de hipóteses concorrentes e avaliação sistemática de poder diagnóstico de evidências.
   - Primado da inconsistência: o descarte por contradição empírica como critério de seleção racional.
3. **The Book of Why: The New Science of Cause and Effect (Judea Pearl & Dana Mackenzie):**
   - A Escada de Causalidade de 3 degraus: Associação ($P(Y|X)$), Intervenção ($P(Y|do(X))$) e Contrafactuais ($P(Y_x|X',Y')$).
   - Grafos Acíclicos Direcionados (DAGs), critério de *Backdoor* para controle de confundidores e salvaguarda contra condicionamento em colisores.
4. **Catálogo de Paradoxos e Armadilhas Estatísticas:**
   - Paradoxo de Simpson (reversão de tendências por agregação cega).
   - Falácia de Berkson (correlações artificiais oriundas de amostragem em colisor).
   - Viés de Sobrevivência (esquecimento do denominador de churn/dropout).
   - Falácia da Taxa Base (desprezo de probabilidades a priori bayesianas).

---

## 🚀 Uso Programático dos Scripts

A skill disponibiliza modelos robustos em **Pydantic v2** para instanciação, auditoria de métricas e geração de pareceres:

```python
from skills.analytical_reasoning_framework.scripts.models import (
    AnalyticalReport,
    BiasCheckFinding,
    BiasRiskLevel,
    BiasTrapType,
    HypothesisEvaluation,
    HypothesisStatus,
    MetricNode,
    PriorityLevel,
    ProblemFraming,
    StrategicRecommendation,
)
from skills.analytical_reasoning_framework.scripts.report_generator import (
    generate_markdown_report,
)

# 1. Decomposição MECE de Métricas
child_vol = MetricNode(
    id="M01.1",
    name="Volume de Vendas",
    current_value=12000.0,
    previous_value=10000.0,
    unit="pedidos",
    is_lever=True,
)
child_ticket = MetricNode(
    id="M01.2",
    name="Ticket Médio",
    current_value=45.0,
    previous_value=50.0,
    unit="R$",
    is_lever=True,
)
root_revenue = MetricNode(
    id="M01",
    name="Receita Operacional Bruta",
    formula="Volume * Ticket",
    current_value=540000.0,
    previous_value=500000.0,
    unit="R$",
    children=[child_vol, child_ticket],
)

# 2. Construção do Relatório Analítico Consolidado
report = AnalyticalReport(
    title="Diagnóstico de Rentabilidade e Ticket Médio 3T",
    analysis_date="2026-10-31",
    framing=ProblemFraming(
        situation="A receita bruta cresceu 8% no 3T.",
        complication="A margem bruta caiu 4 p.p. devido à redução do ticket médio.",
        core_question="O que impulsionou o recuo do ticket médio e como reverter a margem?",
        governing_answer="A expansão decorreu de promoções agressivas; recomenda-se calibrar o frete grátis.",
    ),
    primary_metric_tree=root_revenue,
    hypotheses=[
        HypothesisEvaluation(
            id="H01",
            title="Promoções Agressivas no Canal Mobile",
            description="Descontos excessivos puxaram tíquete para baixo.",
            status=HypothesisStatus.CONFIRMED,
            consistencies_count=3,
            inconsistencies_count=0,
            rationale="Margem caiu apenas nos produtos em promoção relâmpago.",
        )
    ],
    bias_findings=[
        BiasCheckFinding(
            trap=BiasTrapType.SIMPSONS_PARADOX,
            risk=BiasRiskLevel.LOW,
            flagged_variables=["Ticket Médio por Canal"],
            rationale="Análise já desagregada por canal web vs app.",
            mitigation="Manter acompanhamento segregado nos relatórios de BI.",
        )
    ],
    recommendations=[
        StrategicRecommendation(
            id="R01",
            action="Instituir pedido mínimo de R$ 150 para frete gratuito.",
            priority=PriorityLevel.P1_IMMEDIATE,
            expected_impact="+R$ 4.50 no ticket médio em 30 dias.",
            effort="Baixo (1 sprint de desenvolvimento)",
            owner_or_area="Comercial / Pricing",
        )
    ],
)

# 3. Gerar parecer executivo em Markdown
markdown_output = generate_markdown_report(report)
print(markdown_output)
```

---

## 🧪 Testes Automatizados e Auditoria de Segurança

Para executar a suíte completa de testes de conformidade, topologia e cálculos de modelo:

```bash
uv run pytest tests/test_analytical_reasoning.py
```

Para verificar conformidade com o linter estrito Ruff:

```bash
uv run ruff check .
```

Para executar a auditoria de segurança estática via CLI:

```bash
uv run agent-skills --skill analytical-reasoning-framework
```
