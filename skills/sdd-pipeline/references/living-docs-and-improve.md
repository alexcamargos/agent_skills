# Governança de Documentação Viva e Meta-Aprendizado

Guia operacional autocontido para as Fases 6 (`REMEMBER`) e 7 (`IMPROVE`) do protocolo `sdd-pipeline`, usando exclusivamente arquivos versionados no próprio repositório.

## Sumário

- [1. Governança de Documentação Viva (Fase 6)](#1-governança-de-documentação-viva-fase-6)
- [2. Memória Durável Versionada no Repositório](#2-memória-durável-versionada-no-repositório)
- [3. Meta-Aprendizado e Padrões Transferíveis (Fase 7)](#3-meta-aprendizado-e-padrões-transferíveis-fase-7)
- [4. Critérios de Destilação de Regras para AGENTS.md](#4-critérios-de-destilação-de-regras-para-agentsmd)
- [5. Encerramento da Fatia e Higiene de Contexto](#5-encerramento-da-fatia-e-higiene-de-contexto)

---

## 1. Governança de Documentação Viva (Fase 6)

Documentação apodrece quando mistura contratos, status operacional, regras permanentes e histórico no mesmo arquivo. O `sdd-pipeline` separa responsabilidades em quatro papéis explícitos:

| Papel | Arquivo Canônico | O Que Contém | Quando Atualizar |
| :--- | :--- | :--- | :--- |
| **Contrato (Spec)** | `docs/spec.md` | Regras de negócio, contratos de API/CLI, schemas, invariantes e critérios de aceite. | Sempre que a implementação revelar ou refinar um detalhe de contrato. |
| **Status (Plano)** | `docs/tasks.md` | Checklist ordenado `[ ]` / `[x]` de fatias verticais atômicas e dependências entre fatias. | Ao final de cada fatia concluída (marcar `[x]` e registrar tarefas descobertas). |
| **Constituição (Regras)** | `AGENTS.md` | Convenções técnicas, comandos de verificação, restrições arquiteturais e regras preventivas. | Apenas quando um atrito gerar regra durável e recorrente (Fase 7). |
| **Histórico (Decisões)** | `docs/decisions.md` (ou seção `## Histórico de Decisões` em `docs/tasks.md`) | Decisões arquiteturais relevantes, trade-offs escolhidos e itens removidos intencionalmente. | Somente quando houver decisão estrutural ou remoção que não deva ser recriada. |

### Regras de Governança

1. **Inspecione antes de criar:** adote arquivos já existentes no repositório antes de criar documentos duplicados.
2. **Atualize apenas o papel afetado:** se a fatia não mudou regras globais, não edite `AGENTS.md`.
3. **Documentação como evidência sincronizada:** se o código e `docs/spec.md` divergirem, alinhe ambos no mesmo ciclo antes do commit.
4. **Registro de remoções intencionais:** quando um componente ou comportamento for removido de propósito, registre o motivo no histórico de decisões para impedir que agentes futuros o recriem por engano.

---

## 2. Memória Durável Versionada no Repositório

Para manter continuidade entre sessões e entre diferentes agentes sem depender de cofres externos, bancos locais proprietários ou servidores MCP adicionais:

1. **Estado do trabalho:** `docs/tasks.md` é a fonte única de progresso (o que está `[x]`, qual a próxima fatia `[ ]` e eventuais bloqueios).
2. **Decisões técnicas:** registre decisões com impacto durável no formato compacto abaixo em `docs/decisions.md` (ou na seção de decisões de `docs/tasks.md`):

```markdown
### YYYY-MM-DD — Título curto da decisão
- **Contexto:** problema ou restrição encontrada na fatia.
- **Decisão:** abordagem escolhida.
- **Alternativas descartadas:** opções avaliadas e por que saíram.
- **Consequência:** regra ou limite que as próximas fatias devem respeitar.
```

3. **Portabilidade total:** todo o contexto crítico fica em Markdown legível, revisável em Pull Request e disponível para qualquer agente que leia o repositório.

---

## 3. Meta-Aprendizado e Padrões Transferíveis (Fase 7)

Ao concluir a Fase 6, analise a execução da fatia buscando atritos concretos (erros de tipagem repetidos, falhas de importação, comandos quebrados, ambiguidades de contrato ou ciclos extras de depuração).

### Três Regras do Registro de Aprendizado

1. **Falhas valem mais que celebrações:** não registre um diário de conquistas ("implementei o endpoint X com sucesso"). Registre apenas o que causou fricção, retrabalho ou risco real.
2. **Causa raiz acima do sintoma:** identifique o pressuposto ou lacuna de regra que permitiu o erro acontecer.
3. **Transferibilidade obrigatória:** o aprendizado só merece registro se puder orientar uma fatia futura sem depender da memória específica da sessão atual.

### Template de Padrão Transferível

```markdown
## [Título do padrão preventivo, não do evento]
- **Contexto:** em qual tipo de tarefa ou módulo o atrito ocorreu.
- **Causa raiz:** motivo técnico objetivo da falha ou retrabalho.
- **Padrão preventivo:** instrução acionável e verificável para as próximas fatias.
```

Se a fatia rodou sem fricções relevantes, registre explicitamente **"Nenhum atrito recorrente identificado nesta fatia"** e siga para o commit — não invente regras artificiais.

---

## 4. Critérios de Destilação de Regras para AGENTS.md

Nem todo aprendizado pertence a `AGENTS.md`. Promova uma regra para `AGENTS.md` somente quando atender aos quatro filtros abaixo:

| Critério | Pergunta de Controle |
| :--- | :--- |
| **Recorrência ou alto impacto** | O problema pode se repetir em outras fatias ou causar regressão cara? |
| **Verificabilidade** | Um agente ou linter consegue conferir objetivamente se a regra foi seguida? |
| **Escopo do projeto** | A regra vale para o repositório como um todo (e não apenas para um detalhe isolado de uma função)? |
| **Sem duplicidade** | A orientação ainda não existe em `AGENTS.md` (se já existir, refine a regra existente em vez de duplicar)? |

### Ações Permitidas em AGENTS.md

- **Anexar:** adicionar regra curta e imperativa na seção correspondente quando o tema for novo.
- **Refinar:** tornar mais precisa uma regra já existente que deixou margem para erro.
- **Não inflar:** manter `AGENTS.md` direto e objetivo; remova regras obsoletas quando a arquitetura mudar.

---

## 5. Encerramento da Fatia e Higiene de Contexto

1. **Commit atômico:** organize a entrega em commits mínimos e coesos seguindo o padrão Conventional Commits do projeto (compondo com a skill local `git-commit-flow` quando disponível).
2. **Sem push implícito:** não execute `git push` automaticamente salvo pedido explícito do usuário.
3. **Renovação de contexto:** antes de iniciar a próxima fatia em `docs/tasks.md`, sintetize o estado fechado (fatia concluída, arquivos alterados, próxima fatia `[ ]`) e encerre o ciclo atual com contexto limpo para o próximo `PLAN`.
