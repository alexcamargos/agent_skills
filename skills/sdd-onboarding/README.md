# Sdd Onboarding

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

Conduz engenharia reversa segura e onboarding de projetos legados (*brownfield*) em Python e stack Web (HTML, CSS, JS/TS e frameworks comuns) para o fluxo de desenvolvimento guiado por especificações (SDD), entregando `AGENTS.md`, `docs/spec.md`, `docs/tasks.md` e `docs/decisions.md` prontos para handoff à `sdd-pipeline`.

Esta skill é **autocontida** e agnóstica de plataforma: usa uma CLI determinística em biblioteca padrão Python 3.10+ para reconhecimento somente-leitura, auditoria de rastreabilidade código ↔ especificação e validação de handoff SDD.

---

## Especificação e Recursos

- [`SKILL.md`](./SKILL.md): protocolo operacional das 5 fases (`RECON`, `SCOPE`, `EXTRACT`, `PIN`, `BOOTSTRAP & HANDOFF`), regras inegociáveis e formato de saída.
- [`references/extraction-rubric.md`](./references/extraction-rubric.md): rubrica de confiança (`[ALTA]`, `[MEDIA]`, `[BAIXA]`), lentes de extração para Python e stack Web e templates dos artefatos SDD.
- [`references/characterization-testing.md`](./references/characterization-testing.md): critérios de fatiamento incremental (*Strangler Fig*) e receitas práticas de testes de caracterização em Python (`pytest`) e Web (Vitest/Jest/Testing Library/Playwright).
- [`scripts/sdd_onboarding_cli.py`](./scripts/sdd_onboarding_cli.py): CLI determinística em Python 3.10+ (stdlib) com subcomandos `inventory`, `verify-traceability` e `handoff-check`.

## Uso Rápido da CLI Auxiliar

```bash
# Fase 1 (RECON): inventário somente-leitura de stacks Python/Web, entrypoints e hotspots
uv run python skills/sdd-onboarding/scripts/sdd_onboarding_cli.py inventory .

# Fase 5 (BOOTSTRAP): validar referências arquivo:linha e tags de confiança em docs/spec.md
uv run python skills/sdd-onboarding/scripts/sdd_onboarding_cli.py verify-traceability .

# Fase 5 (HANDOFF): confirmar prontidão dos artefatos SDD para a sdd-pipeline
uv run python skills/sdd-onboarding/scripts/sdd_onboarding_cli.py handoff-check .
```

## Composições Opcionais

O `sdd-onboarding` funciona de forma autônoma e entrega o repositório pronto para a [`sdd-pipeline`](../sdd-pipeline/SKILL.md). Quando necessário, pode compor com `grill-me` na Fase 4 para resolver lacunas de baixa confiança com o mantenedor.
