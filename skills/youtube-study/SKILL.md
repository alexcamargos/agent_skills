---
name: youtube-study
description: >-
  Busca, valida e ranqueia ate 5 aulas e videos de estudo no YouTube vindos de
  universidades, professores verificaveis e educadores renomados, priorizando
  portugues com suporte a referencias em ingles. Aponta os trechos de maior
  importancia com timestamps verificados e, quando executado localmente, oferece
  download organizado em uma pasta com o nome do assunto no diretorio atual. Use
  quando o usuario pedir videos, aulas ou referencias no YouTube para estudar um
  tema.
---

# Curadoria de Videos de Estudo no YouTube

Encontre aulas e videos de estudo no YouTube com autoria verificavel, valide o
conteudo real antes de recomendar, entregue um ranking com ate 5 opcoes em ordem
de importancia e indique exatamente em quais trechos o assunto ganha maior
profundidade. Quando houver acesso ao ambiente local, ofereca baixar os videos
selecionados para estudo offline.

## 1. Entender o tema, detectar o ambiente e reaproveitar artefatos

Leia o tema solicitado, o objetivo de estudo (base teorica, revisao, intuicao ou
aplicacao pratica) e o nivel desejado, caso informado. Se o pedido estiver amplo
demais para ranquear sem perder foco, faca uma unica pergunta curta para definir
o recorte; fora isso, siga direto para a pesquisa.

Aplique os defaults abaixo, sempre ajustaveis pelo usuario:

- **Idioma:** priorize videos em portugues (`pt` / `pt-BR`). Inclua referencias
  em ingles (`en`) quando a aula ou o curso de referencia no assunto estiver em
  ingles, informando idioma e disponibilidade de legendas em PT ou EN.
- **Fontes aceitas:** tres niveis verificaveis detalhados em
  [references/authority_and_ranking.md](references/authority_and_ranking.md)
  (Tier 1 universidades e canais institucionais/oficiais, Tier 2 professores e
  pesquisadores verificaveis, Tier 3 educadores independentes renomados).
- **Destino local padrao:** subpasta com o slug do assunto no diretorio de
  trabalho atual (`./<assunto-slug>/`), salvo quando o usuario indicar outro
  caminho.

Distinga o escopo antes de rodar comandos de midia:

- **Pesquisa e curadoria (padrao):** pedir recomendacoes, busca ou ranking nao
  autoriza baixar arquivos de video ou audio. Baixe apenas metadados JSON e
  legendas (`.vtt`/`.srt`) para validar o conteudo.
- **Download local:** somente apos autorizacao explicita do usuario (no pedido
  inicial ou em resposta a oferta ao fim do ranking).

Verifique o modo de execucao logo no inicio:

- **Ambiente local:** terminal disponivel com `yt-dlp` no PATH. Cheque tambem
  `ffmpeg` e `ffprobe` seguindo
  [references/yt-dlp-study.md](references/yt-dlp-study.md). Se faltarem `ffmpeg`
  e `ffprobe`, continue a pesquisa normalmente e registre que downloads locais
  usarao o melhor formato unico combinado disponivel, sem recorte por trecho ou
  inspecao por `ffprobe`.
- **Ambiente remoto ou sem `yt-dlp`:** execute a pesquisa por busca web ou
  navegador, valide a identidade do canal e sinalize com clareza quais trechos
  puderam ser confirmados e quais ficaram pendentes. Nao ofereca download local.

Antes de pesquisar, confira se ja existe `study-manifest.json` dentro de
`./<assunto-slug>/`, conforme
[references/manifest_schema.md](references/manifest_schema.md). Reaproveite
metadados validados e arquivos integros sem duplicar downloads.

## 2. Buscar candidatos e validar autoridade e conteudo

Execute a busca em duas etapas documentada em
[references/yt-dlp-study.md](references/yt-dlp-study.md):

> **Resolução de caminho da CLI:** nos comandos abaixo, resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado (ex.: `~/.agents/skills/youtube-study`), sem depender do diretório de trabalho atual (CWD) do projeto alvo.

1. **Descoberta leve (`--flat-playlist --skip-download`):** rode consultas em
   portugues combinando o tema com termos como `aula`, `curso completo`,
   `universidade`, `UNIVESP`, `USP`, `IMPA` ou o nome da disciplina. Em paralelo
   ou complemento, rode uma consulta em ingles com termos como `lecture`,
   `course`, `MIT OpenCourseWare`, `Stanford` ou o nome tecnico do tema para
   capturar referencias internacionais fortes.
2. **Inspecao de metadados (`--dump-single-json`):** para os candidatos mais
   promissores (normalmente 8 a 12), extraia o JSON completo uma unica vez por
   video e filtre apenas campos duraveis executando:
   ```bash
   uv run <skill_dir>/scripts/study_cli.py parse-meta meta_bruto.json
   ```

Confirme a identidade da fonte por evidencia verificavel antes de classificar o
Tier, seguindo [references/authority_and_ranking.md](references/authority_and_ranking.md):

- Nome do canal ou titulo chamativo nao comprova autoridade. Confirme o vinculo
  em pagina institucional, site oficial da tecnologia, curriculo Lattes, ORCID,
  Google Scholar ou link oficial do criador para o `channel_id`/`channel_url`.
- Descarte imediatamente *Shorts*, cortes sem contexto, lives desestruturadas,
  reuploads nao oficiais e videos construidos apenas como funil de curso pago.

