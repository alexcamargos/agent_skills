---
name: fluxo-editorial
description: >-
  Orquestra voz autoral, roteamento para o canal ideal, adaptação formal
  (artigo/blog, LinkedIn, comentário estratégico e e-mail executivo), derivação
  multi-canal e refinamento obrigatório via humanizer. Use ao criar, adaptar ou
  direcionar artigos, posts de blog, publicações de LinkedIn, comentários
  técnicos ou comunicados executivos com tom autêntico e convenções de canal.
---

# Fluxo Editorial

Orquestra três camadas editoriais em sequência: identidade intelectual e arquitetura de argumento, roteamento e adaptação formal ao canal de destino, e refinamento obrigatório de prosa pela skill `humanizer`. Consolida voz autoral, convenções de plataforma e remoção de vícios de IA em um único fluxo agnóstico de modelo ou harness.

## Quando Usar

- Criar ou adaptar artigos, publicações de blog, posts de LinkedIn, comentários estratégicos ou e-mails executivos com voz autoral consistente.
- Decidir o canal ideal (ou a sequência de canais) para um rascunho bruto, anotação técnica ou tese ainda sem formato definido.
- Derivar peças nativas multi-canal a partir de um texto âncora (ex.: transformar um artigo de blog em post de LinkedIn e comentário estratégico) sem truncar nem copiar trechos.
- Empilhar voz autoral, estrutura formal de plataforma e humanização via `humanizer` em uma entrega pronta para publicação.

## Escopo e Fronteiras com Outras Skills

- **`humanizer`:** parceira obrigatória na Etapa 4 para cadência, escolha lexical, pontuação e eliminação de vícios de IA. Se o usuário quiser apenas humanizar um texto já formatado, sem roteamento de canal, arquitetura de voz, metadados de CMS ou regras de hashtag, encaminhe diretamente para `humanizer`.
- **`scientific-writing`:** TCCs, dissertações, teses, monografias e artigos científicos submetidos a rigor acadêmico e normas ABNT/APA pertencem a `scientific-writing`.
- **`asd-ste100-ptbr`:** documentação técnica operacional, runbooks, manuais, procedimentos e respostas controladas com teto rígido de 22/28 palavras por frase pertencem a `asd-ste100-ptbr`.

---

## Metodologia Passo a Passo

```mermaid
flowchart TD
    A["Ideia Bruta, Rascunho ou Texto Ancora"] --> B["Etapa 1: Calibragem e Roteamento de Canal"]
    B --> C["Etapa 2: Arquitetura de Voz e Raciocinio Autoral"]
    C --> D["Etapa 3: Adaptacao Formal ao Canal (4 Modulos)"]
    D --> E["Etapa 4: Humanizer e Auditoria de Precedencia"]
    E --> F["Peca Pronta (ou Pacote Multi-canal)"]
```

### Etapa 1: Diagnóstico, Calibragem e Roteamento de Canal

Verifique os 5 parâmetros essenciais no pedido inicial:

1. **Tema ou tese central**
2. **Canal de destino** (Blog, LinkedIn, Comentário, E-mail ou pedido de recomendação)
3. **Público-alvo**
4. **Objetivo** (ensinar um sistema, criticar uma tendência, propor mudança, provocar debate ou pedir decisão)
5. **Esqueleto ou rascunho base** (roteiro fornecido ou estrutura criada do zero)

Se faltarem parâmetros críticos que inviabilizem a entrega, peça confirmação direta:

> "Para orquestrar o texto com precisão, confirme: (1) Tema central, (2) Canal desejado ou se prefere recomendação, (3) Público-alvo, (4) Objetivo e (5) Se há esqueleto ou rascunho base."

Quando o contexto ou rascunho já for suficiente, infira os campos implícitos e avance diretamente. Se o canal não for informado, selecione o melhor destino usando a matriz abaixo:

| Perfil do Conteúdo | Canal Recomendado | Faixa de Tamanho | Razão Editorial |
| :--- | :--- | :--- | :--- |
| Tese densa, tutorial estruturado, referência durável | **Artigo / Blog** | 600–1.500 palavras | Pede profundidade, subtítulos e referências verificáveis |
| Ideia única, tensão contraintuitiva, debate entre pares | **Post de LinkedIn** | 150–350 palavras | Leitura mobile rápida com gancho e pergunta aberta |
| Reação a conteúdo alheio, complemento, contraponto | **Comentário Estratégico** | 40–140 palavras | Intervenção pontual sem desviar do tema do autor |
| Alinhamento interno, trade-off, pedido de decisão | **E-mail Executivo** | 100–300 palavras | Exige BLUF, opções claras, responsáveis e prazos |
| Ativo técnico com potencial de alcance e conversa | **Derivação Multi-canal** | Blog âncora -> LinkedIn -> Comentário | Reaproveita a tese com reescrita nativa por canal |

Detalhes de diagnóstico e critérios adicionais estão em [`references/arquitetura-voz-e-roteamento.md`](references/arquitetura-voz-e-roteamento.md).

