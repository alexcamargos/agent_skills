# Guia Operacional de yt-dlp para Estudo

Leia antes de rodar comandos no terminal. Este guia cobre Windows PowerShell e
shells POSIX (`sh`/`bash`), sempre tratando titulos, consultas e URLs como dados
(nunca interpolados como codigo executavel de shell).

## Sumário

- [1. Checagem de ambiente (Preflight)](#1-checagem-de-ambiente-preflight)
- [2. Area de trabalho isolada](#2-area-de-trabalho-isolada)
- [3. Pesquisa em duas etapas](#3-pesquisa-em-duas-etapas)
- [4. Download local voltado a estudo (somente apos autorizacao)](#4-download-local-voltado-a-estudo-somente-apos-autorizacao)
- [5. Verificacao, retomada e limpeza](#5-verificacao-retomada-e-limpeza)

## 1. Checagem de ambiente (Preflight)

Verifique as ferramentas disponiveis antes de iniciar. `yt-dlp` e necessario
para busca estruturada, metadados, legendas e downloads. `ffmpeg` e `ffprobe`
sao opcionais para pesquisa, mas necessarios para mesclar fluxos separados de
video+audio em 1080p, recortar trechos (`--download-sections`) e auditar streams
apos o download. Um runtime JavaScript (`node` ou `deno`) pode ser exigido pelo
`yt-dlp` para alguns extratores do YouTube.

### Windows (PowerShell)

```powershell
foreach ($cmd in @("yt-dlp", "ffmpeg", "ffprobe", "node", "deno")) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($found) { "$cmd : $($found.Source)" } else { "$cmd : AUSENTE" }
}
```

### POSIX (`sh` / `bash`)

```sh
for cmd in yt-dlp ffmpeg ffprobe node deno; do
  if command -v "$cmd" >/dev/null 2>&1; then
    printf '%s : %s\n' "$cmd" "$(command -v "$cmd")"
  else
    printf '%s : AUSENTE\n' "$cmd"
  fi
done
```

Nao instale dependencias globais nem altere configuracoes do sistema sem
solicitacao do usuario.

## 2. Area de trabalho isolada

Para pesquisa sem destino definido, use o diretorio temporario do sistema. Para
download ou persistencia do guia, use `DEST_DIR` (por padrao `./<assunto-slug>`
no diretorio de trabalho atual) e crie a pasta de trabalho em `$DEST_DIR/.work`.

### Windows (PowerShell)

```powershell
$DestDir = Join-Path (Get-Location) $TopicSlug
$RunId = [System.Guid]::NewGuid().ToString("N").Substring(0, 8)
$RunDir = Join-Path (Join-Path $DestDir ".work") "run-$RunId"
New-Item -ItemType Directory -Force -Path `
  (Join-Path $RunDir "cache"), `
  (Join-Path $RunDir "meta"), `
  (Join-Path $RunDir "subs"), `
  (Join-Path $RunDir "staging"), `
  (Join-Path $RunDir "temp") | Out-Null
```

### POSIX (`sh` / `bash`)

```sh
DEST_DIR="${PWD}/${TOPIC_SLUG}"
mkdir -p "$DEST_DIR/.work"
RUN_DIR=$(mktemp -d "$DEST_DIR/.work/run.XXXXXX")
mkdir -p "$RUN_DIR/cache" "$RUN_DIR/meta" "$RUN_DIR/subs" "$RUN_DIR/staging" "$RUN_DIR/temp"
```

## 3. Pesquisa em duas etapas

### Etapa 3.1: Descoberta leve (sem baixar midia)

Execute primeiro consultas em portugues e, quando apropriado para o assunto, uma
consulta complementar em ingles voltada a aulas universitarias ou referencias
tecnicas.

PowerShell:

```powershell
yt-dlp --ignore-config --cache-dir "$RunDir\cache" `
  --socket-timeout 30 --retries 3 --extractor-retries 3 `
  --flat-playlist --skip-download `
  --print "%(id)s | %(channel_id)s | %(channel)s | %(duration)s | %(title)s" `
  "ytsearch8:$Query"
```

POSIX:

```sh
yt-dlp --ignore-config --cache-dir "$RUN_DIR/cache" \
  --socket-timeout 30 --retries 3 --extractor-retries 3 \
  --flat-playlist --skip-download \
  --print '%(id)s | %(channel_id)s | %(channel)s | %(duration)s | %(title)s' \
  "ytsearch8:$QUERY"
```

Para inspecionar uma playlist de curso completo sem baixar os videos:

```sh
yt-dlp --ignore-config --cache-dir "$RUN_DIR/cache" \
  --flat-playlist --skip-download \
  --print '%(playlist_index)s | %(id)s | %(duration)s | %(title)s' \
  "$PLAYLIST_URL"
```

### Etapa 3.2: Metadados completos e legendas (validacao de conteudo)

A listagem inicial pode omitir capitulos, licenca e legendas. Para cada candidato
selecionado, consulte os metadados uma unica vez e salve em disco para parsing
com `parse_ytdlp_metadata` em `scripts/ranker.py`:

PowerShell:

```powershell
yt-dlp --ignore-config --cache-dir "$RunDir\cache" `
  --socket-timeout 30 --retries 3 --extractor-retries 3 `
  --no-playlist --skip-download --dump-single-json `
  "$VideoUrl" | Set-Content -Encoding utf8 (Join-Path $RunDir "meta\$VideoId.json")
```

POSIX:

```sh
yt-dlp --ignore-config --cache-dir "$RUN_DIR/cache" \
  --socket-timeout 30 --retries 3 --extractor-retries 3 \
  --no-playlist --skip-download --dump-single-json \
  "$VIDEO_URL" > "$RUN_DIR/meta/$VIDEO_ID.json"
```

Em seguida, baixe apenas as legendas (manuais ou automaticas) em PT e EN para
confirmar onde o assunto e aprofundado sem baixar o arquivo de video:

PowerShell:

```powershell
yt-dlp --ignore-config --cache-dir "$RunDir\cache" `
  --socket-timeout 30 --retries 3 --extractor-retries 3 `
  --no-playlist --skip-download `
  --write-subs --write-auto-subs `
  --sub-langs "pt-BR,pt.*,pt,en.*,en" `
  --sub-format "vtt/srt/best" `
  -P "home:$RunDir\subs" `
  -o "$VideoId.%(ext)s" `
  "$VideoUrl"
```

POSIX:

```sh
yt-dlp --ignore-config --cache-dir "$RUN_DIR/cache" \
  --socket-timeout 30 --retries 3 --extractor-retries 3 \
  --no-playlist --skip-download \
  --write-subs --write-auto-subs \
  --sub-langs 'pt-BR,pt.*,pt,en.*,en' \
  --sub-format 'vtt/srt/best' \
  -P "home:$RUN_DIR/subs" \
  -o "$VIDEO_ID.%(ext)s" \
  "$VIDEO_URL"
```

Passe o arquivo `.vtt` ou `.srt` resultante para `parse_subtitle_file` e
`find_important_segments` em `scripts/ranker.py` para extrair as janelas de
tempo mais densas no assunto.

## 4. Download local voltado a estudo (somente apos autorizacao)

Ao contrario de pipelines de B-roll, videos de estudo exigem **audio presente**
e legibilidade de slides/lousa (720p a 1080p).

### Opcao A: Video completo com audio + legendas (quando `ffmpeg` existe)

PowerShell:

```powershell
$StageDir = Join-Path $RunDir "staging\$AssetId"
$TempDir = Join-Path $RunDir "temp\$AssetId"
New-Item -ItemType Directory -Force -Path $StageDir, $TempDir | Out-Null

yt-dlp --ignore-config --cache-dir "$RunDir\cache" `
  --no-playlist --socket-timeout 30 --retries 3 `
  --fragment-retries 3 --extractor-retries 3 `
  --retry-sleep "http:exp=1:8" --retry-sleep "fragment:exp=1:8" `
  --abort-on-unavailable-fragments --continue --part --no-overwrites `
  -f "bv[height<=1080][height>=720]+ba/bv[height<=1080]+ba/b[height<=1080]/b" `
  --write-subs --write-auto-subs --sub-langs "pt-BR,pt.*,pt,en.*,en" --sub-format "vtt/srt/best" `
  -P "home:$StageDir" `
  -P "temp:$TempDir" `
  -o "$Stem.%(ext)s" `
  --print "after_move:filepath" `
  --print-to-file "after_move:%(format_id)s" (Join-Path $RunDir "$AssetId.format.txt") `
  "$VideoUrl"
```

### Opcao B: Fallback sem `ffmpeg` (stream unico ja combinado)

Quando `ffmpeg` nao estiver disponivel no PATH, selecione apenas fluxos unicos
que ja tragam video e audio juntos e informe ao usuario a resolucao obtida:

```powershell
yt-dlp --ignore-config --cache-dir "$RunDir\cache" `
  --no-playlist --socket-timeout 30 --retries 3 `
  --fragment-retries 3 --extractor-retries 3 `
  --retry-sleep "http:exp=1:8" --retry-sleep "fragment:exp=1:8" `
  --continue --part --no-overwrites `
  -f "b[height<=1080][acodec!=none][vcodec!=none]/b[acodec!=none][vcodec!=none]/b" `
  --write-subs --write-auto-subs --sub-langs "pt-BR,pt.*,pt,en.*,en" --sub-format "vtt/srt/best" `
  -P "home:$StageDir" `
  -P "temp:$TempDir" `
  -o "$Stem.%(ext)s" `
  --print "after_move:filepath" `
  --print-to-file "after_move:%(format_id)s" (Join-Path $RunDir "$AssetId.format.txt") `
  "$VideoUrl"
```

### Opcao C: Apenas o trecho mais importante (requer `ffmpeg`)

Acrescente uma unica opcao `--download-sections` por job e use `AssetId` e
`Stem` proprios para cada intervalo:

```sh
--download-sections '*00:14:20-00:28:45'
```

Recortes por copia podem variar alguns segundos nas bordas por causa de
keyframes. Nunca use `--download-archive` isoladamente para deduplicar trechos
distintos do mesmo video, pois ele registra apenas o ID e pula a segunda secao.

### Opcao D: Apenas audio para revisao

Sem `ffmpeg` (mantem o container original, normalmente `.m4a` ou `.webm`):

```sh
-f 'ba[ext=m4a]/ba'
```

Com `ffmpeg` (caso o usuario peca MP3 explicitamente):

```sh
-f 'ba' -x --audio-format mp3
```

## 5. Verificacao, retomada e limpeza

1. **Com `ffprobe` disponivel:** inspecione o arquivo efetivamente retornado
   (sem assumir `.mp4`) e confirme stream de audio, stream de video (quando
   esperado) e duracao positiva:

   ```sh
   ffprobe -v error -show_entries \
     'format=duration,size:stream=index,codec_type,codec_name,width,height,duration' \
     -of json "$FILE"
   ```

2. **Sem `ffprobe` disponivel:** confira existencia do arquivo, tamanho maior
   que zero, ausencia de sufixo `.part` pendente e correspondencia do
   `format_id` gravado em `<AssetId>.format.txt`. Registre no manifesto que a
   validacao de streams ficou limitada por ausencia de `ffprobe`.
3. **Promocao segura:** mova o arquivo verificado (e suas legendas) de
   `staging/` para `$DEST_DIR/`. Em caso de colisao de nome, reutilize se for o
   mesmo `(video_id, section_range, media_mode, format_id)` ou escolha novo nome
   sem sobrescrever arquivos existentes.
4. **Falhas e limites:** limite a concorrencia (ate 2 downloads simultaneos).
   Nao tente contornar rate limit persistente, paywalls, videos privados ou DRM.
   Falha em um item fica registrada no manifesto sem interromper os demais.
5. **Retomada e limpeza:** retome arquivos `.part` apenas quando video, secao,
   modo e formato coincidirem. Apos gravar `study-manifest.json` e
   `study-guide.md`, remova apenas subpastas temporarias de `.work/` sem
   parciais pendentes.
