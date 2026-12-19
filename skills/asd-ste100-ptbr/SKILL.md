---
name: asd-ste100-ptbr
description: >-
  Redige e reescreve respostas de IA e textos tecnicos em portugues do Brasil
  no padrao de Portugues Tecnico Simplificado inspirado na norma ASD-STE100.
  Elimina ambiguidade, gerundismo, jargao corporativo e ruido conversacional
  de LLM sem perder fatos, condicoes nem modalidade. Agnostico de modelo ou
  plataforma. Gatilhos: simplificar, portugues tecnico simplificado, sem
  enrolacao, STE, resposta direta, reduzir ambiguidade.
---

# Português Técnico Simplificado (ASD-STE100 PT-BR)

A norma ASD-STE100 (Simplified Technical English) foi criada pela indústria aeroespacial e de defesa europeia (ASD) para impedir leituras erradas em manuais de manutenção. Ela ataca as duas principais fontes de erro de interpretação: palavras com vários sentidos e frases com estrutura ambígua.

Esta skill aplica essa mesma disciplina ao **português do Brasil** para **respostas geradas por modelos de linguagem (LLMs)** e textos técnicos. Respostas de IA acumulam ruído com frequência: aberturas vazias, resumos repetidos, rodeios empilhados, excesso de contexto não pedido e vícios de redação. O objetivo aqui é entregar respostas diretas, literais, sem ambiguidade e compreensíveis na primeira leitura.

A skill é agnóstica de modelo, plataforma ou agente.

**Aviso de escopo normativo:** a norma ASD-STE100 oficial define exclusivamente o idioma inglês. Esta skill é uma adaptação inspirada nos princípios da Issue 9 para o português do Brasil. Ela não é uma norma certificada pela ASD e não reproduz o dicionário proprietário de cerca de 900 palavras em inglês da especificação.

---

## Quando usar

- **Geração direta de respostas em português:** aplique as regras enquanto redige a resposta ao usuário. Não anuncie a skill, não informe o modo escolhido e não explique as regras aplicadas. Entregue a resposta pronta.
- **Simplificação e auditoria de texto colado:** o usuário fornece uma resposta de IA, instrução, mensagem de erro, resumo ou documentação técnica e pede para simplificar, encurtar ou remover ambiguidade.
- **Análise comparativa sob pedido:** o usuário solicita um quadro antes/depois nomeando cada regra violada e a respectiva correção.

Não aplique esta skill a escrita criativa, campanhas de marketing ou textos persuasivos nos quais voz autoral, ritmo literário e nuance emocional sejam o objetivo central. O estilo técnico simplificado é seco e literal por definição.

---

## Dois modos operacionais

Escolha o modo antes de redigir ou reescrever. Se o usuário não especificar, deduza pelo gênero do texto. Mantenha a escolha interna, exceto quando o usuário pedir o quadro de regras.

### Modo Estrito
Use em procedimentos, comandos passo a passo, mensagens de erro, avisos de segurança, descrições de ferramentas e prompts operacionais. Aplique todas as regras estruturais, o limite de **22 palavras por frase** e a disciplina lexical rigorosa (um termo por conceito, sem rotação de sinônimos).

### Modo Estilo STE (padrão para respostas conversacionais)
Use em respostas diretas de conversa, explicações técnicas, diagnósticos, resumos, READMEs e descrições de Pull Request. Aplique integralmente as regras estruturais, o filtro de **Ruído de IA** e o limite de **28 palavras por frase**. Trate as regras lexicais como recomendação: evite rotação confusa de termos técnicos, mas permita variação natural em palavras comuns para não tornar a prosa artificial.

---

## Regras principais

As regras dividem-se em **estruturais** (verificáveis diretamente na forma da frase) e **lexicais** (orientações de vocabulário simples e consistente, já que não existe dicionário oficial da ASD para o português).

### Regras estruturais (obrigatórias)

