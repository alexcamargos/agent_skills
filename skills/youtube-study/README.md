# YouTube Study

<!-- AGENT_TRUST_HUB_BADGE_START -->
[![Agent Trust Hub: SAFE](https://img.shields.io/badge/Agent_Trust_Hub-SAFE-brightgreen?logo=shield)](https://ai.gendigital.com/skill-scanner)
<!-- AGENT_TRUST_HUB_BADGE_END -->

A skill **YouTube Study** busca, valida e ranqueia ate 5 aulas e videos de
estudo no YouTube publicados por universidades, professores verificaveis e
educadores independentes renomados. O ranking prioriza conteudo em portugues,
inclui referencias em ingles quando o material principal no tema estiver nesse
idioma, aponta os trechos mais importantes com timestamps clicaveis e, em
execucao local, oferece download organizado em uma pasta com o nome do assunto.

---

## Principios Operacionais

1. **Autoridade verificavel em 3 niveis:** classifica fontes em Tier 1
   (universidades, institutos de pesquisa e canais oficiais de mantenedores),
   Tier 2 (professores e pesquisadores com vinculo comprovavel) e Tier 3
   (educadores independentes reconhecidos por rigor didatico), descartando
   Shorts, cortes rasos e funis comerciais.
2. **Validacao antes da recomendacao:** inspeciona metadados completos,
   capitulos e legendas/transcricoes (`.vtt`/`.srt`) antes de ranquear, sem
   baixar midia durante a fase de pesquisa.
3. **Timestamps diretos nos trechos centrais:** indica exatamente onde o assunto
   e aprofundado no video com links clicaveis (`&t=<segundos>s`).
4. **Portugues prioritario com referencias em ingles:** prefere aulas em
   portugues em caso de equilibrio tecnico, mas mantem cursos e aulas de
   referencia em ingles no Top 5 com indicacao clara de legendas disponiveis.
5. **Download local opcional e seguro:** somente em ambiente local e mediante
   autorizacao do usuario, salvando em `./<assunto-slug>/` com audio
   obrigatorio, legendas e fallback automatico caso `ffmpeg` nao esteja no PATH.

---

## Fluxo de Execucao

```mermaid
flowchart TD
    A["1. Entender assunto e detectar ambiente"] --> B["2. Busca leve PT + EN via yt-dlp ou web"]
    B --> C["3. Metadados completos e verificacao de Tier"]
    C --> D["4. Validacao por capitulos e transcricoes"]
    D --> E["5. Ranking deterministico (ate 5 aulas)"]
    E --> F["6. Entrega do guia com timestamps clicaveis"]
    F -->|Ambiente local + autorizacao| G["7. Download com audio/legendas em ./assunto-slug/"]
    F -->|Ambiente remoto ou so pesquisa| H["Fim sem download"]
    G --> I["8. Verificacao, manifesto JSON e limpeza"]
```

---

## Pre-requisitos de Ambiente

- **Pesquisa remota ou web:** funciona sem ferramentas locais extras, usando
  busca web ou navegador (com aviso transparente caso a transcricao completa nao
  possa ser inspecionada).
- **Pesquisa e download local:** requer `yt-dlp` no PATH. `ffmpeg` e `ffprobe`
  sao recomendados para mesclar video 1080p + audio, recortar trechos
  especificos (`--download-sections`) e validar streams; quando ausentes, a
  skill usa fallback automatico para o melhor fluxo combinado disponivel.

---

## Como Utilizar

Acione a skill sempre que quiser montar um plano de aulas no YouTube para um
tema de estudo:

```markdown
Use a skill youtube-study para encontrar as melhores aulas sobre autovalores e
autovetores, indicando em quais minutos o calculo e a interpretacao geometrica
sao explicados.
```

```markdown
Quero estudar indices B-Tree e otimizacao de consultas no PostgreSQL usando a
skill youtube-study. Depois de mostrar o ranking, me ofereca baixar os dois
primeiros videos localmente.
```

---

## Artefatos Gerados

Quando salva o guia ou realiza downloads locais, a skill cria a pasta
`./<assunto-slug>/` no diretorio atual contendo:

- `study-guide.md`: guia de estudo com o ranking, evidencias de autoridade,
  timestamps clicaveis e status de download.
- `study-manifest.json`: manifesto estruturado para reaproveitar pesquisas e
  evitar downloads duplicados.
- Arquivos de midia e legendas baixados (ex.: `01-<video-slug>.mp4`,
  `01-<video-slug>.pt.vtt`).

---

## Estrutura de Arquivos da Skill

- [`SKILL.md`](SKILL.md): protocolo operacional completo seguido pelo agente.
- [`references/yt-dlp-study.md`](references/yt-dlp-study.md): comandos seguros
  de `yt-dlp` para Windows PowerShell e POSIX, incluindo fallback sem `ffmpeg`.
- [`references/authority_and_ranking.md`](references/authority_and_ranking.md):
  criterios dos 3 niveis de autoridade, politica de idiomas e pesos do ranking.
- [`references/manifest_schema.md`](references/manifest_schema.md): organizacao
  da pasta de estudo e schema do manifesto reutilizavel.
- [`scripts/models.py`](scripts/models.py): modelos Pydantic, calculo
  deterministico de score e utilitarios de timestamp/slug.
- [`scripts/ranker.py`](scripts/ranker.py): parser de metadados `yt-dlp`,
  parser de legendas VTT/SRT, deteccao de trechos densos e motor de ranking.
- [`scripts/report_generator.py`](scripts/report_generator.py): gerador do guia
  Markdown (`study-guide.md`) e do manifesto JSON (`study-manifest.json`).
