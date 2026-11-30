---
name: conselho
description: >-
  Conselho deliberativo de tres modelos de ponta de provedores distintos
  (Claude, GPT e Gemini) que analisam uma pergunta, revisam pareceres de forma
  anonima e fecham em uma conclusao unica ratificada. Use quando o usuario
  pedir o conselho ou quiser uma decisao critica revisada por mais de um modelo.
---

# Conselho

Tres **cadeiras** deliberam sobre uma pergunta e assinam uma conclusao unica. A sessao principal atua como **Relator**: instrui o processo, confere na fonte os fatos que as cadeiras disputam, redige o que elas decidiram e fala com o usuario. A posicao pertence as cadeiras; o Relator escreve estritamente a partir dos pareceres e das replicas, e as cadeiras votam o texto dele.

## Quando Usar

- Decisao critica de arquitetura, produto, contrato ou estrategia ja bem delimitada que se beneficia de deliberacao independente entre multiplos modelos.
- Pedidos explicitos do usuario para convocar o conselho ou submeter uma escolha a revisao cruzada multi-modelo.

## Quando Nao Usar

- Entrevista interativa para descobrir requisitos, premissas ocultas e decisoes em aberto junto ao usuario (use `grill-me`; quando fizer sentido encadear, feche primeiro os requisitos com `grill-me` e leve o resumo consolidado como `dossie.md` para o `conselho`).
- Perguntas factuais triviais ou comandos operacionais diretos sem trade-off relevante.

## Requisitos

- Acesso a modelos de tres provedores distintos, por subagentes, orquestrador multi-provedor, CLIs autenticadas ou API.
- Leitura e escrita de arquivos em uma pasta compartilhada dentro do workspace autorizado.
- Pesquisa na web, quando a pergunta depender de fatos externos ao Material.

## Cadeiras

| Familia | Provedor | Esforco |
| :--- | :--- | :--- |
| Claude | Anthropic | raciocinio alto |
| GPT | OpenAI | raciocinio alto |
| Gemini | Google | raciocinio alto |

- **Modelo:** versao mais capaz de cada familia disponivel no ambiente. As tres cadeiras vem de provedores diferentes para garantir olhares independentes. O usuario pode alterar a composicao (outras familias ou modelos), preservando tres provedores distintos sempre que possivel.
- **Letra sorteada:** a cada conselho, o Relator sorteia quem ocupa A, B e C:
  ```bash
  python -c "import random; f=['Claude','GPT','Gemini']; random.shuffle(f); print(dict(zip('ABC', f)))"
  ```
  (Se o ambiente usar `uv`, execute com `uv run python -c ...`.) Arquivos e despachos tratam a cadeira apenas pela letra para que cada parecer pese pelo argumento; o mapeamento final aparece apenas na ata.
- **Agente novo a cada rodada:** cada despacho abre um agente sem memoria das rodadas anteriores. A cadeira do mesmo provedor da sessao usa o subagente nativo com modelo e esforco declarados; as demais usam a ferramenta de delegacao disponivel no ambiente (orquestrador multi-provedor, CLI do agente ou API) com provedor, modelo e esforco explicitos e titulo `Conselho · cadeira <letra> · rodada <n>`. Os tres despachos de cada rodada saem juntos, em paralelo.
- **Cota esgotada** em um provedor: despachar a cadeira por outra conta ou instancia do mesmo provedor, se disponivel.
- **Cadeira atrasada:** quando duas ja retornaram, o Relator confere o arquivo da terceira no disco. Se estiver completo, vale como entrega e a tarefa pendente e cancelada.
- **Cadeira que falha** (retorna erro ou sem arquivo): redespachar uma vez. A que devolve apenas texto tem o arquivo gravado pelo Relator. Na segunda falha, o conselho segue com duas cadeiras ativas e registra a cadeira vaga e o motivo na secao `Placar` da ata.

Todo despacho abre com as **regras da cadeira**, seguidas do bloco da rodada:

```text
Voce ocupa a cadeira <letra> de um conselho de tres modelos, identificados apenas pela letra.
- Seu trabalho e ler, pesquisar e gravar um unico arquivo: <pasta>/rodada-<n>/<letra>.md.
- Na pasta do conselho, leia apenas os arquivos que este despacho lista.
- Cada fato utilizado deve trazer o caminho do arquivo ou a URL e o trecho literal que o sustenta.
- Se houver bloqueio de permissao ao ler ou gravar um caminho, reporte o erro ao Relator sem tentar contornar restricoes do ambiente.
- Nao use `rm` nem apague arquivos; arquivos temporarios permanecem onde estao.
- Concluido: o arquivo existe com todas as secoes pedidas. Devolva o caminho e a sua linha de Posicao.
```

## 1. Instruir

