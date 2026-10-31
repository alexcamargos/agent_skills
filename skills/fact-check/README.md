# Skill: Fact-Check

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **`fact-check`** é um motor abrangente de verificação factual, auditoria de credibilidade e análise crítica de informações para modelos de linguagem e agentes inteligentes.

Ela foi projetada com base nas melhores práticas do jornalismo investigativo profissional, na literatura científica de avaliação documental e no escrutínio adversarial pré-publicação de artigos e ensaios opinativos.

---

## 🎯 Objetivos Centrais

- **Conformidade Factual Estrita:** Identificar e verificar todas as declarações atômicas de um texto contra fontes primárias confiáveis.
- **Leitura Lateral e Escrutínio de Fontes:** Julgar a autoridade de uma publicação não pela sua aparência visual, mas pela sua reputação externa, independência e aderência a padrões metodológicos consolidados.
- **Auditoria Adversarial Pré-Publicação:** Encontrar e apontar tudo o que um leitor cético ou oponente intelectual apontaria contra o texto, antes que o texto vá a público.
- **Proteção Absoluta de Opiniões e Voz Autoral:** Garantir que o estilo, a ironia e os julgamentos valorativos do autor jamais sejam adulterados arbitrariamente pela IA.

---

## 🏛️ Topologia da Skill

Seguindo o padrão plano e modular do repositório:

```text
skills/fact-check/
├── SKILL.md                          # Instrucoes centrais e workflow para o agente
├── README.md                         # Documentacao tecnica e guia de uso
├── references/                       # Guias conceituais e catalogos metodologicos
│   ├── academic_journalistic_framework.md
│   ├── adversarial_verification_protocol.md
│   ├── red_flags_taxonomy.md
│   └── trusted_sources_directory.md
└── scripts/                          # Modelos de dados e geradores deterministas
    ├── __init__.py
    ├── models.py
    └── report_generator.py
```

---

## 🔬 Referências Metodológicas Integradas

1. **[fdaudens/claude-fact-checker-skill](https://github.com/fdaudens/claude-fact-checker-skill):**
   - Abordagem acadêmica e governamental sistemática.
   - Categorias de veredito: `TRUE`, `FALSE`, `PARTIALLY_TRUE`, `UNVERIFIED`, `OPINION`.
   - Fórmula ponderada de credibilidade ($S$, $M$, $R$, $C$).
2. **[petar-nauka/fact-check-skill](https://github.com/petar-nauka/fact-check-skill):**
   - Protocolo de Leitura Lateral (*Lateral Reading*).
   - Teste CRAAP (*Currency, Relevance, Authority, Accuracy, Purpose*).
   - Ledger de Evidências estruturado.
   - Taxonomia de Red Flags (Categorias A a F: manipulação emocional, fontes opacas, falácias lógicas, etc.).
3. **[akitaonrails/my-skills](https://github.com/akitaonrails/my-skills/tree/master/fact-check):**
   - Postura adversarial de crítico hostil (*Hostile Critic*).
   - Escada de severidade (S1 a S6).
   - Segregação de governança: *Auto-fix* direto em fatos/números vs *Deal Breakers* em conclusões com premissas abaladas.
   - Estratégia de dois passes (*Pass 1: factual* e *Pass 2: lógica e consistência*).

---

## 🚀 Uso Programático dos Scripts

A skill inclui modelos fortemente tipados em **Pydantic v2** para validação estruturada dos relatórios:

```python
from agent_skills.skills.fact_check.scripts.models import (
    ConfidenceLevel,
    EvidenceSource,
    FactCheckClaim,
    FactCheckReport,
    SeverityLevel,
    SourceTier,
    VerificationStatus,
)
from agent_skills.skills.fact_check.scripts.report_generator import (
    generate_markdown_report,
)

# Criar o relatório consolidado
report = FactCheckReport(
    title="Análise de Inflação e Emprego",
    analysis_date="2026-10-31",
    mode="Standard Fact-Check",
    claims=[
        FactCheckClaim(
            id="C01",
            quote="O desemprego subiu para 15% em 2026.",
            status=VerificationStatus.FALSE,
            confidence=ConfidenceLevel.HIGH,
            severity=SeverityLevel.S2_MATERIALLY_WRONG,
            source_ids=["S01"],
            explanation="A PNAD Contínua do IBGE registrou taxa de 6.8%.",
            proposed_fix="A taxa de desemprego ficou em 6.8% segundo o IBGE.",
        )
    ],
    sources=[
        EvidenceSource(
            id="S01",
            name="IBGE - PNAD Contínua",
            url="https://www.ibge.gov.br",
            tier=SourceTier.TIER_2,
            accessed_date="2026-10-31",
            contribution="Dados oficiais da taxa de desocupação.",
        )
    ],
)

# Renderizar markdown profissional
markdown_output = generate_markdown_report(report)
print(markdown_output)
```

---

## 🧪 Testes Automatizados

Para executar os testes de conformidade, estrutura e integridade de scripts:

```bash
uv run pytest tests/test_fact_check.py
```
