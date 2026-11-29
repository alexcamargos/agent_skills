# Autoridade das Fontes e Rubrica de Ranking

Este documento define como classificar a credibilidade de canais educacionais no
YouTube, quais sinais desqualificam um video e como calcular o ranking final de
ate 5 aulas.

## Sumário

- [1. Hierarquia de autoridade (3 niveis aceitos)](#1-hierarquia-de-autoridade-3-niveis-aceitos)
- [2. Politica de idioma (PT-BR prioritario + referencias em EN)](#2-politica-de-idioma-pt-br-prioritario--referencias-em-en)
- [3. Formula de pontuacao deterministica](#3-formula-de-pontuacao-deterministica)
- [4. Criterios de corte e desempate](#4-criterios-de-corte-e-desempate)
- [5. Papeis de estudo sugeridos](#5-papeis-de-estudo-sugeridos)

## 1. Hierarquia de autoridade (3 niveis aceitos)

Todo candidato aprovado precisa se enquadrar em um dos tres niveis abaixo, com
evidencia verificavel registrada no manifesto.

| Nivel | Peso base | Quem se enquadra | Evidencia minima de verificacao |
| :--- | :---: | :--- | :--- |
| **`Tier 1: Institucional e Academico`** (alias: `Tier 1`) | `1.00` | Universidades e institutos publicos/privados (ex.: UNIVESP, USP, UNICAMP, IMPA, MIT OpenCourseWare, Stanford Online, Harvard CS50, YaleCourses), sociedades cientificas e canais oficiais de mantenedores de tecnologias (ex.: Python, PyTorch, PostgreSQL). | Pagina institucional `.edu`/`.br`/`.org`, repositorio oficial ou site da mantenedora apontando para o canal, ou `channel_id` reconhecidamente vinculado a instituicao. |
| **`Tier 2: Docentes e Pesquisadores Verificaveis`** (alias: `Tier 2`) | `0.88` | Professores universitarios, pesquisadores e pos-graduandos com atuacao docente comprovavel publicando aulas completas de disciplinas. | Curriculo Lattes, ORCID, Google Scholar, pagina departamental ou site pessoal do docente confirmando vinculo e identidade do canal. |
| **`Tier 3: Educadores Independentes Renomados`** (alias: `Tier 3`) | `0.75` | Educadores independentes com historico consolidado de rigor tecnico/didatico e aulas completas (ex.: 3Blue1Brown, StatQuest, Andrej Karpathy, Professor Aquino, Equaciona, Curso em Video, Fabio Akita). | Historico consistente de aulas aprofundadas, referencias tecnicas citadas, ausencia de clickbait sensacionalista e identificacao clara como fonte independente. |

### Fontes desqualificadas (nao entram no ranking)

- Canais agregadores ou reuploads nao autorizados de aulas universitarias.
- Videos curtos no formato *Shorts* ou cortes isolados sem o encadeamento do conceito.
- Videos cujo objetivo central e vender mentoria ou funil de curso pago, entregando apenas promessas ou visao superficial.
- Lives longas sem roteiro, sem capitulos e sem foco didatico.
- Videos cujo titulo promete um tema, mas a transcricao ou os capitulos mostram que o assunto so aparece de passagem.

## 2. Politica de idioma (PT-BR prioritario + referencias em EN)

O ranking prioriza videos em portugues (`pt` / `pt-BR`) e inclui referencias em
ingles (`en`) sempre que a aula de referencia no tema estiver em ingles.

A dimensao **Idioma e Acessibilidade** (10% do score total) pontua cada
candidato assim:

| Idioma do audio | Legendas disponiveis | Pontuacao de acessibilidade |
| :--- | :--- | :---: |
| Portugues (`pt` / `pt-BR`) | Com legenda (manual ou automatica) | `1.00` |
| Portugues (`pt` / `pt-BR`) | Sem legenda | `0.90` |
| Ingles (`en`) | Com legenda em portugues (manual ou automatica) | `0.85` |
| Ingles (`en`) | Com legenda em ingles | `0.75` |
| Ingles (`en`) | Sem legenda | `0.55` |
| Outro idioma | Com legenda em PT ou EN | `0.60` |
| Outro idioma | Sem legenda em PT ou EN | `0.35` |

Efeito pratico dessa calibracao:

- Quando uma aula em portugues e uma em ingles empatam em autoridade e
  profundidade, a aula em portugues vence com folga.
- Quando uma aula universitaria em ingles (ex.: MIT OCW, Tier 1, profundidade
  alta) supera claramente um video superficial em portugues (Tier 3,
  profundidade mediana), a referencia em ingles entra no topo do ranking sem ser
  penalizada em excesso.

## 3. Formula de pontuacao deterministica

O score composto varia de `0.000` a `1.000` e segue exatamente a formula
implementada em `scripts/models.py`:

```text
Score = (Autoridade * 0.30)
      + (Profundidade_Validada * 0.30)
      + (Estrutura_Didatica * 0.20)
      + (Atualidade * 0.10)
      + (Idioma_Acessibilidade * 0.10)
```

### Regras de cada componente

1. **Autoridade (`0.30`):** peso fixo do Tier verificado (`1.00`, `0.88` ou `0.75`).
2. **Profundidade e Validacao (`0.30`):** avalia se o video realmente desenvolve
   definicoes, intuicao, demonstracoes ou exemplos do assunto pedido.
   - **Teto por metodo de validacao:** se o conteudo nao foi verificado por
     transcricao nem por capitulos (`metadata_only`), a nota de profundidade
     recebe teto automatico de `0.55` para impedir que um titulo bom infle o
     ranking sem prova do conteudo.
   - Validacao por `chapters_only` recebe teto de `0.80`.
   - Validacao por `transcript_only` ou `chapters_and_transcript` libera a faixa
     completa ate `1.00`.
3. **Estrutura Didatica e Completude (`0.20`):** premia aula completa, clareza
   de progressao, presenca de capitulos, material de apoio/referencias na
   descricao e pertencimento a uma playlist estruturada de disciplina.
4. **Atualidade (`0.10`):** calibrada conforme a volatilidade do tema:
   - **Baixa volatilidade** (calculo, algebra linear, fisica classica, historia,
     estruturas de dados fundamentais): aulas classicas de 10+ anos mantem nota
     alta (`0.85` a `1.00`).
   - **Media volatilidade** (estatistica aplicada, engenharia de software,
     bancos de dados, machine learning classico): preferencia por materiais dos
     ultimos 5 anos, preservando classicos consagrados.
   - **Alta volatilidade** (frameworks web, APIs de nuvem, LLMs, ferramentas
     recentes): penaliza videos antigos cujas APIs ou praticas ja mudaram.
5. **Idioma e Acessibilidade (`0.10`):** tabela da secao 2.

## 4. Criterios de corte e desempate

- **Corte minimo de aprovacao:** score composto `>= 0.600` e profundidade
  efetiva `>= 0.450`.
- **Limite do ranking:** ate **5 videos** aprovados. Se apenas 2 ou 3 candidatos
  passarem no corte, apresente somente eles e explique a lacuna.
- **Ordem de desempate deterministica:**
  1. Maior score composto;
  2. Idioma em portugues antes de ingles e outros;
  3. Maior peso de autoridade (Tier 1 > Tier 2 > Tier 3);
  4. Maior profundidade efetiva validada;
  5. `video_id` em ordem alfabetica para estabilidade.

## 5. Papeis de estudo sugeridos

Atribua a cada video aprovado o papel canonico que melhor orienta a ordem de estudo (aliases `snake_case` entre parenteses tambem sao aceitos pela CLI):

- `"Base conceitual"` (`base_conceitual`): melhor ponto de partida para construir definicoes e fundamentos.
- `"Curso completo"` (`curso_completo`): aula integrante de uma disciplina estruturada em playlist.
- `"Intuicao visual"` (`intuicao_visual`): foco em compreensao geometrica, visual ou analogias precisas.
- `"Demonstracao formal"` (`demonstracao_formal`): rigor matematico, provas ou deducoes passo a passo.
- `"Aplicacao pratica"` (`aplicacao_pratica`): implementacao, resolucao de exercicios ou estudo de caso real.
- `"Revisao rapida"` (`revisao_rapida`): consolidacao objetiva para quem ja viu a base.