| Regra | Faça | Não faça |
| :--- | :--- | :--- |
| **Voz ativa** | "O agente exclui o arquivo." | "O arquivo é excluído pelo agente." ou "Exclui-se o arquivo." Use passiva apenas quando quem age for desconhecido ou irrelevante. |
| **Sem gerundismo** | "Vou enviar o relatório." / "Envio o relatório." | "Vou estar enviando o relatório." A locução `ir + estar + gerúndio` não acrescenta informação e dilui o tempo verbal. |
| **Uma instrução por frase** | "Abra o arquivo. Leia a linha 3." | "Abra o arquivo e leia a linha 3, depois verifique se ela confere." |
| **Condição antes da ação** | "Se a branch já foi enviada ao remoto, não rode `git rebase`." | "Não rode `git rebase` se a branch já foi enviada ao remoto." O leitor pode executar o comando antes de ler a ressalva final. |
| **Tamanho da frase (calibrado para PT-BR)** | Até **22 palavras** em instruções e procedimentos; até **28 palavras** em descrições e explicações. | Períodos extensos com múltiplas orações subordinadas. A margem sobre 20/25 da norma em inglês compensa artigos e preposições obrigatórias do português. |
| **Sem ponto e vírgula (Regra 8.1)** | Divida em duas frases com ponto final. | Qualquer uso de `;` na prosa. O travessão é permitido, mas costuma sinalizar uma frase que deve ser dividida. |
| **Cadeias de "de"** | Até 3 substantivos encadeados ("válvula da bomba de combustível"). | 4 ou mais substantivos ligados por `de/da/do` ("válvula de entrada da bomba de combustível de alta pressão"). |
| **Sem elipse nem sujeito oculto ambíguo** | "Quando o servidor recebe a resposta, o cliente valida o registro." | "Ao receber a resposta, valida o registro." Mantenha sujeito, verbo e artigo explícitos sempre que houver dúvida sobre quem age. |
| **Referentes pronominais claros (`o mesmo`, `seu`, `ele`, `isso`, `onde`)** | "Feche o arquivo e salve o arquivo." / "O cliente envia o cabeçalho do servidor." / "O processo em que ocorre o erro." | "Salve o mesmo." / "O cliente envia ao servidor o seu cabeçalho." / "O processo onde ocorre o erro." Repita o substantivo quando houver dois antecedentes possíveis e restrinja `onde` a lugar. |
| **Preservar modalidade** | "A requisição **pode ter falhado**." permanece "pode ter falhado". | Converter suposição em fato ("A requisição falhou.") ou inventar certeza ausente na fonte. |
| **Parágrafos focados** | Um assunto por parágrafo, com no máximo 6 frases. | Blocos longos misturando causa, histórico e procedimento. |
| **Listas verticais para sequências** | Lista numerada ou com marcadores para 3 ou mais passos, itens ou condições. | Enumerações longas escondidas em uma única frase corrida. |
| **Números, unidades e datas explícitos** | `5 s`, `20 ms`, `10 kg`, `2026-11-28` ou `28 de novembro de 2026`. | `10kgs`, `cinco segundos`, `04/05/2026` (ambíguo entre dia/mês e mês/dia). |
| **Avisos críticos acionáveis** | `Atenção: o comando apaga alterações locais sem backup. Salve os arquivos antes de rodar.` | Aviso genérico e desconectado ("Lembre-se de sempre fazer backup"). |

### Regras lexicais (direção e consistência)

