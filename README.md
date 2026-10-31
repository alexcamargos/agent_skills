# Agent Skills Hub

Repositório pessoal para criação, curadoria e organização de **skills para modelos de linguagem (LLMs)** e agentes autônomos, com foco em direcionamento analítico, metodologia e inteligência de dados.

---

## 🏛️ Topologia e Regra de Estrutura

Este repositório adota estritamente uma arquitetura plana (**Flat**):

```text
skills/
├── analytical-problem-framing/
│   ├── SKILL.md
│   └── references/         # (opcional) guias, checklists e schemas
└── data-insight-auditor/
    ├── SKILL.md
    └── scripts/            # (opcional) scripts deterministas
```

- **Flat:** exatamente um diretório por skill (`skills/<skill-name>/`).
- **Padrão Canônico:** cada diretório possui obrigatoriamente um arquivo `SKILL.md` contendo o cabeçalho YAML (*frontmatter*) com `name` e `description`.
- **Foco Dedicado:** repositório voltado exclusivamente para bases de conhecimento e skills acionáveis por LLMs/agentes.

---

## 📋 Especificação do `SKILL.md`

Todo arquivo `SKILL.md` deve iniciar com um bloco YAML delimitado:

```markdown
---
name: nome-da-skill
description: >-
  Descricao clara e objetiva do que a skill faz e quando o agente
  ou LLM deve ativa-la.
---

# Nome da Skill

## Contexto e Objetivo
...

## Instrucoes e Workflow Passo a Passo
...
```

---

## 🚀 Ferramental e Testes de Validação

O projeto utiliza **Astral `uv`** e **pytest** para validar a conformidade de todas as skills.

### Instalar dependências e rodar a suíte de testes:

```bash
# Executar a bateria de testes unitarios
uv run pytest
```
