# Módulos de Adaptação Formal por Canal

## Sumário

- [Regra de Precedência Formal](#regra-de-preced%C3%AAncia-formal)
- [Módulo 1: Artigo de Blog ou Ensaio Autoral](#m%C3%B3dulo-1-artigo-de-blog-ou-ensaio-autoral)
- [Módulo 2: Post para LinkedIn](#m%C3%B3dulo-2-post-para-linkedin)
- [Módulo 3: Comentário Estratégico](#m%C3%B3dulo-3-coment%C3%A1rio-estrat%C3%A9gico)
- [Módulo 4: E-mail ou Comunicado Executivo](#m%C3%B3dulo-4-e-mail-ou-comunicado-executivo)
- [Protocolo de Derivação Multi-canal](#protocolo-de-deriva%C3%A7%C3%A3o-multi-canal)

---

## Regra de Precedência Formal

As restrições físicas e algorítmicas da plataforma de destino (quebra visual mobile no LinkedIn, ausência de tags em e-mails, metadados de CMS em blogs e concisão em comentários) têm precedência sobre preferências gerais de narrativa longa. Nunca misture metadados ou taxonomia entre módulos.

---

## Módulo 1: Artigo de Blog ou Ensaio Autoral

**Faixa:** 600 a 1.500 palavras (leitura estimada de 3 a 8 minutos). Indicado para aprofundamento analítico, tutoriais de sistema e construção de autoridade durável.

### Estrutura Obrigatória

- **Título e subtítulo:** título curto, instigante ou preciso; tema técnico claro no subtítulo. Não use títulos caça-cliques de SEO (*"Como resolvi X em 2 dias"*).
- **Subtítulos internos (H2/H3):** de 2 a 4 subtítulos que façam a tese avançar (afirmações ou tensões). Proibido usar rótulos genéricos como `"Introdução"`, `"O Problema"`, `"Conclusão"` ou `"Considerações Finais"`.
- **Prosa fluida:** desenvolva a argumentação em parágrafos de 2 a 4 frases. Evite fragmentar todo o artigo em bullet points.
- **Aplicação prática ("O Como Fazer"):** inclua um único bloco de lista (2 a 4 itens) combinando ação técnica e hábito operacional.
- **Citação de impacto (opcional):** no máximo um *blockquote* (`>`) curto destacando a tese central do artigo.
- **Seção `## Para Aprofundar` (obrigatória):** após o fechamento narrativo, liste de 2 a 3 referências estritamente reais e verificáveis (livros, artigos técnicos, projetos open source ou conceitos consolidados), com uma linha explicando por que valem a leitura. Nunca invente autor, ano, título ou URL.

### Bloco de Metadados YAML (Obrigatório)

Entregue os metadados em bloco YAML válido (frontmatter `--- ... ---` no topo ou bloco cercado ```yaml ao final, conforme preferência do CMS do usuário):

- **`slug`:** URL limpa em `kebab-case`, sem acentos, focada na tese (ex.: `custo-oculto-dashboards-complexos`).
- **`meta_description`:** resumo direto e frontal da tese entre **140 e 160 caracteres**.
- **`tags`:** de **3 a 5** termos padronizados em `kebab-case` (ex.: `arquitetura-de-dados`, `local-first`, `engenharia-de-software`).

### Proibições no Blog

- Hashtags (`#Tag`) em qualquer parte do texto.
- Títulos genéricos ou caça-cliques.
- Referências bibliográficas fabricadas ou não verificáveis.

---

## Módulo 2: Post para LinkedIn

**Faixa:** 150 a 350 palavras. Leitura rápida em celular, voltada para provocar reflexão prática e conversa qualificada entre pares.

### Estrutura Obrigatória

- **Gancho (primeiras 2 linhas):** define se o leitor clica em `...ver mais`. Abra com constatação contraintuitiva, erro recorrente observado na prática ou tensão real do setor.
- **Respiro visual (mobile-first):** parágrafos curtos de 1 a 3 frases, separados por linha em branco.
- **Foco único:** defenda apenas uma ideia central por post. Descarte desvios paralelos.
- **Aterramento:** traga 2 ou 3 pontos práticos no meio do texto. Evite usar lista com `**Rótulo:**` em todos os itens de forma mecânica; varie entre frases corridas curtas e bullets limpos.
- **Fechamento com pergunta de debate:** termine com pergunta específica ancorada na operação do leitor (ex.: *"Onde você traça o limite entre manter o dashboard atual e simplificar o pipeline?"*).
- **Sem links externos no corpo:** links no corpo reduzem distribuição no feed; se necessário, oriente o leitor a colocar o link no primeiro comentário.

### Bloco de Hashtags (Regras Anti-Cringe)

Após uma linha em branco no final do post, inclua exatamente **3 a 5 hashtags**:

- **Formato:** *PascalCase* separadas por espaço (ex.: `#EngenhariaDeDados #ArquiteturaDeSoftware #LocalFirst #SQL`). Nunca use underscores, hifens ou tudo em minúsculas.
- **Composição:** 1 tag macro do setor + 2 tags de nicho técnico + 1 tag de prática ou ferramenta (opcionalmente mais 1 tag técnica específica).
- **Lista negra absoluta (proibidas):** `#Sucesso`, `#Foco`, `#Inovacao`, `#TransformacaoDigital`, `#FuturoDoTrabalho`, `#DicaDoDia`, `#Gratidao`, `#Mindset`.

### Proibições no LinkedIn

- Bloco YAML (`slug`, `meta_description`, `tags`).
- Links externos (`https://...`) no corpo do post.
- Mais de 5 ou menos de 3 hashtags, ou qualquer termo da lista negra.

---

## Módulo 3: Comentário Estratégico

**Faixa:** 40 a 140 palavras. Aplicável a comentários no LinkedIn, blogs técnicos, newsletters, GitHub Discussions e fóruns especializados.

### Três Submodos

| Submodo | Quando Usar | Foco do Acréscimo |
| :--- | :--- | :--- |
| **Complemento Técnico** | O post acertou a tese, mas deixou um detalhe prático ou caso de borda de fora | Acrescentar mecanismo, métrica observada ou cuidado operacional |
| **Contraponto Construtivo** | Há uma premissa que falha em outro contexto, escala ou restrição | Reconhecer o mérito no cenário original e delimitar onde o modelo quebra |
| **Pergunta Catalisadora** | A discussão ainda está superficial ou binária demais | Formular uma pergunta com trade-off concreto que force a conversa a subir de nível |

### Estrutura em Três Movimentos

1. **Ancoragem real:** cite o ponto exato do autor com suas palavras, provando leitura real (1 frase).
2. **Acréscimo concreto:** adicione dado, experiência prática, condição de contorno ou trade-off real (1 a 3 frases).
3. **Fechamento que eleva o debate:** conclua com critério prático ou pergunta cirúrgica (1 frase).

### Lista Negra de Bajulação (Anti-Sycophancy)

Nunca abra nem recheie comentários com: *"Excelente post!"*, *"Ótimo artigo!"*, *"Parabéns pelo post!"*, *"Concordo plenamente!"*, *"Muito pertinente!"*, *"Que reflexão incrível!"*, *"Adorei o texto!"* ou *"Sensacional!"*. Também proibido encerrar com autopromoção disfarçada ou links para o próprio conteúdo sem solicitação.

### Proibições no Comentário

- Hashtags e metadados YAML.
- Respostas genéricas que serviriam para qualquer outro post.
- Passar de 140 palavras (acima disso, o texto vira um post próprio e pede outro canal).

---

## Módulo 4: E-mail ou Comunicado Executivo

**Faixa:** 100 a 300 palavras. Ambiente corporativo, alinhamento técnico entre áreas e tomada de decisão.

### Estrutura Obrigatória

- **Assunto cirúrgico:** primeira linha no formato `Assunto: [Contexto/Projeto] Ação ou decisão necessária`.
- **BLUF (Bottom Line Up Front):** o primeiro parágrafo entrega o objetivo, a recomendação ou a decisão pendente. Sem saudação longa nem introdução literária.
- **Contexto e trade-offs:** o segundo parágrafo resume fatos, dados consolidados, causa raiz e o que se ganha ou perde em cada cenário.
- **Opções e próximos passos:** liste 2 a 3 caminhos viáveis, indicando qual você recomenda (priorizando controle, segurança e sustentabilidade), com responsáveis e prazos claros.
- **Registro sóbrio:** respeitoso, direto e livre de oralidade (`pra`, `pro`, `tá`, `né`, `tô`, `vc`), mantendo distância de jargão corporativo vazio.

### Proibições no E-mail

- Bloco YAML ou hashtags.
- Abertura prolixa antes do pedido principal.
- Decisão sem dono nem prazo definidos.

---

## Protocolo de Derivação Multi-canal

Ao converter um texto âncora para dois ou mais canais:

1. **Extraia o núcleo factual:** liste números, datas, entidades, fontes e a tese central. Esse núcleo não muda entre canais.
2. **Defina um ângulo por canal:** o blog cobre a arquitetura completa; o LinkedIn foca em uma única tensão; o comentário reage a uma frase específica; o e-mail isola decisão, risco e prazo.
3. **Reescreva do zero por formato:** não recorte o 1º parágrafo do blog para colar no LinkedIn, nem transforme bullets do e-mail em comentário.
4. **Rode a checagem de não-vazamento:** confirme que YAML ficou só no blog, hashtags só no LinkedIn e `Assunto:` só no e-mail.
