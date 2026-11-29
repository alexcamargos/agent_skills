# Exemplos antes e depois

## Sumário

- [Parte 1: regras centrais adaptadas ao português do Brasil](#parte-1-regras-centrais-adaptadas-ao-português-do-brasil)
- [Parte 2: textos técnicos e saídas de agentes](#parte-2-textos-técnicos-e-saídas-de-agentes)
- [Parte 3: remoção de ruído em respostas conversacionais de IA](#parte-3-remoção-de-ruído-em-respostas-conversacionais-de-ia)

## Parte 1: regras centrais adaptadas ao português do Brasil

Estes exemplos ilustram a aplicação prática das regras estruturais e lexicais em português. São ilustrações parafraseadas dos princípios da linguagem controlada, sem reprodução do dicionário oficial em inglês da ASD.

| Regra | Antes | Depois | Motivo |
| :--- | :--- | :--- | :--- |
| **Um significado por palavra** | "Verifique o sistema." / "Confira as conexões." / "Valide o recebimento." | "Verifique o sistema." / "Verifique as conexões." / "Verifique o recebimento." | Três quase sinônimos levam o leitor a duvidar se a operação é a mesma. |
| **Uma classe gramatical por palavra** | "Controle remoto: controle o volume." | "Use o controle remoto para ajustar o volume." | "Controle" atua como substantivo e verbo na mesma frase. |
| **Verbo de sentido preciso** | "Siga as instruções de segurança." | "Obedeça às instruções de segurança." | "Seguir" pode significar "vir depois" ou "obedecer". |
| **Tempo verbal simples** | "Temos recebido os relatórios técnicos da sede." (sentido: recebemos uma vez) | "Recebemos os relatórios técnicos da sede." | Em português, "temos recebido" expressa repetição, não ação concluída. |
| **Verbo em vez de substantivo** | "Realize uma inspeção do filtro." | "Inspecione o filtro." | O verbo-suporte alonga a frase e esconde a ação principal. |
| **Sem gerundismo** | "Vamos estar enviando o técnico." | "Vamos enviar o técnico." | `Ir + estar + gerúndio` acrescenta palavras sem ganho de significado. |
| **Condição antes da ação** | "Exclua o diretório `build/` apenas se todos os testes passaram." | "Se todos os testes passaram, exclua o diretório `build/`." | Evita que o leitor execute a ação destrutiva antes de ler a condição. |

---

## Parte 2: textos técnicos e saídas de agentes

### Exemplo A: descrição de ferramenta (Modo Estrito)

**Antes:**
> Esta ferramenta vai estar tentando sincronizar o estado entre os diversos backends que tiverem sido configurados, e caso seja detectado um conflito ela poderá resolver o mesmo automaticamente dependendo da estratégia que estiver definida, ou do contrário irá sinalizar o conflito para revisão manual.

**Violações identificadas:**
- Gerundismo (`vai estar tentando`).
- Voz passiva sem agente (`seja detectado`).
- Tempo composto na relativa (`tiverem sido configurados`).
- `O mesmo` usado como pronome (`resolver o mesmo`).
- Múltiplas ações na mesma frase (44 palavras, acima do limite de 22).

**O que permaneceu intacto:** `tenta` e `pode resolver` expressam modalidade e incerteza real. A ferramenta não garante sucesso, então a reescrita também não pode garantir.

**Depois:**
> A ferramenta tenta sincronizar o estado entre os backends configurados. Se a ferramenta encontra um conflito, ela lê a estratégia configurada. Se a estratégia permite resolução automática, a ferramenta pode resolver o conflito sem um usuário. Se a ferramenta não resolve o conflito, ela envia o conflito para revisão manual.

---

### Exemplo B: mensagem de erro com preservação de modalidade (Modo Estrito)

**Antes:**
> Pode ter ocorrido um erro durante o processamento da sua solicitação devido a uma possível incompatibilidade no formato de dados esperado, o que pode ser causado por uma versão desatualizada do cliente.

**Violações identificadas:**
- Três afirmações na mesma frase (32 palavras, acima do limite de 22).
- Nominalização (`durante o processamento da sua solicitação`).

**Preservação crítica de modalidade:** `pode ter ocorrido` e `pode ser causado` refletem que o servidor não tem certeza da causa. Trocar por *"Sua solicitação falhou"* ou *"um cliente desatualizado é a causa mais comum"* criaria afirmações falsas que não existiam no original. **Modalidade sempre vence a regra de tempo simples.**

**Depois:**
> Sua solicitação pode ter falhado. A causa pode ser um formato de dados diferente do formato que o servidor espera. Um cliente desatualizado pode causar essa diferença. Verifique a versão do seu cliente.

---

### Exemplo C: instrução entre agentes (Modo Estrito)

**Antes:**
> Assim que o job anterior tiver sido concluído e desde que nenhum erro tenha sido levantado, o agente seguinte deve proceder ao consumo do artefato de saída, sendo importante ressaltar que às vezes são gerados artefatos parciais em situações de timeout.

**Violações identificadas:**
- Tempos compostos e voz passiva (`tiver sido concluído`, `tenha sido levantado`, `são gerados`).
- Verbo-suporte (`proceder ao consumo`).
- Rodeio vazio (`sendo importante ressaltar que`).
- `Deve` ambíguo (obrigação vs. recomendação).
- Três fatos em uma única frase de 41 palavras.

**Depois:**
> Espere o job anterior terminar sem erros. Depois, leia o artefato de saída. Atenção: um timeout às vezes gera um artefato parcial.

*Nota de fidelidade:* o original apenas avisa que um timeout às vezes gera artefato parcial, sem instruir uma checagem adicional. A reescrita preserva exatamente essa informação sem inventar uma etapa nova.

---

### Exemplo D: prosa de README (Modo Estilo STE, sem fatos inventados)

**Antes:**
> Nossa camada de cache foi projetada para se integrar perfeitamente à sua stack atual, sem complicação e sem dependência de fornecedor; ela alavanca similaridade semântica para reduzir drasticamente os cache misses que tradicionalmente afetam workloads de LLM.

**Violações identificadas:**
- Adjetivos e advérbios de marketing sem medição (`perfeitamente`, `sem complicação`, `drasticamente`).
- Ponto e vírgula ligando duas ideias independentes.
- Gíria corporativa (`alavanca`).
- Voz passiva sem agente (`foi projetada`).
- 37 palavras, acima do limite de 28 do modo Estilo STE.

**Depois:**
> Projetamos nossa camada de cache para funcionar na sua stack atual sem dependência de fornecedor. Ela usa similaridade semântica para reduzir cache misses, um problema recorrente em workloads de LLM.

*Nota de fidelidade:* a reescrita manteve `projetamos ... para` (pois o original declara intenção de projeto, não medição empírica) e não acrescentou explicações externas sobre como caches tradicionais funcionam nem sobre onde os dados ficam armazenados.

---

### Exemplo E: falso cognato do pretérito perfeito composto

**Antes (tradução literal de *"The migration has completed and the old table has been dropped"*):**
> A migração tem concluído e a tabela antiga tem sido removida.

**Violações identificadas:**
- Pretérito perfeito composto usado para ação concluída uma vez (em português, o texto afirma que a migração e a remoção se repetem continuamente).
- Voz passiva composta (`tem sido removida`).

**Depois:**
> A migração terminou. A tabela antiga foi removida.

*Nota de fidelidade:* o original não nomeia quem removeu a tabela. A regra de voz ativa nunca autoriza inventar um sujeito como "o script" ou "o administrador"; nesse caso, a passiva simples preserva a verdade factual.

---

## Parte 3: remoção de ruído em respostas conversacionais de IA

### Exemplo F: dúvida rápida de Git (Modo Estilo STE)

**Antes:**
> Ótima pergunta! Vou te explicar de forma detalhada. Basicamente, o comando `git rebase` é uma ferramenta poderosa que permite reescrever o histórico de commits. Existem várias formas de usar o rebase, como o rebase interativo, o rebase com `--onto` e o rebase automático no `git pull`. Para o seu caso, você vai estar usando `git rebase main` estando na sua branch. Lembre-se de sempre fazer backup antes de operações que alteram o histórico!
>
> **Resumindo:** use `git rebase main` na sua branch.
>
> Se tiver mais alguma dúvida, é só falar!

**Depois:**
> Na sua branch, rode `git rebase main`. O comando reaplica seus commits sobre a versão atual da `main`.
>
> Atenção: se você já enviou esta branch para um repositório compartilhado, não rode `git rebase`, porque ele reescreve o histórico publicado.

**O que mudou:**
- Saíram abertura vazia (`Ótima pergunta!`, `Vou te explicar...`), rodeio (`Basicamente`), adjetivo de marketing (`ferramenta poderosa`), contexto não pedido (outros tipos de rebase), gerundismo (`vai estar usando`), resumo redundante e oferta genérica final.
- O aviso genérico inútil (*"faça backup"*) deu lugar a um cuidado concreto com condição antes da ação.

---

### Exemplo G: diagnóstico de erro em API (Modo Estilo STE)

**Antes:**
> Claro! Com certeza posso te ajudar a entender esse erro. Em primeiro lugar, é importante ressaltar que o código HTTP 429 indica que o cliente realizou um excesso de requisições em um curto intervalo de tempo, onde o servidor acaba rejeitando as chamadas seguintes. No cenário atual de APIs modernas, você precisa estar implementando retentativas com backoff exponencial para estar resolvendo o mesmo. Fico à disposição caso precise de mais detalhes!

**Depois:**
> O código HTTP 429 indica excesso de requisições em um intervalo curto. Por isso, o servidor rejeita as chamadas seguintes. Implemente retentativas com backoff exponencial para respeitar o limite da API.

**O que mudou:**
- Removidos abertura vazia (`Claro! Com certeza...`), rodeio vazio (`é importante ressaltar que`), clichê (`No cenário atual`), uso indevido de `onde`, verbo-suporte (`realizou um excesso`), gerundismo duplo (`estar implementando`, `estar resolvendo`), pronome burocrático (`o mesmo`) e oferta genérica (`Fico à disposição...`).
