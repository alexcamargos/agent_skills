# Portões Fatuais, Review de Segurança e Verificação Determinística

Guia operacional autocontido para as Fases 1 (`PLAN`), 2 (`TEST`), 4 (`REVIEW`) e 5 (`VERIFY`) do protocolo `sdd-pipeline`.

## Sumário

- [1. Protocolo Search-First e Contract-First (Fase 1)](#1-protocolo-search-first-e-contract-first-fase-1)
- [2. Portão Factual Pré-Edição (Fase 1)](#2-portão-factual-pré-edição-fase-1)
- [3. Critérios Objetivos de TDD (Fase 2)](#3-critérios-objetivos-de-tdd-fase-2)
- [4. Checklist de Review, Segurança e Saúde Estrutural (Fase 4)](#4-checklist-de-review-segurança-e-saúde-estrutural-fase-4)
- [5. Protocolo de Verificação Determinística (Fase 5)](#5-protocolo-de-verificação-determinística-fase-5)
- [6. Automação Opcional via Hook Git Local](#6-automação-opcional-via-hook-git-local)

---

## 1. Protocolo Search-First e Contract-First (Fase 1)

### Search-First (Antes de Criar Código Novo)

1. Pesquise no repositório por funções, utilitários, tipos ou adaptadores já existentes com responsabilidade equivalente.
2. Verifique as dependências declaradas no projeto (`pyproject.toml`, `package.json`, `Cargo.toml`, `go.mod`) antes de sugerir biblioteca nova ou reimplementar algo que a stack já resolve.
3. Reaproveite convenções, clientes, erros de domínio e padrões de diretório já adotados no código existente.

### Contract-First (Congelamento de Fronteiras)

Antes de escrever qualquer teste ou implementação para a fatia selecionada:

1. Identifique consumidores e provedores do contrato (rotas HTTP, comandos CLI, eventos, DTOs, schemas de arquivo ou tabelas).
2. Confirme em `docs/spec.md` os seguintes campos mínimos:
   - Assinatura e entradas válidas (tipos, obrigatoriedade, limites e formatos).
   - Saídas esperadas e códigos de status ou retorno.
   - Casos de erro previsíveis e exceções/respostas correspondentes.
   - Efeitos colaterais permitidos (persistência, logs, emissão de eventos).
3. Se houver lacuna ou conflito no contrato, atualize `docs/spec.md` e alinhe com o usuário antes de entrar na Fase 2 (`TEST`).

---

## 2. Portão Factual Pré-Edição (Fase 1)

Em vez de autoavaliação genérica ("está tudo certo?"), colete fatos verificáveis antes da primeira edição ou criação de arquivo na fatia.

### Antes de Editar Arquivo Existente

Execute `uv run python <skill_dir>/scripts/sdd_gate_cli.py impact . <caminho_alvo>` (ou inspecione diretamente via busca no repositório) e confirme:

1. **Consumidores diretos:** todos os arquivos que importam ou chamam o módulo alvo.
2. **Superfície pública impactada:** funções, classes, métodos ou tipos exportados que serão alterados.
3. **Dados e schemas tocados:** nomes de campos, estrutura e formato de datas ou serialização (sem expor dados sensíveis reais).
4. **Alinhamento ao pedido:** vínculo direto entre a mudança planejada e a fatia ativa em `docs/tasks.md`.

### Antes de Criar Arquivo Novo

1. Indique qual módulo ou teste chamará o novo arquivo.
2. Confirme que não existe arquivo com a mesma finalidade no repositório (`impact` verifica nomes equivalentes).
3. Confirme que o caminho segue a topologia documentada em `AGENTS.md`.

### Antes de Comando Destrutivo

Para comandos que apagam dados, reescrevem histórico Git ou alteram estado irreversível (`rm -rf`, `git reset --hard`, `git push --force`, `DROP TABLE`):

1. Liste exatamente o que será modificado ou removido.
2. Escreva o procedimento de rollback em uma linha.
3. Exija confirmação explícita do usuário.

---

## 3. Critérios Objetivos de TDD (Fase 2)

1. **Comportamento observável, não detalhes internos:** teste contratos públicos, retornos, exceções e efeitos colaterais previstos em `docs/spec.md`; evite acoplar testes a variáveis privadas ou ordem interna de chamadas irrelevantes.
2. **Isolamento total:** cada teste prepara seu próprio estado (`tmp_path`, fixtures dedicadas, rollback transacional) e pode rodar em qualquer ordem ou em paralelo.
3. **Falha comprovada pelo motivo certo (RED):** o teste precisa falhar por comportamento ausente ou asserção não atendida — nunca por `SyntaxError`, `IndentationError` ou erro de configuração da suíte.
4. **Cobertura alvo:** atinja o limiar configurado em `AGENTS.md` (referência padrão: mínimo de 80% na fatia implementada, cobrindo caminho feliz, bordas e falhas esperadas).
5. **Fronteira de mocks:** stubs e dados sintéticos pertencem exclusivamente a `tests/`. Código de produção nunca pode depender de dados fabricados ou simulados.

---

## 4. Checklist de Review, Segurança e Saúde Estrutural (Fase 4)

Execute primeiro o portão automatizado:

```bash
uv run python <skill_dir>/scripts/sdd_gate_cli.py diff-guard .
```

Em seguida, valide manualmente os quatro eixos no `git diff`:

### Contratos e Escopo
- [ ] Entradas, saídas, tipos e erros respeitam integralmente `docs/spec.md`.
- [ ] O diff toca apenas arquivos necessários para a fatia ativa em `docs/tasks.md`.
- [ ] Nenhuma asserção de teste foi enfraquecida para forçar verde.

### Segurança
- [ ] **Segredos e credenciais:** zero chaves de API, senhas, tokens, certificados ou arquivos `.env` no diff.
- [ ] **Validação de entrada:** entradas externas validadas na fronteira (tipo, faixa, tamanho, formato).
- [ ] **Injeção:** consultas SQL, comandos de sistema e templates usam parametrização segura (sem concatenação de entrada não confiável nem `shell=True`).
- [ ] **Autenticação e autorização:** rotas e operações sensíveis verificam identidade e permissão no servidor.
- [ ] **Exposição de dados:** mensagens de erro e logs não vazam segredos, tokens, stack traces internos ou dados pessoais desnecessários.
- [ ] **Dependências:** qualquer pacote adicionado tem justificativa explícita, lockfile atualizado e origem verificada.

### Saúde Estrutural Local (Manutenibilidade)
- [ ] Funções novas ou editadas permanecem coesas e curtas (alerta de revisão acima de 60 linhas).
- [ ] Profundidade de aninhamento controlada (alerta acima de 4 níveis; prefira retorno antecipado e extração de auxiliares).
- [ ] Sem captura ampla ou silenciada de exceções (`except:`, `except Exception`, `pass` sem log ou repropagação contextualizada).
- [ ] Sem resíduos de depuração (`breakpoint()`, `pdb`, `console.log` em produção) ou imports órfãos.

---

## 5. Protocolo de Verificação Determinística (Fase 5)

Execute os portões na ordem abaixo, usando os comandos reais declarados em `AGENTS.md` (ou na toolchain do projeto):

1. **Build / Sintaxe:** compilação ou checagem de importação limpa.
2. **Checagem Estática de Tipos:** ex.: `uv run mypy src tests` ou `tsc --noEmit`.
3. **Lint e Formatação:** ex.: `uv run ruff check . && uv run ruff format --check .` ou `eslint`.
4. **Suíte Completa de Testes e Cobertura:** ex.: `uv run pytest --cov` (ou equivalente da stack).
5. **Portão de Diff e Higiene:** `uv run python <skill_dir>/scripts/sdd_gate_cli.py diff-guard .`.

### Tabela Obrigatória de Evidência

Nunca declare aprovação sem registrar a tabela real de saída:

```markdown
| Portão | Comando Executado | Exit Code | Evidência Objetiva |
| :--- | :--- | :---: | :--- |
| Tipos | `uv run mypy src tests` | `0` | 0 erros em N arquivos |
| Lint | `uv run ruff check .` | `0` | 0 avisos |
| Testes | `uv run pytest --cov` | `0` | X passed, 0 failed, cobertura Y% |
| Diff Guard | `uv run python <skill_dir>/scripts/sdd_gate_cli.py diff-guard .` | `0` | 0 achados críticos/altos |
```

- Se algum comando não estiver configurado no projeto, registre `N/A` com justificativa explícita em vez de inventar resultado.
- Se qualquer portão retornar código de saída diferente de `0`, **bloqueie o avanço** e volte imediatamente à Fase 3 (`IMPLEMENT`).

---

## 6. Automação Opcional via Hook Git Local

Se um projeto específico desejar bloqueio automático no `git commit` sem depender de plugins externos, adicione o trecho abaixo em `.git/hooks/pre-commit` (ou em sua configuração de `pre-commit`) do repositório alvo:

```sh
#!/bin/sh
set -e
uv run python <skill_dir>/scripts/sdd_gate_cli.py diff-guard . --staged
```

Essa integração é opcional e local ao repositório alvo; a skill `sdd-pipeline` funciona integralmente mesmo sem hooks instalados.