Valide o conteudo real e mapeie os trechos mais importantes antes de ranquear:

- Examine `chapters` e timestamps da descricao.
- Quando `yt-dlp` estiver disponivel, baixe apenas as legendas (`.vtt`/`.srt`,
  manuais ou automaticas em PT/EN) sem baixar o video. Execute o comando abaixo
  para localizar as janelas de tempo em que o assunto e os subtopicos sao
  tratados com maior densidade:
  ```bash
  uv run <skill_dir>/scripts/study_cli.py segments legenda.vtt --topics "termo1,termo2"
  ```
- Nunca invente timestamps. Se um video nao tiver capitulos nem legendas
  acessiveis, registre o metodo de validacao como `metadata_only` e aplique o
  teto de profundidade descrito na rubrica.
- Verifique tambem se o video pertence a uma playlist de curso completo
  (`playlist_id` / `playlist_title`) para indicar pre-requisitos ou a trilha
  completa ao estudante.

## 3. Ranquear (ate 5 opcoes) e apresentar o guia de estudo

Aplique a rubrica deterministica de
[references/authority_and_ranking.md](references/authority_and_ranking.md)
executando a CLI (requer Python 3.10+ e `pydantic>=2.6`, resolvidos via
`uv run`; consulte o contrato JSON com `schema candidate` sem abrir
`scripts/models.py`):

```bash
uv run <skill_dir>/scripts/study_cli.py schema candidate
uv run <skill_dir>/scripts/study_cli.py rank candidatos.json
```

- Apresente no maximo **5 videos** em ordem decrescente de importancia.
- Se menos de 5 candidatos atingirem os criterios minimos de qualidade e
  profundidade, entregue apenas os aprovados e informe a lacuna. Nunca preencha
  posicoes com material fraco para fechar cota.
- Atribua a cada item um papel claro de estudo conforme o schema (`"Base conceitual"`,
  `"Intuicao visual"`, `"Demonstracao formal"`, `"Aplicacao pratica"`,
  `"Curso completo"` ou `"Revisao rapida"`; a CLI tambem aceita os aliases
  `snake_case` equivalentes, ex.: `base_conceitual`).

Para cada video ranqueado, entregue:

- Posicao no ranking, nota composta e papel sugerido no estudo.
- Titulo, link, canal, Tier de autoridade e evidencia que confirmou a fonte.
- Idioma do audio, disponibilidade de legendas (PT/EN), duracao e playlist de
  origem quando existir.
- Status de validacao do conteudo (capitulos + transcricao, apenas transcricao,
  apenas capitulos ou apenas metadados).
- **Trechos de maior importancia:** intervalos exatos com resumo do que e
  ensinado em cada bloco e link clicavel direto no timestamp (`&t=<segundos>s`).
- Licenca informada nos metadados do YouTube.

Se o ambiente for **local**, encerre a apresentacao oferecendo o download dos
videos escolhidos (ou de todos os ranqueados), listando:

- A pasta padrao `./<assunto-slug>/` onde os arquivos serao salvos.
- As modalidades disponiveis: video completo com audio e legendas (padrao),
  apenas o trecho mais importante (requer `ffmpeg`) ou apenas audio para
  revisao.
- Qualquer restricao detectada no ambiente (por exemplo, ausencia de `ffmpeg`
  ou `ffprobe`).

## 4. Baixar localmente, verificar e fechar (quando autorizado)

Apos confirmacao do usuario, execute os downloads seguindo
[references/yt-dlp-study.md](references/yt-dlp-study.md):

- Resolva `./<assunto-slug>/` (ou o destino escolhido pelo usuario) e crie a
  area temporaria isolada em `.work/` dentro desse destino.
- Nomeie os arquivos de forma estavel antes do download:
  `01-<slug-do-video>.<ext>`, `02-<slug-do-video>.<ext>`.
- Baixe com audio obrigatorio e legendas em PT/EN sempre que disponiveis.
  Aplique automaticamente o fallback de fluxo combinado unico quando `ffmpeg`
  nao estiver instalado, registrando a resolucao efetivamente obtida.
- Respeite limites de tentativas e nao tente contornar videos privados, pagos,
  bloqueios regionais ou DRM. Downloads destinam-se exclusivamente ao estudo
  pessoal offline.
- Verifique cada arquivo baixado: rode `ffprobe` quando disponivel para conferir
  video, audio e duracao; na ausencia de `ffprobe`, confira existencia, tamanho
  nao nulo e extensao real, marcando o status de verificacao de forma
  transparente.
- Deduplique por `(video_id, section_range, media_mode, format_id)` no
  manifesto, preservando arquivos ja validados.
- Salve ou atualize `study-guide.md` e `study-manifest.json` dentro de
  `./<assunto-slug>/` executando:
  ```bash
  uv run <skill_dir>/scripts/study_cli.py schema session
  uv run <skill_dir>/scripts/study_cli.py render sessao.json --base-dir .
  ```
- Limpe apenas arquivos temporarios criados nesta execucao em `.work/` que nao
  sejam necessarios para retomar downloads parciais (`.part`).

Entregue ao final a tabela compacta com o status de cada item (`validado`,
`baixado`, `pendente` ou `falhou` com motivo), o caminho do guia salvo e dos
arquivos locais prontos para estudo.
