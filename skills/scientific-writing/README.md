# Scientific Writing

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **Scientific Writing** é uma solução especializada em redação, revisão e refinamento técnico-científico voltada a Trabalhos de Conclusão de Curso (TCC), dissertações de mestrado, teses de doutorado e artigos acadêmicos.

Ela combina a eliminação sistemática de maneirismos e vícios de inteligência artificial (fundamentada na skill `humanizer`) com a subordinação irrestrita às convenções da metodologia científica, norma culta da língua portuguesa e fidelidade às fontes consultadas.

---

## Princípio de Subordinação e Prevalência Científica

A des-sintetização textual pura preconiza fluidez coloquial, encurtamento drástico e eliminação agressiva de ressalvas. No entanto, no ambiente acadêmico:
- **A validade metodológica e a precisão conceitual se sobrepõem à informalidade estética.**
- Em todo e qualquer ponto de atrito entre a humanização genérica e o método científico, **as regras da redação técnico-científica prevalecem integralmente**.

| Conflito Estilístico | Abordagem do Humanizer Genérico | Regra Científica Aplicada (Prevalece) |
| :--- | :--- | :--- |
| **Hedging / Cautela** | Elimina qualificadores e afirma categoricamente. | **Mantém a cautela epistêmica proporcional à evidência empírica.** |
| **Vocabulário** | Varia sinônimos para aumentar perplexidade. | **Padroniza e preserva o termo técnico exato.** |
| **Tom e Registro** | Permite informalidade e primeira pessoa solta. | **Exige norma culta, objetividade e voz impessoal/institucional.** |
| **Conectivos** | Corta transições explícitas em prol do fluxo tácito. | **Preserva conectivos de subordinação lógica e dedutiva.** |
| **Formatação** | Achata o texto desmanchando listas e tópicos. | **Permite enumerações e tabelas metodológicas funcionais.** |
| **Conclusão** | Corta sem síntese no último dado. | **Confronta os achados com os objetivos e aponta limites reais.** |

---

## Os Quatro Pilares do Trabalho Técnico-Científico

1. **Objetividade, Concisão e Fácil Compreensão:** Ordem direta de pensamento, eliminação de prolixidade e comunicação de alta densidade sem pedantismo.
2. **Norma Culta da Língua Portuguesa:** Concordância verbal e nominal segundo os padrões gramaticais vigentes e o Novo Acordo Ortográfico.
3. **Conformidade Temporal e Terminologia Padronizada:** Uso rigoroso de pretérito perfeito para métodos/resultados próprios, presente para leis/teorias consagradas e modais para trabalhos futuros.
4. **Coerência Argumentativa e Fidelidade Estrita às Fontes:** Rastreabilidade absoluta da literatura, distinção límpida entre dados citados e inferências autorais, e combate total a alucinações bibliográficas.

---

## Estrutura da Skill

```text
skills/scientific-writing/
├── SKILL.md                                        # Instrução operacional mestra
├── README.md                                       # Visão geral e especificação
├── references/                                     # Manuais de aprofundamento
│   ├── academic_style_tcc_guidelines.md            # Guia de estilo, gramática e tempos verbais
│   ├── ai_academic_cliches_catalog.md              # Catálogo de vícios de IA e correções
│   ├── scientific_vs_humanizer_conflicts.md        # Matriz detalhada de resolução de conflitos
│   └── source_fidelity_and_citations.md            # Integridade de fontes e normas de citação
└── scripts/                                        # Utilitários de diagnóstico
    ├── __init__.py
    ├── models.py                                   # Modelos Pydantic fortemente tipados
    └── diagnostic_scanner.py                       # Scanner heurístico de vícios acadêmicos
```

---

## Como Utilizar

### Revisão de Seção de TCC ou Artigo

```markdown
/scientific-writing Revise a seção de Metodologia abaixo, garantindo objetividade, tempos verbais no pretérito, fidelidade conceitual e eliminando vícios de IA:
[cole o trecho aqui]
```

### Análise Diagnóstica Automatizada via Script

O módulo Python em `scripts/diagnostic_scanner.py` pode ser acionado programaticamente para avaliar rascunhos:

```python
from diagnostic_scanner import AcademicDiagnosticScanner
from models import AcademicSectionType

report = AcademicDiagnosticScanner.scan_text(
    texto_rascunho, section_type=AcademicSectionType.RESULTS
)
print(report.model_dump_json(indent=2))
```

---

## Referências e Inspirações

Esta implementação foi estruturada a partir da análise comparativa e síntese de:
- [rcs-skills-academicas/skills/escritaacademica](https://github.com/cardososampaio/rcs-skills-academicas/tree/main/skills/escritaacademica) (Rafael Cardoso Sampaio)
- [manus-skills/scientific-writing-reviewer](https://github.com/elecktralee/manus-skills/blob/main/scientific-writing-reviewer%20(2).skill)
- Diretrizes da skill [`humanizer`](../humanizer/SKILL.md)