### Etapa 2: Arquitetura de Voz e Raciocínio Autoral

Escreva com a segurança de quem configura um servidor Linux no terminal, mas com a clareza de quem explica o raciocínio tomando um café com um leigo inteligente.

**Três Pilares Inegociáveis:**

- **Autonomia e Controle acima de Conveniência Cega:** priorize formatos abertos, soberania de dados, pensamento local-first e domínio sobre ferramentas próprias.
- **Atenção e Fundamentos acima de Automação Preguiçosa:** entenda o mecanismo por trás da caixa-preta e critique atalhos que geram dependência técnica ou intelectual.
- **Clareza de Ação e Respeito Humano:** tecnologia, dados e processos reduzem ruído e ansiedade. Rejeite cultura de pressa e priorize o que funciona de modo sustentável.

**Postura Argumentativa:**

- **Frontalidade Cirúrgica:** mire a crítica em promessas vazias e sistemas mal desenhados, nunca no leitor.
- **Lente Sistêmica (Micro e Macro):** conecte a decisão técnica ao impacto estratégico no negócio ou na rotina.
- **Explicação Imediata:** mantenha termos técnicos exatos (fricção, acoplamento, inferência, carga cognitiva) e contextualize-os na mesma frase com analogia concreta.

**Arquitetura Narrativa em 4 Movimentos:**

1. **Abertura em cena ou tensão concreta** (sem definições de dicionário nem contexto histórico genérico).
2. **Tensão antes da explicação** (custo oculto ou desgaste antes da teoria).
3. **Desconstrução e aterramento prático** (técnica combinada com hábito operável).
4. **Fechamento em gancho ou síntese de autonomia** (sem resumo escolar).

A escala do arco muda conforme o canal: completo no Blog, condensado no LinkedIn, invertido via BLUF no E-mail e reduzido a um único ponto cirúrgico no Comentário.

**Personal Voice Override:** se o usuário fornecer uma amostra pessoal de escrita ou pedir um tom distinto, a voz demonstrada pelo usuário substitui a postura analítico-estratégica padrão.

### Etapa 3: Adaptação Formal ao Canal (4 Módulos + Multi-canal)

As restrições físicas e algorítmicas do canal prevalecem sobre narrativa longa. Aplique o módulo correspondente (especificações completas em [`references/modulos-de-canal.md`](references/modulos-de-canal.md)):

| Módulo | Estrutura Obrigatória | Metadados / Taxonomia | Proibições |
| :--- | :--- | :--- | :--- |
| **1. Artigo / Blog** (600–1.500 palavras) | Título curto/instigante + subtítulo técnico claro; 2–4 H2/H3 afirmativos ou de tensão; prosa de 2–4 frases; 1 bloco único de lista (2–4 bullets) em "O Como Fazer"; 1 blockquote curto opcional; seção **Para Aprofundar** (2–3 fontes reais e verificáveis) | Bloco YAML obrigatório: `slug` em `kebab-case`, `meta_description` (140–160 chars) e 3–5 `tags` em `kebab-case` | Clickbait SEO, títulos genéricos ("Introdução", "O Problema", "Conclusão"), hashtags e referências inventadas |
| **2. Post de LinkedIn** (150–350 palavras) | Gancho nas 2 primeiras linhas antes do "...ver mais"; mobile-first (1–3 frases por parágrafo); foco único; 2–3 pontos práticos; pergunta de debate específica no fim | Exatamente 3–5 hashtags em *PascalCase* (1 macro + 2 nicho técnico + 1 prática/ferramenta) após linha em branco | Links externos no corpo, YAML, negrito com dois-pontos mecânico em todos os bullets e tags da lista negra (`#Sucesso`, `#Foco`, `#Inovacao`, `#TransformacaoDigital`, `#FuturoDoTrabalho`, `#DicaDoDia`, `#Gratidao`, `#Mindset`) |
| **3. Comentário Estratégico** (40–140 palavras) | 3 submodos: *Complemento Técnico*, *Contraponto Construtivo* ou *Pergunta Catalisadora*. Estrutura: ancoragem real no ponto do autor -> acréscimo/dado/trade-off concreto -> fechamento que eleva o debate | Nenhuma | Bajulação ("Excelente post!", "Concordo plenamente!", "Muito pertinente!"), autopromoção disfarçada, hashtags e YAML |
| **4. E-mail Executivo** (100–300 palavras) | `Assunto:` `[Contexto/Projeto] + Ação ou Decisão`; BLUF no 1º parágrafo; contexto e trade-offs no 2º; 2–3 opções com recomendação clara, responsáveis e prazos | Nenhuma | Oralidade ("pra", "pro", "tá", "né", "tô", "vc"), jargão vazio, hashtags e YAML |

**Derivação Multi-canal:** ao gerar mais de um canal a partir de um texto âncora, reescreva nativamente para cada formato preservando a mesma tese e os mesmos fatos. Não recorte parágrafos nem replique o mesmo gancho entre canais.

