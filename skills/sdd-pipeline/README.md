# Sdd Pipeline

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

Orquestra o ciclo de desenvolvimento orientado por especificações (Plan, Test, Implement, Review, Verify, Remember, Improve) em fatias verticais com TDD estrito, portões factuais pré-edição e verificação determinística.

Esta skill é **autocontida** e agnóstica de plataforma: opera sobre documentos versionados no repositório (`docs/spec.md`, `docs/tasks.md`, `AGENTS.md`) e uma CLI determinística em biblioteca padrão Python 3.10+, sem depender de plugins ou serviços externos.

---

## Especificação e Recursos

- [`SKILL.md`](./SKILL.md): protocolo operacional completo das 7 fases, matriz de recursos internos e formato de saída.
- [`references/gates-and-review-checklists.md`](./references/gates-and-review-checklists.md): protocolos Search-First, Contract-First, Portão Factual Pré-Edição, critérios de TDD, checklist de segurança/saúde estrutural, evidência de verificação e hook Git local opcional.
- [`references/living-docs-and-improve.md`](./references/living-docs-and-improve.md): governança de documentação viva, memória durável versionada no repositório, template de padrões transferíveis e critérios de destilação para `AGENTS.md`.
- [`scripts/sdd_gate_cli.py`](./scripts/sdd_gate_cli.py): CLI determinística em Python 3.10+ (stdlib) com subcomandos `preflight`, `impact` e `diff-guard`.

## Uso Rápido da CLI Auxiliar

```bash
# Fase 1 (PLAN): validar artefatos obrigatórios e listar próxima fatia [ ]
uv run python skills/sdd-pipeline/scripts/sdd_gate_cli.py preflight .

# Fase 1 (PLAN): coletar importadores, símbolos públicos e duplicatas antes de editar
uv run python skills/sdd-pipeline/scripts/sdd_gate_cli.py impact . src/app/service.py

# Fases 4 e 5 (REVIEW / VERIFY): auditar higiene, segredos, debug residual e saúde no diff Git
uv run python skills/sdd-pipeline/scripts/sdd_gate_cli.py diff-guard .
```

## Composições Opcionais

Quando disponíveis no ambiente, o `sdd-pipeline` compõe naturalmente com skills irmãs deste repositório sem exigir nenhuma delas como pré-requisito: `grill-me` (Fase 1), `ml-modeling-lifecycle` (Fases 1, 2, 3 e 5 em projetos de ML), `python-quality-audit` (Fases 2, 3, 4 e 5), `api-impl-modularization` e `data-project-architecture` (Fase 3) e `git-commit-flow` (Fase 7).