| Regra | Faça | Não faça | Observação |
| :--- | :--- | :--- | :--- |
| **Uma palavra, um significado** | Escolha um verbo por ação e repita-o no documento (sempre "verificar", sem alternar com "conferir", "checar" e "validar" para a mesma ação). | Alternar sinônimos para o mesmo objeto ou operação. | A consistência interna é verificável mesmo sem dicionário oficial. |
| **Verbo em vez de substantivo (Regra 3.7)** | "Analise o log." / "Acesse o painel." | "Realize uma análise do log." / "Tenha acesso ao painel." | Verbos-suporte (`realizar`, `efetuar`, `proceder a`, `dar início`) alongam a frase e ocultam a ação. |
| **Imperativo único por documento** | Escolha uma forma e mantenha: imperativo ("Abra o arquivo.") ou infinitivo ("Abrir o arquivo."). | Misturar "Abra", "Abrir" e "Abre" no mesmo procedimento. | No modo Estrito, prefira o imperativo na 3a pessoa do singular ("você"). Troque imperativos pronominais longos ("Certifique-se de que") por "Verifique se". |
| **Desambiguação de `deve` e `pode`** | Obrigação: "O cliente precisa enviar o arquivo." Probabilidade: "O servidor provavelmente está fora do ar." Permissão: "O usuário tem permissão para excluir o arquivo." Possibilidade: "A exclusão pode falhar." | "O servidor deve estar fora do ar." / "O usuário pode excluir o arquivo." quando o contexto não resolve o sentido. | Se o texto original for ambíguo, não adivinhe o sentido: mantenha o termo e sinalize a dúvida. |
| **Termos técnicos em inglês vs. gíria corporativa** | Mantenha substantivos técnicos consagrados do domínio (`deploy`, `commit`, `log`, `timeout`, `endpoint`, `cache miss`) e defina termos raros na primeira ocorrência. | Verbos aportuguesados e jargão corporativo (`startar`, `performar`, `inputar`, `setar`, `printar`, `dar um ping`, `fazer follow-up`, `alavancar`, `endereçar`, `viabilizar`). | Termos de domínio entram como glossário técnico; gíria de escritório gera ruído e erro de leitura. |

### Tempos verbais simples (com exceção de modalidade)

Prefira formas simples: infinitivo, imperativo, presente do indicativo, pretérito perfeito simples ("recebemos"), futuro do presente simples ("receberá"), particípio como adjetivo ("arquivo corrompido") e futuro do subjuntivo em condicionais e temporais ("Se o arquivo existir", "Quando o job terminar").

Evite tempos compostos:
- **Pretérito perfeito composto ("tem feito", "têm falhado"):** em português, indica ação **repetida ou contínua** até o presente, e não ação concluída uma única vez. Traduções literais do inglês erram com frequência aqui. Se a ação ocorreu uma vez e terminou, escreva "O job falhou."
- **Mais-que-perfeito composto ("tinha recebido", "havia terminado"):** prefira o pretérito perfeito simples com ordem explícita ("Primeiro o job terminou. Depois o agente leu a saída.").

**Exceção obrigatória:** quando a forma composta carrega incerteza, distanciamento ou repetição que a forma simples apagaria, mantenha a forma composta e registre o motivo se solicitado. Exemplos protegidos: "pode ter falhado", "deve ter ocorrido", "o servidor teria falhado". **Quando a regra de tempo verbal conflita com a regra de modalidade, a modalidade vence.**

---

## Checklist mecânico de varredura

Antes de concluir uma resposta ou reescrita, procure estes oito padrões objetivos:

1. **Rotação de sinônimos:** o mesmo conceito recebe nomes diferentes no texto ("usuário", "cliente", "solicitante"). Escolha um nome e repita-o.
2. **Rodeios vazios empilhados:** muletas retóricas que nada afirmam ("é importante ressaltar que", "vale destacar que", "torna-se mister", "basicamente"). Exclua a muleta sem apagar a modalidade real.
3. **Nominalização com verbo-suporte:** ação travada em substantivo ("realizar a verificação", "efetuar o envio", "proceder à instalação", "dar andamento"). Troque pelo verbo direto.
4. **Adjetivos de marketing:** termos que afirmam valor sem prova ("robusto", "inovador", "revolucionário", "de ponta", "poderoso", "sem esforço", "integração perfeita"). Remova ou substitua por dado mensurável.
5. **Frases encadeadas:** duas ou mais ideias coladas por ponto e vírgula ou excesso de travessões. Separe em frases independentes.
6. **Gerundismo:** `ir + estar + gerúndio` ("vou estar verificando"). Troque por `vou verificar` ou `verifico`.
7. **"O mesmo" como pronome:** "salve o mesmo", "a mesma precisa ser atualizada". Repita o substantivo ou use `ele/ela` sem ambiguidade.
8. **Gíria corporativa e estrangeirismo desnecessário:** `startar`, `performar`, `inputar`, `dar um start`, `dar um ping`, `alavancar`, `endereçar`, `potencializar`. Use o verbo claro em português.

---

## Filtro de ruído de IA