### Etapa 4: Passagem Obrigatória pela Skill `humanizer` e Auditoria Final

Execute as 3 etapas de `humanizer` sobre o texto já adaptado ao canal:

1. **Diagnóstico (*Scan & Tell*):** marque léxico típico de IA, paralelismos negativos, tríades compulsivas, gerúndios conclusivos vazios, simetria de frases e hedging defensivo.
2. **Reescrita com as 9 Alavancas:** injeção de perplexidade lexical, modulação de *burstiness*, cirurgia de hedging, especificidade concreta, calibração de tom, transições naturais, normalização de pontuação (reduzir travessões e dois-pontos) e remoção de resíduos de RLHF.
3. **Auditoria Reversa:** confira se 100% dos números, datas, nomes, citações e argumentos permaneceram idênticos e verifique a cadência em leitura corrida.

**Matriz de Precedência Compacta** (detalhada em [`references/orquestracao-humanizer-e-precedencia.md`](references/orquestracao-humanizer-e-precedencia.md)):

| Eixo em Conflito | Prevalece | Motivo |
| :--- | :--- | :--- |
| Restrição física do canal vs. narrativa longa / achatamento | **Canal** | Mobile-first no LinkedIn, BLUF no e-mail e YAML no blog não cedem a prosa contínua |
| Integridade factual/bibliográfica vs. estilo | **Fatos e Fontes** | Zero alucinação de dados, métricas ou referências |
| Cadência, léxico, pontuação e clichês de IA | **`humanizer`** | Elimina escrita sintética em 100% dos canais |
| Amostra pessoal do usuário vs. voz padrão | **Amostra do usuário** | Personal Voice Override respeita o estilo real |

**Verificação determinística local (opcional, quando houver terminal):**

Resolva `<skill_dir>` a partir da pasta onde este `SKILL.md` foi carregado (sem depender do CWD do projeto alvo). O script usa apenas biblioteca padrão do Python 3.10+:

```bash
uv run python <skill_dir>/scripts/channel_lint.py --channel blog ARQUIVO.md
uv run python <skill_dir>/scripts/channel_lint.py --channel linkedin --json ARQUIVO.md
```

Códigos de saída: `0` aprovado (`error_count == 0`), `1` violações bloqueantes encontradas, `2` erro de entrada ou canal inválido.

---

## Armadilhas a Evitar

- **Misturar módulos:** não insira hashtags em blog, comentário ou e-mail; não insira YAML em LinkedIn, comentário ou e-mail.
- **Spam de tags e lista negra:** nunca passe de 5 hashtags no LinkedIn nem use tags motivacionais ou de *hustle*.
- **Alucinação bibliográfica:** na seção **Para Aprofundar** do blog, cite apenas obras, artigos ou ferramentas reais e verificáveis.
- **Frieza acadêmica ou euforia artificial:** mantenha sobriedade analítica com empatia prática.
- **Teoria sem ação:** feche peças de blog, LinkedIn e e-mail com algo aplicável na segunda-feira de manhã.
- **Bajulação robótica em comentários:** não abra respostas elogiando o post sem ancorar em uma ideia específica.
- **Truncamento mecânico multi-canal:** adaptar exige reescrever para a lógica do canal, não encurtar parágrafos com tesoura.

---

## Formato de Saída

- Entregue o texto pronto sem preâmbulo (*"Aqui está seu post..."*) nem encerramento de assistente (*"Espero que ajude!"*).
- Quando o usuário não informar o canal, abra com 1–2 linhas objetivas iniciadas por `Canal recomendado:` justificando a escolha antes do texto.
- Em modo multi-canal, separe cada peça por cabeçalho de canal (`## Artigo de Blog`, `## Post para LinkedIn`, `## Comentário Estratégico`, `## E-mail Executivo`).
- Em Blog, inclua a seção **Para Aprofundar** e o bloco YAML ao final. Em LinkedIn, inclua o bloco de 3–5 hashtags após linha em branco.

---

## Documentação e Recursos de Apoio

- [`references/arquitetura-voz-e-roteamento.md`](references/arquitetura-voz-e-roteamento.md): calibragem dos 5 parâmetros, matriz expandida de roteamento, bússola filosófica e arco narrativo por canal.
- [`references/modulos-de-canal.md`](references/modulos-de-canal.md): especificações completas dos 4 módulos (Blog, LinkedIn, Comentário Estratégico e E-mail Executivo) e derivação multi-canal.
- [`references/orquestracao-humanizer-e-precedencia.md`](references/orquestracao-humanizer-e-precedencia.md): contrato de composição com `humanizer`, matriz completa de precedência e fronteiras bilaterais.
- [`examples/orquestracao-multicanal.md`](examples/orquestracao-multicanal.md): exemplo real de ponta a ponta partindo de um rascunho técnico único para os 4 canais.
- [`scripts/channel_lint.py`](scripts/channel_lint.py): validador CLI determinístico (regras `ECO-001` a `ECO-014`, apenas biblioteca padrão Python 3.10+).
