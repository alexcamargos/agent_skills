# Git Commit Flow

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **Git Commit Flow** padroniza a criação de commits locais em um fluxo enxuto, determinístico e agnóstico de plataforma: inspeção obrigatória do diff, bloqueio de arquivos sensíveis ou gerados, agrupamento atômico e mensagens no padrão [Conventional Commits v1.0.0 (pt-BR)](https://www.conventionalcommits.org/pt-br/v1.0.0/).

---

## Princípios Operacionais

1. **Inspeção Antes do Stage:** executa `git status --short` e `git diff` antes de qualquer `git add`, vedando staging cego (`git add .` ou `git add -A`).
2. **Higiene Obrigatória:** bloqueia o versionamento de `data/`, `scratch/`, `.env`, credenciais, binários e caches gerados, alertando quando faltam regras no `.gitignore`.
3. **Commits Atômicos:** divide alterações em lotes coesos com a menor quantidade possível de arquivos (preferencialmente 1 a 2 por commit).
4. **Conventional Commits (pt-BR):** aplica `<tipo>(<escopo>): <descrição>` em português do Brasil, modo imperativo, direto e curto, com os tipos canônicos `feat`, `fix`, `test`, `docs`, `chore`, `refactor`, `perf`, `ci` e `data`.
5. **Sem Push Automático:** nunca executa `git push` sem pedido explícito; ao final, exibe o `git log` resumido e confirma o estado remanescente do workspace.

---

## Fluxo de Execução

```mermaid
flowchart TD
    A["1. git status --short + git diff"] --> B["2. Portão de Higiene e .gitignore"]
    B --> C["3. Agrupamento Atômico (1-2 arquivos)"]
    C --> D["4. git add + Conventional Commit (pt-BR)"]
    D --> E{"Restam lotes elegíveis?"}
    E -->|Sim| C
    E -->|Não| F["5. git log resumido + git status --short (sem push automático)"]
```

---

## Como Utilizar

Acione a skill ao finalizar mudanças locais que precisam virar commits limpos e rastreáveis:

```markdown
/commit Organize minhas alterações locais em commits atômicos no padrão Conventional Commits.
```

```markdown
Faça o commit das alterações pendentes separando código, testes e documentação, sem dar push.
```

---

## Estrutura de Arquivos da Skill

- [`SKILL.md`](SKILL.md): protocolo operacional em 5 etapas consumido pelo agente.
- [`references/conventional-commits-ptbr.md`](references/conventional-commits-ptbr.md): gramática normativa v1.0.0, correlação SemVer, exemplos pt-BR e checklist de `.gitignore`.
- [`evals.json`](evals.json): cenários comportamentais positivos e negativos de disparo.