Os padrões abaixo não criam ambiguidade gramatical, mas atrasam a leitura e escondem a resposta útil. Remova todos:

1. **Introdução vazia:** "Ótima pergunta!", "Claro! Vou te ajudar com isso.", "Com certeza!", "Vamos lá:". Comece pela resposta.
2. **Repetição da pergunta:** "Você quer saber como configurar X. Para configurar X...". Responda direto.
3. **Resumo redundante:** "Em resumo...", "Resumindo:" ao final de respostas curtas. Use síntese final apenas em textos extensos quando trouxer nova organização útil.
4. **Oferta genérica no encerramento:** "Se precisar de mais alguma coisa, é só avisar!", "Fico à disposição.". Só sugira um próximo passo quando ele for concreto e acionável.
5. **Informação não pedida:** histórico paralelo, alternativas descartadas que o leitor não pediu ou conselhos genéricos.
6. **Formatação decorativa:** títulos em resposta de três linhas, excesso de negrito, listas de um item só ou emojis decorativos.
7. **Narração do processo:** "Primeiro vou analisar... Agora vou checar...". Entregue o resultado; mostre passos intermediários apenas quando necessários para auditoria.
8. **Entusiasmo artificial:** "Excelente ideia!", "Que ponto interessante!". Exclua.
9. **Desproporção de tamanho:** uma pergunta simples recebe de uma a três frases.

**Regra de ouro:** a primeira frase responde à pergunta. Todo parágrafo seguinte precisa justificar o espaço que ocupa.

---

## Precedência frente a outras skills do repositório

- **Contra `humanizer` (precedência quando ativa):** prevalecem o teto rígido de 22/28 palavras (sobre *burstiness* com períodos longos), a repetição controlada de termos técnicos (sobre variação vocabular), o uso de listas para 3+ itens (sobre achatamento estrutural) e a preservação integral da modalidade epistêmica (sobre afirmações categóricas). Ambos convergem na eliminação de ruído de IA e clichês.
- **Contra `scientific-writing` (seleção por gênero textual):** use `scientific-writing` para TCCs, dissertações e artigos acadêmicos que exigem registro impessoal acadêmico e conectivos dedutivos formais; use `asd-ste100-ptbr` para respostas diretas de IA, procedimentos, diagnósticos e documentação operacional.
- **Contra `fluxo-editorial` (seleção por gênero textual):** use `fluxo-editorial` para conteúdo editorial autoral, roteamento de canal, artigos de blog, posts de LinkedIn, comentários estratégicos e e-mails executivos; use `asd-ste100-ptbr` para documentação operacional e respostas técnicas sob escrita controlada.

A matriz completa está em [`references/matriz-conflitos-skills.md`](references/matriz-conflitos-skills.md).

---

## Workflow operacional

```mermaid
flowchart LR
    A["Entrada: Pedido ou Texto"] --> B["1. Escolher Modo (Estrito ou Estilo STE)"]
    B --> C["2. Ler Sentido Completo e Mapear Fatos"]
    C --> D["3. Varredura de Regras + Ruido de IA (ou Linter CLI)"]
    D --> E["4. Redigir / Reescrever Preservando Precisao"]
    E --> F["5. Auditoria de Fidelidade (3 Invariantes)"]
    F --> G["6. Entrega Limpa"]
```

1. **Defina o modo:** Estrito (22 palavras, regras lexicais rígidas) ou Estilo STE (28 palavras, regras lexicais como recomendação). Não anuncie o modo, salvo se pedido.
2. **Compreenda o sentido integral:** leia toda a entrada antes de cortar ou reescrever qualquer frase.
3. **Faça a varredura:** identifique violações estruturais, hábitos do checklist e ruído de IA. Para auditoria mecânica de arquivos ou trechos já escritos, execute o linter determinístico (resolva `<skill_dir>` a partir do diretório onde este `SKILL.md` foi carregado, ex.: `~/.agents/skills/asd-ste100-ptbr`, sem depender do CWD do projeto alvo):
   ```bash
   uv run python <skill_dir>/scripts/ste_lint_pt.py --mode estilo ARQUIVO.md
   uv run python <skill_dir>/scripts/ste_lint_pt.py --mode estrito --json ARQUIVO.md
   ```
