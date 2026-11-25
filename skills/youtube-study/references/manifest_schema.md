# Esquema do Manifesto e Organizacao da Pasta de Estudo

Quando a skill roda localmente e gera artefatos persistentes ou baixa videos,
todos os arquivos ficam organizados em uma pasta dedicada ao tema dentro do
diretorio de trabalho atual (salvo quando o usuario informar outro caminho).

## 1. Estrutura da pasta padrao

```text
<diretorio-atual>/<assunto-slug>/
├── study-guide.md                 # Guia de estudo legivel com ranking e timestamps
├── study-manifest.json            # Estado estruturado para reuso e deduplicacao
├── 01-<slug-do-video>.mp4         # Midia baixada (extensao real preservada)
├── 01-<slug-do-video>.pt.vtt      # Legenda acompanhando o video (quando existir)
├── 02-<slug-do-video>.webm
└── .work/                         # Pasta temporaria removida ao final (exceto resume)
```

### Regra do `<assunto-slug>`

- Converte o assunto para minusculas sem acentos.
- Substitui espacos e pontuacao por hifen unico (`-`).
- Remove barras e caracteres invalidos de caminho no Windows e POSIX.
- Exemplo: `"Algebra Linear: Autovalores e Autovetores"` ->
  `algebra-linear-autovalores-e-autovetores`.

## 2. Regras de deduplicacao e reaproveitamento

1. **Chave composta de artefato baixado:**
   `(video_id, section_range, media_mode, format_id)`.
   - `section_range` vale `null` para o video completo ou `"HH:MM:SS-HH:MM:SS"`
     para um recorte.
   - Nunca deduplique apenas por `video_id`, pois o usuario pode baixar dois
     trechos distintos da mesma aula ou baixar video completo e depois audio.
2. **Reexecucao limpa:** antes de rodar novas consultas ou downloads, leia
   `study-manifest.json` se existir.
   - Reaproveite metadados e evidencias de autoridade ja coletados.
   - Nunca baixe novamente um arquivo marcado como `verified` ou `downloaded`
     cujo caminho fisico ainda exista e esteja integro no disco.
   - Preserve registros de videos anteriores que o usuario nao pediu para remover.
3. **Sem URLs volateis:** nao salve no manifesto as URLs temporarias de stream
   retornadas pelo `--dump-single-json`. Armazene apenas metadados estaveis
   (ID, URL publica do YouTube, canal, `channel_id`, duracao, capitulos,
   legendas disponiveis, licenca e caminhos locais).

## 3. Campos principais do `study-manifest.json`

O arquivo e serializado diretamente a partir do modelo Pydantic
`StudySessionReport` em `scripts/models.py`:

- `topic`: assunto original informado pelo usuario.
- `topic_slug`: slug normalizado usado na pasta de destino.
- `analysis_date`: data ISO (`AAAA-MM-DD`).
- `topic_volatility`: `low`, `medium` ou `high`.
- `is_local_env`: booleano indicando se houve acesso ao ambiente local.
- `ffmpeg_available` / `ffprobe_available`: disponibilidade das ferramentas locais.
- `destination_dir`: caminho da pasta de estudo escolhida.
- `candidates`: lista de candidatos avaliados com `score_breakdown`,
  `authority_tier`, `authority_evidence`, `validation_method`, `highlights`
  (timestamps importantes) e `downloads` (artefatos locais, status e retomada).
- `rejected`: lista de candidatos descartados com motivo objetivo.
