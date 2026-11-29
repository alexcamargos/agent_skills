---
name: git-commit-flow
description: >-
  Conduz o fluxo determinístico de inspeção, higiene de staging, agrupamento
  atômico e criação de commits no padrão Conventional Commits v1.0.0 em
  português do Brasil. Use quando o usuário pedir para commitar alterações,
  organizar diffs em commits atômicos, aplicar commits semânticos ou executar
  /commit.
---

# Git Commit Flow

Padroniza o ciclo completo de criação de commits Git com inspeção prévia do
repositório, bloqueio de arquivos sensíveis ou gerados, fatiamento atômico e
mensagens em conformidade com o padrão
[Conventional Commits v1.0.0 (pt-BR)](https://www.conventionalcommits.org/pt-br/v1.0.0/).

Este fluxo é agnóstico de plataforma e opera exclusivamente por comandos Git
padrão no terminal. Ele cobre apenas a preparação e a criação local de commits;
operações remotas ou reescrita de histórico ficam fora de escopo salvo ordem
expressa do usuário.

---

## Quando Usar

- O usuário pede para commitar alterações locais, criar commits semânticos ou
  usar `/commit`.
- Há múltiplas modificações misturadas no workspace que precisam ser divididas
  em commits atômicos e coesos.
- É necessário revisar higiene de arquivos antes do `git add` para evitar
  versionar dados, artefatos descartáveis ou credenciais.

## Quando Não Usar

- O usuário quer apenas uma sugestão de mensagem de commit sem executar
  `git add` nem `git commit`.
- A tarefa envolve abrir Pull Request, fazer `rebase`, `squash`, `cherry-pick`,
  `git commit --amend` em commits já publicados ou reescrever histórico remoto.
- O pedido é uma dúvida conceitual sobre Git que não envolve commitar arquivos
  do repositório atual.

---

## Metodologia Passo a Passo

Execute as cinco etapas na ordem exata, sem pular inspeções.

### 1. Inspecionar o estado e o diff antes de qualquer `git add`

1. Rode `git status --short` para listar arquivos modificados, adicionados,
   removidos e não rastreados.
2. Se não houver alterações pendentes, informe ao usuário e encerre o fluxo.
3. Inspecione as diferenças reais antes de planejar o stage:
   - `git diff` para alterações ainda fora do índice;
   - `git diff --cached` se já houver arquivos previamente no stage;
   - leitura direta de arquivos novos relevantes para entender o propósito de
     cada mudança.
4. Nunca rode `git add .`, `git add -A` ou `git add --all` às cegas.

### 2. Aplicar portão obrigatório de higiene

Antes de adicionar qualquer caminho ao stage, classifique cada arquivo listado
em `git status --short`. Bloqueie o stage dos seguintes itens:

- **Dados e experimentos:** `data/`, `scratch/`, dumps, datasets ou saídas
  analíticas não versionáveis.
- **Segredos e configuração local:** `.env`, `.env.*` (exceto modelos seguros
  como `.env.example`), chaves privadas (`*.pem`, `*.key`), certificados e
  arquivos de credenciais.
- **Binários e caches gerados:** `__pycache__/`, `.pytest_cache/`,
  `.ruff_cache/`, `.mypy_cache/`, `.venv/`, `node_modules/`, `dist/`, `build/`,
  `*.pyc`, `*.whl`, `*.sqlite`, `*.db` e artefatos compilados.

Procedimento em caso de bloqueio:

1. Exclua explicitamente esses arquivos de qualquer comando `git add`.
2. Verifique o `.gitignore` do repositório. Se algum caminho bloqueado aparecer
   como não rastreado por falta de regra no `.gitignore`, alerte o usuário
   informando quais entradas devem ser adicionadas (e só edite o `.gitignore` se
   isso fizer parte do escopo combinado).
3. Se um arquivo sensível já estiver no stage, remova-o com
   `git restore --staged <caminho>` antes de prosseguir.
4. Se apenas arquivos bloqueados existirem no workspace, interrompa o fluxo e
   reporte o bloqueio sem criar commits.

### 3. Agrupar alterações em commits atômicos

Separe os arquivos elegíveis em lotes mínimos e coesos:

1. **Granularidade:** prefira **1 a 2 arquivos** por commit. Só agrupe mais
   arquivos no mesmo commit quando forem inseparáveis para manter o build ou o
   contrato íntegro (por exemplo, um novo módulo acompanhado de seu `__init__.py`
   ou renomeação sincronizada).
2. **Separação por responsabilidade:** não misture código de produção com
   documentação não relacionada, nem correções de bug com refatorações
   estruturais ou ajustes de CI.
3. **Mudanças misturadas no mesmo arquivo:** quando um único arquivo contiver
   alterações independentes e o ambiente permitir stage seletivo, separe por
   hunk ou comunique claramente o motivo caso precisem seguir juntos.
4. **Ordem lógica:** quando houver dependência entre lotes, commite primeiro a
   base (código/contrato), depois os testes correspondentes e por fim a
   documentação ou ajustes auxiliares.

### 4. Redigir e executar cada commit em Conventional Commits (pt-BR)

Para cada lote atômico, faça `git add <arquivo1> [<arquivo2>]`, confirme o
conteúdo no índice com `git diff --cached --stat` e execute `git commit`.

Formato obrigatório segundo
[Conventional Commits v1.0.0](https://www.conventionalcommits.org/pt-br/v1.0.0/):

```text
<tipo>(<escopo>): <descrição>

[corpo opcional]

[rodapé(s) opcional(is)]
```

Tipos canônicos aceitos neste fluxo:

| Tipo | Finalidade | Impacto SemVer |
| :--- | :--- | :--- |
| `feat` | Nova funcionalidade ou capacidade | MINOR |
| `fix` | Correção de defeito ou comportamento incorreto | PATCH |
| `test` | Adição ou ajuste de testes automatizados | Nenhum |
| `docs` | Documentação, guias, READMEs ou comentários | Nenhum |
| `chore` | Manutenção, dependências, configuração ou higiene | Nenhum |
| `refactor` | Reestruturação sem alterar comportamento externo | Nenhum |
| `perf` | Melhoria mensurável de desempenho | PATCH / Nenhum |
| `ci` | Pipelines, workflows e automação de integração | Nenhum |
| `data` | Schemas, contratos de dados ou metadados de pipeline | Conforme contrato |

Regras de redação da linha de assunto:

- **Idioma e modo verbal:** português do Brasil, modo imperativo, direto e
  curto (ex.: `adicionar`, `corrigir`, `remover`, `atualizar`, `validar`).
- **Escopo:** substantivo curto em minúsculas identificando o módulo, pacote ou
  área afetada (ex.: `feat(validator):`, `fix(cli):`, `test(auth):`). Omita o
  escopo apenas quando a mudança atingir o repositório de forma transversal.
- **Descrição:** letras minúsculas no início (salvo siglas), sem ponto final e
  com até 72 caracteres na linha inteira.
- **Breaking changes:** marque com `!` antes dos dois-pontos
  (`feat(api)!: remover rota legada v1`) e/ou inclua o rodapé
  `BREAKING CHANGE: <descrição da quebra e migração>` (impacto MAJOR).
- **Corpo e rodapés:** opcionais; use apenas quando o motivo técnico, o impacto
  ou a referência de issue não forem evidentes pelo assunto.

Consulte [references/conventional-commits-ptbr.md](references/conventional-commits-ptbr.md)
para a gramática completa, exemplos de rodapés e tabela de verbos.

### 5. Validar localmente e encerrar sem push automático

1. **Nunca execute `git push`** automaticamente. Só envie commits ao remoto se
   o usuário pedir explicitamente nessa solicitação (ou confirmar depois).
2. Ao concluir todos os lotes, execute:
   - `git log -n <N> --oneline` (onde `<N>` é a quantidade de commits criados);
   - `git status --short` para confirmar se restou algum arquivo pendente,
     bloqueado ou fora do escopo.
3. Entregue o resumo final no formato padronizado abaixo.

---

## Regras e Boas Práticas

- **Zero stage cego:** jamais use `git add .` ou `git add -A` antes de auditar
  cada caminho.
- **Zero vazamento no histórico:** arquivos de `data/`, `scratch/`, `.env`,
  credenciais, binários e caches nunca entram em commit.
- **Zero alteração destrutiva silenciosa:** nunca execute `--amend`, `reset --hard`,
  `checkout --` ou `push --force` sem instrução explícita do usuário.
- **Respeito a hooks locais:** não use `--no-verify` para contornar linters ou
  hooks pre-commit; se um hook falhar, corrija a causa e refaça o commit.
- **Fidelidade factual:** descreva na mensagem apenas o que consta no `git diff`
  real do lote.

---

## Formato de Saída

Ao finalizar o fluxo, apresente um relatório objetivo contendo:

```markdown
### Commits Criados
- `<hash-curto>` `<tipo>(<escopo>): <descrição>` — `<arquivo1>`, `<arquivo2>`

### Higiene e Alertas
- Arquivos bloqueados do stage: `<lista ou "Nenhum">`
- Entradas ausentes no `.gitignore`: `<lista ou "Nenhuma">`

### Estado Remanescente
- `git status --short`: `<limpo ou lista do que permaneceu pendente e o motivo>`
- Push remoto: não executado (execute apenas sob pedido explícito).
```