Pasta do conselho: `<raiz>/<AAAA-MM-DD>-<slug>/`, onde `<raiz>` e a pasta indicada pelo usuario; sem indicacao, `conselho/` dentro do diretorio de trabalho atual. O Relator grava nela o `dossie.md`:

| Secao | Conteudo |
| :--- | :--- |
| **Pergunta** | uma frase que admite posicao clara: escolha entre opcoes, veredito de analise ou sim/nao com condicoes |
| **Contexto** | fatos trazidos pela conversa que as cadeiras nao conhecem, cada um com origem (usuario, arquivo, URL) |
| **Material** | caminhos absolutos e URLs a ler |
| **Opcoes** | alternativas ja na mesa, cada uma descrita nos termos de quem a defenderia; cadeiras podem propor outra |
| **Criterios e restricoes** | limites que a resposta precisa respeitar: prazo, custo, invariantes |
| **Uso** | o que o usuario fara com a conclusao |

O dossie e **neutro**: apresenta fatos e a pergunta. A preferencia previa da sessao ou do usuario permanece com o Relator.

Pedido que cabe em duas perguntas distintas: confirmar com o usuario qual delas responder antes de gravar o dossie. Cadeira sem provedor disponivel no ambiente: avisar o usuario e aguardar decisao (trocar a familia, seguir com duas cadeiras ou cancelar).

**Concluido:** `dossie.md` gravado e autocontido para quem leia apenas ele e o Material; letras sorteadas; tres cadeiras disponiveis ou composicao combinada com o usuario.

## 2. Pareceres (rodada 1)

Cada cadeira responde de forma independente.

```text
- Leia: <pasta>/dossie.md e o material listado nele. Pesquise o que faltar.
- Secoes do parecer:
  **Posicao** — uma frase que responde a Pergunta. "Depende" vale apenas com a condicao e a resposta em cada ramo.
  **Fundamentos** — do mais forte ao mais fraco, cada um com a evidencia.
  **Premissas** — o que voce assumiu sem conseguir conferir.
  **Contra mim** — o melhor argumento contra a sua posicao.
  **O que me faria mudar** — fatos ou condicoes observaveis.
  **Confianca** — alta, media ou baixa, com o motivo.
Pedido: responda a Pergunta do dossie com a sua melhor posicao e comprometa-se com ela.
```

**Concluido:** pareceres de todas as cadeiras ativas (tres ou duas) em `rodada-1/`, lidos pelo Relator, com cada Posicao respondendo diretamente a Pergunta. Parecer que nao responde volta a cadeira em um despacho novo.

## 3. Replicas (rodada 2)

Cada cadeira ativa examina os pareceres das demais cadeiras ativas e revisa a propria posicao. A replica roda em todo conselho, inclusive quando todas as Posicoes coincidem na rodada 1: e a unica revisao cruzada e o mecanismo que detecta premissas incorretas compartilhadas pelas cadeiras.

```text
- Leia: <pasta>/dossie.md, o seu parecer (rodada-1/<letra>.md) e os das demais cadeiras ativas (ex.: rodada-1/<x>.md e rodada-1/<y>.md com tres cadeiras, ou apenas rodada-1/<x>.md se houver cadeira vaga).
- Secoes da replica:
  **Divergencias** — uma linha por ponto: o que cada cadeira ativa sustenta.
  **Exame** — de cada outro parecer, o argumento mais forte e o mais fraco, com o motivo. Confira na fonte o fato que decide uma divergencia.
  **Acordo** — o que todas as cadeiras ativas sustentam e sobreviveu ao exame.
  **Posicao** — uma frase, iniciada por "Mantenho" ou "Mudo", com o argumento ou fato que motivou a decisao.
  **Conclusao que eu assino** — ate dez linhas que voce aceitaria como conclusao do conselho inteiro, com as condicoes.
  **Inegociavel** — o que a conclusao precisa conter para receber sua assinatura.
Pedido: pese cada parecer pelo argumento e pela evidencia. Posicao muda diante de argumento ou fato melhor que o seu, e a replica explicita qual foi.
```

**Concluido:** replicas de todas as cadeiras ativas em `rodada-2/`, lidas pelo Relator.

## 4. Conclusao

**Fonte antes da contagem.** O Relator confere diretamente na fonte toda objecao factual das replicas que, se procedente, mudaria a acao recomendada. Opcao que contradiz o trecho verificado sai. Fonte que nao resolve a duvida gera conclusao condicional: o que fazer em cada cenario e qual verificacao escolhe o ramo. Maioria e voto de minerva decidem apenas entre opcoes que sobrevivem a essa conferencia.

O Relator grava `minuta.md`, com cada afirmacao sustentada por um trecho de replica:

