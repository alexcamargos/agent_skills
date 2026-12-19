# Fluxo Editorial

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

Skill agnóstica de modelo ou harness que orquestra voz autoral, roteamento para o canal ideal, adaptação formal por plataforma e refinamento obrigatório via `humanizer`.

Consolida em um único fluxo as diretrizes de identidade analítico-estratégica, as convenções físicas e algorítmicas de quatro canais editoriais e a remoção de padrões sintéticos de escrita por IA.

## Fluxo de Orquestração

```mermaid
flowchart TD
    A["Rascunho, Notas ou Texto Ancora"] --> B["1. Calibragem e Roteamento"]
    B --> C["2. Arquitetura de Voz Autoral"]
    C --> D["3. Adaptacao Formal ao Canal"]
    D --> E["4. Humanizer e Auditoria"]
    E --> F["Peca Pronta ou Pacote Multi-canal"]
```

## Canais Suportados

| Canal | Faixa | Destaques Formais |
| :--- | :--- | :--- |
| **Artigo / Blog** | 600–1.500 palavras | H2/H3 afirmativos, lista única prática, seção `Para Aprofundar` com fontes reais e bloco YAML (`slug`, `meta_description` 140–160 chars, 3–5 `tags`) |
| **Post de LinkedIn** | 150–350 palavras | Gancho em 2 linhas, leitura mobile (1–3 frases), pergunta de debate, sem link no corpo e 3–5 hashtags em *PascalCase* fora da lista negra anti-cringe |
| **Comentário Estratégico** | 40–140 palavras | Submodos Complemento Técnico, Contraponto Construtivo e Pergunta Catalisadora; zero bajulação, sem hashtags nem YAML |
| **E-mail Executivo** | 100–300 palavras | `Assunto:` cirúrgico, BLUF no 1º parágrafo, trade-offs, 2–3 opções com donos/prazos e registro sóbrio sem oralidade |

## Fronteiras com Skills Vizinhas

- **`humanizer`:** executada na Etapa 4; para humanizar um texto já formatado sem roteamento nem adaptação de canal, acione `humanizer` diretamente.
- **`scientific-writing`:** TCCs, dissertações, teses e artigos acadêmicos.
- **`asd-ste100-ptbr`:** documentação operacional, runbooks e escrita técnica controlada (22/28 palavras).

## Auditoria Determinística (CLI)

O script [`scripts/channel_lint.py`](scripts/channel_lint.py) depende apenas da biblioteca padrão do Python 3.10+ e verifica as regras `ECO-001` a `ECO-014`:

```bash
# Validar artigo de blog em texto
uv run python skills/fluxo-editorial/scripts/channel_lint.py --channel blog artigo.md

# Validar post de LinkedIn com saida JSON
uv run python skills/fluxo-editorial/scripts/channel_lint.py --channel linkedin --json post.md

# Validar comentario lendo da entrada padrao
cat comentario.md | uv run python skills/fluxo-editorial/scripts/channel_lint.py --channel comentario -
```

Códigos de saída: `0` aprovado, `1` violação bloqueante (`error`), `2` erro de uso ou entrada.

## Estrutura de Arquivos

- [`SKILL.md`](SKILL.md): instruções operacionais e contrato principal da skill.
- [`evals.json`](evals.json): cenários comportamentais de disparo positivo e negativo.
- [`references/arquitetura-voz-e-roteamento.md`](references/arquitetura-voz-e-roteamento.md): calibragem dos 5 parâmetros, matriz de roteamento, pilares autorais e arco narrativo.
- [`references/modulos-de-canal.md`](references/modulos-de-canal.md): especificações dos 4 módulos e protocolo de derivação multi-canal.
- [`references/orquestracao-humanizer-e-precedencia.md`](references/orquestracao-humanizer-e-precedencia.md): integração com `humanizer`, matriz de precedência e fronteiras bilaterais.
- [`examples/orquestracao-multicanal.md`](examples/orquestracao-multicanal.md): exemplo completo derivando Blog, LinkedIn, Comentário e E-mail de uma mesma anotação técnica.
- [`scripts/channel_lint.py`](scripts/channel_lint.py): linter determinístico CLI para checagem local das peças.
