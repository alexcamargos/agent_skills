# Referência: Conventional Commits v1.0.0 (pt-BR) e Higiene

## Sumário

- [Gramática da Especificação](#gramática-da-especificação)
- [Correlação com Versionamento Semântico](#correlação-com-versionamento-semântico)
- [Exemplos de Mensagens em Português do Brasil](#exemplos-de-mensagens-em-português-do-brasil)
- [Mudanças que Quebram Compatibilidade](#mudanças-que-quebram-compatibilidade)
- [Checklist de Higiene e `.gitignore`](#checklist-de-higiene-e-gitignore)

---

## Gramática da Especificação

Baseado integralmente em
[Conventional Commits v1.0.0 (pt-BR)](https://www.conventionalcommits.org/pt-br/v1.0.0/):

```text
<tipo>[escopo opcional][!]: <descrição>

[corpo opcional]

[rodapé(s) opcional(is)]
```

Regras normativas principais:

1. Todo commit inicia com um `<tipo>` em minúsculas, seguido de escopo opcional
   entre parênteses, `!` opcional para quebra de compatibilidade e `: `
   obrigatório (dois-pontos seguidos de exatamente um espaço).
2. A `<descrição>` resume a alteração em modo imperativo direto, sem ponto
   final.
3. O corpo opcional começa após uma linha em branco e pode conter vários
   parágrafos explicando o motivo da mudança.
4. Cada rodapé opcional começa após uma linha em branco no formato
   `<Token>: <valor>` ou `<Token> #<valor>`. Tokens de múltiplas palavras usam
   hífen (`Reviewed-by`, `Co-authored-by`), com a única exceção oficial de
   `BREAKING CHANGE`.

---

## Correlação com Versionamento Semântico

| Sinal no Commit | Incremento SemVer |
| :--- | :--- |
| `fix` | `PATCH` (correção compatível) |
| `feat` | `MINOR` (nova funcionalidade compatível) |
| `!` no cabeçalho ou rodapé `BREAKING CHANGE:` | `MAJOR` (incompatível com versões anteriores) |
| `test`, `docs`, `chore`, `refactor`, `perf`, `ci`, `data` | Sem incremento obrigatório, salvo se acompanhados de `!` ou `BREAKING CHANGE:` |

---

## Exemplos de Mensagens em Português do Brasil

### Bons exemplos (imperativo, curto e específico)

```text
feat(validator): validar limite de 500 linhas no corpo de skills
fix(cli): retornar codigo 1 quando pasta de skills nao existir
test(auditor): cobrir deteccao de credenciais em arquivos markdown
docs(readme): documentar execucao da suite via uv
chore(gitignore): ignorar diretorios scratch e caches locais
refactor(parser): extrair separacao de frontmatter para funcao auxiliar
perf(scanner): compilar expressoes regulares na carga do modulo
ci(github): adicionar etapa de verificacao com ruff e pytest
data(schema): definir contrato de colunas da camada processed
```

### Formas a evitar

- Tempo passado ou vago: `fix: corrigido bug`, `chore: ajustes gerais`.
- Mistura de responsabilidades: `feat: adiciona validador, testes e atualiza readme`.
- Assunto longo demais ou encerrado com ponto final: `feat(api): adiciona suporte completo ao novo endpoint de faturas mensais.`

---

## Mudanças que Quebram Compatibilidade

Use `!` após o tipo/escopo, o rodapé `BREAKING CHANGE:`, ou ambos quando quiser
destacar a migração necessária:

```text
feat(cli)!: exigir flag explicita para modo remoto

O modo remoto deixou de ser acionado por padrao para evitar chamadas de rede
inesperadas em ambientes isolados.

BREAKING CHANGE: informe --mode remote ou --mode both para executar a
varredura remota.
```

---

## Checklist de Higiene e `.gitignore`

Entradas recomendadas para manter o repositório limpo e livre de vazamentos:

```gitignore
# Dados e experimentos descartaveis
data/
scratch/

# Variaveis de ambiente e credenciais locais
.env
.env.*
!.env.example
*.pem
*.key

# Caches, ambientes virtuais e binarios gerados
__pycache__/
*.py[cod]
.pytest_cache/
.ruff_cache/
.mypy_cache/
.venv/
node_modules/
dist/
build/
```