- **Conclusao:** responde a Pergunta no formato pedido pelo Uso do dossie.
- **Conferencia:** para cada objecao conferida, a premissa contestada, o trecho literal com caminho ou URL e o efeito na decisao.
- **Fundamentos:** cada fundamento acompanhado das letras que o sustentam.
- **Condicoes:** o que precisa valer e o fato que mudaria a conclusao.
- **Divergencias:** como a minuta resolveu cada ponto. Com tres cadeiras ativas, entre opcoes que sobrevivem a conferencia prevalece a posicao de duas cadeiras (2-1); com tres posicoes distintas (1-1-1), prevalece a de melhor evidencia, declarando o criterio usado. Com duas cadeiras ativas, havendo consenso (2-0) ele prevalece; em empate (1-1), prevalece a posicao de melhor evidencia declarando o criterio usado (ou voto de minerva do Relator).

**Ratificacao (rodada 3):** todas as cadeiras ativas votam a minuta.

```text
- Leia: <pasta>/dossie.md, as replicas das cadeiras ativas em rodada-2/ (ex.: A.md, B.md e C.md com tres cadeiras, ou apenas as duas ativas; a sua e <letra>.md) e <pasta>/minuta.md.
- Secoes do voto:
  **Posicao** — "ASSINO", "EMENDO" ou "VOTO VENCIDO".
  **Emendas** — apenas para "EMENDO". Para cada uma: o trecho literal da minuta, o texto substituto e o motivo. Emende o que impede sua assinatura: minuta que distorce uma replica, omite um Inegociavel ou aplica mal a conferencia na fonte.
  **Voto de reserva** — apenas para "EMENDO": "ASSINO" ou "VOTO VENCIDO", indicando o voto valido caso a emenda nao seja aplicada.
  **Divergencia** — apenas para "VOTO VENCIDO" (inclusive o de reserva): sua divergencia em ate cinco linhas.
Pedido: vote a minuta.
```

O Relator aplica as emendas que conferem na fonte e respeitam o Inegociavel das demais cadeiras. Cada assinatura vale estritamente para a versao lida pela cadeira:

- **Minuta inalterada:** encerra na rodada 3, usando os votos dados e os votos de reserva de quem emendou.
- **Minuta alterada:** recebe ao final a secao **Emendas aplicadas** (autoria por letra, trecho anterior e trecho novo) e vai a **segunda e ultima votacao (rodada 4)** com todas as cadeiras ativas:

```text
Esta e a segunda e ultima votacao: a minuta foi emendada apos a rodada 3.
- Leia: <pasta>/minuta.md, que termina na secao "Emendas aplicadas", e o seu voto da rodada 3 (rodada-3/<letra>.md).
- Secoes do voto:
  **Posicao** — "ASSINO" ou "VOTO VENCIDO".
  **Divergencia** — apenas para "VOTO VENCIDO": sua divergencia em ate cinco linhas.
Pedido: vote o texto emendado.
```

Placar final, pela ultima votacao:

- **Com 3 cadeiras ativas:**
  - Tres assinaturas (3/3): conclusao **unanime**.
  - Duas assinaturas (2/3): conclusao por **maioria**, com voto vencido.
  - Menos de duas assinaturas (0/3 ou 1/3): o Relator decide pelo **voto de minerva**, declarado explicitamente como tal, registrando as tres posicoes e o fato que as separa.
- **Com 2 cadeiras ativas (cadeira vaga):**
  - Duas assinaturas (2/2): conclusao **unanime entre cadeiras ativas**, registrando a cadeira vaga e o motivo.
  - Menos de duas assinaturas (1/2 ou 0/2): o Relator decide pelo **voto de minerva**, declarado explicitamente como tal, registrando as duas posicoes, o fato que as separa e a cadeira vaga.

**Concluido:** minuta final fechada e placar definido (unanime, maioria ou voto de minerva).

## 5. Ata

O Relator grava `ata.md` e responde ao usuario reproduzindo os mesmos textos:

| Secao | Na ata | Na resposta ao usuario |
| :--- | :--- | :--- |
| **Pergunta** | a do dossie | sim |
| **Conclusao** | texto ratificado, literal | sim |
| **Placar** | de origem: divisao das Posicoes da rodada 1 (3-0, 2-1, 1-1-1 ou, com cadeira vaga, 2-0 / 1-1), por parte quando a Pergunta tiver mais de uma; final: unanime, maioria ou voto de minerva; mapeamento sorteado letra -> modelo; cadeira vaga e motivo (quando houver) | sim |
| **Mudancas** | cada cadeira que mudou de posicao e o argumento ou fato que causou a mudanca | sim |
| **Voto vencido** | literal, com o modelo autor | sim |
| **Condicoes** | as da minuta | o fato que mudaria a conclusao |
| **Percurso** | Posicao de cada cadeira por rodada e emendas aplicadas | nao |
| **Papeis** | papel · modelo · esforco de cada despacho, redespachos e trocas | uma linha |

A resposta ao usuario termina com o caminho da `ata.md`.

**Concluido:** `ata.md` gravada; resposta ao usuario entrega conclusao ratificada, placar de origem e final, e caminho da ata.
