# Glossário de substituições práticas (PT-BR)

Este guia oferece substituições diretas para os vícios mais comuns em textos técnicos e respostas de IA em português do Brasil. Ele não reproduz o dicionário oficial em inglês da ASD-STE100; funciona como referência prática para aplicar o princípio de vocabulário simples e consistente.

## Sumário

- [1. Nominalizações com verbo-suporte](#1-nominalizações-com-verbo-suporte)
- [2. Jargão corporativo e estrangeirismos desnecessários](#2-jargão-corporativo-e-estrangeirismos-desnecessários)
- [3. Adjetivos de marketing e intensificadores vazios](#3-adjetivos-de-marketing-e-intensificadores-vazios)
- [4. Rodeios vazios vs. modalidade epistêmica](#4-rodeios-vazios-vs-modalidade-epistêmica)
- [5. Desambiguação de `deve` e `pode`](#5-desambiguação-de-deve-e-pode)
- [6. Pronomes, relativas e gerundismo](#6-pronomes-relativas-e-gerundismo)

---

## 1. Nominalizações com verbo-suporte

| Evite (verbo-suporte + substantivo) | Prefira (verbo direto) |
| :--- | :--- |
| realizar uma análise / fazer a análise | analisar |
| efetuar a verificação / fazer uma verificação | verificar |
| proceder à instalação / realizar a instalação | instalar |
| efetuar o pagamento | pagar |
| efetuar o envio / realizar o envio | enviar |
| executar a remoção / realizar a exclusão | excluir |
| conduzir um teste / realizar testes | testar |
| dar início a | iniciar |
| dar continuidade a / dar andamento a | continuar |
| tomar uma decisão | decidir |
| ter acesso a | acessar |
| ter conhecimento de | saber |
| disponibilizar o acesso | liberar o acesso / permitir acessar |
| providenciar a correção | corrigir |
| promover a atualização | atualizar |

---

## 2. Jargão corporativo e estrangeirismos desnecessários

| Evite | Prefira |
| :--- | :--- |
| dar um start / startar | iniciar |
| dar um ping | contatar / avisar |
| fazer um follow-up | acompanhar |
| dar um refresh | atualizar |
| dar um check | verificar |
| dar um reset | reiniciar / restaurar |
| performar | executar / operar / render (conforme o contexto) |
| inputar | inserir / informar |
| setar | definir / configurar |
| printar | imprimir / exibir |
| endereçar o problema | resolver o problema / tratar o problema |
| alavancar | aumentar / acelerar / usar |
| agregar valor | melhorar / reduzir custo / economizar tempo (use o ganho concreto) |
| viabilizar | permitir |
| potencializar / impulsionar | aumentar / acelerar |

**Política de termos técnicos em inglês:** mantenha substantivos consagrados do domínio sem tradução forçada (`deploy`, `commit`, `branch`, `token`, `log`, `timeout`, `endpoint`, `cache miss`, `pipeline`, `pull request`). Defina termos menos conhecidos na primeira menção quando o leitor não for especialista.

---

## 3. Adjetivos de marketing e intensificadores vazios

| Evite | Como corrigir |
| :--- | :--- |
| robusto, poderoso, de ponta, de última geração | Troque pela propriedade verificável (ex.: "suporta até 10.000 requisições por segundo"). |
| inovador, revolucionário, disruptivo, game-changer | Exclua e descreva o que o recurso faz de diferente. |
| sem esforço, sem complicação, integração perfeita | Descreva o número real de etapas ou pré-requisitos (ex.: "exige um arquivo YAML de 5 linhas"). |
| ultrarrápido, drasticamente mais rápido | Informe a latência ou o ganho percentual medido (ex.: "reduziu a latência de 420 ms para 95 ms"). |

---

## 4. Rodeios vazios vs. modalidade epistêmica

**Corte sempre (rodeios vazios sem conteúdo factual):**

- "é importante ressaltar que..."
- "vale destacar que..." / "vale a pena mencionar que..."
- "é fundamental notar que..."
- "torna-se mister salientar que..."
- "cumpre observar que..."
- "basicamente..." / "na prática, essencialmente..."
- "no cenário atual..." / "em última análise..."

**Preserve sempre (modalidade epistêmica que expressa incerteza ou hipótese real):**

- "pode ter falhado"
- "talvez o servidor esteja indisponível"
- "provavelmente a causa é um timeout"
- "o serviço teria reiniciado antes do corte"
- "isso pode acontecer quando a fila enche"

---

## 5. Desambiguação de `deve` e `pode`

| Expressão ambígua | Sentido 1 (reescrita clara) | Sentido 2 (reescrita clara) |
| :--- | :--- | :--- |
| "O cliente **deve** enviar o cabeçalho." | **Obrigação:** "O cliente precisa enviar o cabeçalho." | **Probabilidade:** "O cliente provavelmente envia o cabeçalho." |
| "O disco **deve** estar cheio." | **Obrigação:** "O disco precisa ficar cheio." | **Probabilidade:** "O disco provavelmente está cheio." |
| "O usuário **pode** apagar o registro." | **Permissão:** "O usuário tem permissão para apagar o registro." | **Possibilidade:** "O usuário consegue apagar o registro." |
| "A API **pode** retornar erro 503." | **Possibilidade técnica:** manter "A API pode retornar erro 503." (aqui não há leitura de permissão). | — |

Quando o texto de entrada não deixar claro qual sentido o autor quis expressar, mantenha o verbo original e sinalize a ambiguidade em vez de assumir uma interpretação.

---

## 6. Pronomes, relativas e gerundismo

| Problema | Evite | Prefira |
| :--- | :--- | :--- |
| **Gerundismo** | "Vamos estar verificando o erro." | "Vamos verificar o erro." |
| **`O mesmo` como pronome** | "Valide o arquivo e mova o mesmo." | "Valide o arquivo e mova o arquivo." ou "Valide e mova o arquivo." |
| **Possessivo `seu` ambíguo** | "O cliente envia ao servidor o seu certificado." | "O cliente envia ao servidor o certificado do cliente." |
| **Uso indevido de `onde`** | "A etapa onde ocorre a falha." | "A etapa em que ocorre a falha." |
| **Sujeito oculto ambíguo** | "Quando o job termina, envia o alerta." | "Quando o job termina, o monitor envia o alerta." |
| **Imperativo pronominal longo** | "Certifique-se de que o arquivo existe." | "Verifique se o arquivo existe." |
