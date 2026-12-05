# Escopo

Este repositório reúne as skills que uso no dia a dia com LLMs e agentes autônomos, com foco em engenharia de software, arquitetura de dados e ML, escrita técnica e acadêmica, raciocínio analítico e interface web. É um repositório curado: ideias são bem-vindas, e cada proposta é avaliada pelos critérios abaixo.

Issues servem para acompanhar mudanças nas skills e nas ferramentas de validação do repositório. Dúvidas e conversas gerais pertencem ao [GitHub Discussions](https://github.com/alexcamargos/agent_skills/discussions).

## O critério

Uma issue de sugestão ou feedback permanece aberta apenas se atender **aos dois** requisitos:

1. **Falha observada.** Descreve algo que deu errado em uma sessão real: o que foi executado, o que a skill fez e o que era esperado. Melhorias hipotéticas ("seria melhor se...") não passam nesse filtro.
2. **Alinhamento à filosofia e às regras do repositório.** Não contraria nenhum item listado em [Já decidido](#já-decidido), não introduz opção de configuração, ramificação presa a um único harness ou ajuste feito para o fluxo de uma pessoa só. Esse tipo de personalização pertence ao seu próprio `AGENTS.md` / `CLAUDE.md` ou a um fork deste repositório.

O tamanho da mudança não altera a régua. Uma correção de uma palavra e uma reescrita completa enfrentam o mesmo critério. Reações e comentários "+1" não contam na avaliação.

## Por área

- **`skills/<nome-da-skill>/`:** aplica-se o critério acima. O repositório adota estritamente arquitetura plana (um diretório por skill diretamente em `skills/`), sem subpastas temáticas como `engineering/`, `productivity/` ou `misc/`. Toda alteração deve continuar passando na validação de contrato (`SKILL.md` com frontmatter válido, corpo de até 500 linhas, caminhos relativos com `/` e `evals.json` balanceado) e na auditoria de segurança.
- **`src/agent_skills/` e `tests/`:** aplica-se o critério acima para correções ou evoluções no validador, na CLI e na auditoria. O código segue PEP 8, docstrings no padrão Google, gerenciamento exclusivo via Astral `uv`, testes em `pytest` com `pytest-mock` (sem `unittest`) e tratamento explícito de exceções.
- **Novas skills:** propostas e contribuições externas são encerradas por padrão. Se o comportamento puder ser composto a partir de skills já existentes ou fugir do foco do repositório, não vira uma nova skill. Adições incorporadas à curadoria seguem obrigatoriamente o modelo de [`docs/SKILL_TEMPLATE.md`](./docs/SKILL_TEMPLATE.md), a estrutura plana e todas as verificações automatizadas do CI.

## Já decidido

Decisões já fechadas como fora de escopo. Leia antes de abrir uma issue:

- **Subpastas por categoria dentro de `skills/`.** A topologia plana é obrigatória e validada automaticamente por [`src/agent_skills/validator.py`](./src/agent_skills/validator.py).
- **Acoplamento a um único modelo ou harness.** As skills são agnósticas de plataforma. Nomes com palavras reservadas (`claude`, `anthropic`) e instruções exclusivas de uma ferramenta proprietária são rejeitados.
- **Caminhos locais ou no formato Windows.** Links `file:///` e separadores com barra invertida (`\`) quebram a portabilidade e falham na validação automática.
- **Skills fora do contrato técnico e de segurança.** Corpos de `SKILL.md` acima de 500 linhas, ausência de `evals.json` (mínimo de 3 casos positivos e 1 negativo), falhas em `uv run ruff check .`, `uv run pytest`, `uv run agent-skills validate` ou `uv run agent-skills audit` bloqueiam o aceite.
- **Dados sintéticos ou mockados em fluxos reais.** Mocks e dados artificiais ficam restritos a `tests/`. Scripts e procedimentos das skills operam sobre dados reais e verificáveis, salvo exceção expressa declarada pelo usuário.
- **Opções de configuração e ajustes individuais.** Preferências de fluxo pessoal pertencem ao `AGENTS.md` / `CLAUDE.md` local ou a um fork.
- **Dependências e testes fora da stack do projeto.** O ambiente usa `uv` com `pyproject.toml`, `pytest` e `pytest-mock`. Alternativas baseadas em `pip` avulso ou `unittest` não entram.

## Issues pouco claras

Uma issue que não possa ser avaliada pelo critério acima recebe uma rodada de perguntas e o rótulo `needs-info`. Sem resposta de quem a abriu em 14 dias, ela é fechada. Rejeições são encerradas como "not planned".