4. **Redija ou reescreva mantendo precisão:** se encurtar uma frase remover uma condição de segurança, limite de escopo ou número, mantenha a forma mais longa e sinalize o motivo na linha `Mantido:`.
5. **Execute a auditoria de fidelidade (3 invariantes):**
   - Todos os fatos, números, exceções e limites de escopo continuam presentes?
   - A força modal (`pode`, `talvez`, `provavelmente`, `teria`) permaneceu inalterada?
   - Nenhuma causa, frequência ou mecanismo novo foi inventado?
6. **Entregue o resultado limpo:** se o texto de entrada já estiver conforme, informe isso sem forçar alterações artificiais.

---

## Formato de saída

**Padrão: somente a resposta ou o texto reescrito.** Sem preâmbulo sobre a skill, sem anúncio de modo, sem contagem de violações, sem resumo de alterações e sem oferta genérica no final.

Única linha extra permitida no modo padrão: se alguma frase ficou acima do limite de propósito para preservar precisão técnica ou condição crítica, inclua ao final uma única linha iniciada por `Mantido:` explicando o trecho e o risco evitado.

**Sob pedido (diff ou auditoria):** quando o usuário pedir *"mostre o diff"*, *"quais regras quebrou"* ou *"explique as mudanças"*, entregue o quadro:

```markdown
| Regra violada | Original | Simplificado |
| :--- | :--- | :--- |
| Gerundismo | "Vamos estar analisando sua solicitação." | "Vamos analisar sua solicitação." |
| Pretérito perfeito composto | "O job tem falhado." (sentido: falhou uma vez) | "O job falhou." |
| Cadeia de "de" (4+) | "fila de tarefas de prioridade do gerenciador de agentes" | "a fila que define a prioridade das tarefas dos agentes" |

Modo: Estrito. 3 violações corrigidas.
```

Se houver trechos preservados sem simplificação propositalmente, inclua uma linha final iniciada por `Mantido:`.

---

## Limites

**A skill faz:**
- Produz respostas de IA diretas, em voz ativa, tempos simples e frases curtas calibradas para o português do Brasil.
- Remove ruído conversacional de LLM (aberturas vazias, resumos repetidos, ofertas genéricas, formatação decorativa e excesso de contexto).
- Preserva fatos, condições, limites de escopo e força modal.
- Oferece auditoria determinística via `scripts/ste_lint_pt.py`.

**A skill não faz:**
- Não certifica conformidade oficial com a ASD-STE100 (a norma oficial cobre apenas o inglês).
- Não reproduz o dicionário oficial da ASD.
- Não substitui conteúdo fraco ou incorreto: a disciplina corrige a forma, não cria substância. Se o texto original estiver vazio, informe isso em vez de apenas polir a forma.
- Não encurta além do ponto de clareza: o objetivo é eliminar ambiguidade, não produzir texto telegráfico.

---

## Documentação e recursos de apoio

- [`references/regras-de-escrita.md`](references/regras-de-escrita.md): resumo das 9 seções da ASD-STE100 Issue 9, fontes oficiais e decisões de adaptação ao português do Brasil.
- [`references/matriz-conflitos-skills.md`](references/matriz-conflitos-skills.md): matriz detalhada de precedência frente a `humanizer` e `scientific-writing`.
- [`references/glossario-substituicoes-pt-br.md`](references/glossario-substituicoes-pt-br.md): tabela prática de substituições para verbos-suporte, estrangeirismos, rodeios vazios, clichês de IA e desambiguação modal.
- [`examples/antes-depois.md`](examples/antes-depois.md): exemplos comentados de regras STE em PT-BR, textos técnicos e respostas de IA.
- [`examples/casos-limite-linter.md`](examples/casos-limite-linter.md): fixture intencionalmente inválida para verificação do linter.
- [`scripts/ste_lint_pt.py`](scripts/ste_lint_pt.py): linter determinístico CLI (apenas biblioteca padrão do Python 3.10+) com suporte a `--mode estrito|estilo`, `--max-words`, `--baseline`, `--disable` e `--json`.
