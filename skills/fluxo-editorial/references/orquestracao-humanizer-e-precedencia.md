# Orquestração com `humanizer` e Matriz de Precedência

## Sumário

- [Contrato de Composição com `humanizer`](#contrato-de-composi%C3%A7%C3%A3o-com-humanizer)
- [As Três Passagens Obrigatórias da Etapa 4](#as-tr%C3%AAs-passagens-obrigat%C3%B3rias-da-etapa-4)
- [Matriz Completa de Precedência](#matriz-completa-de-preced%C3%AAncia)
- [Fronteiras Bilaterais no Repositório](#fronteiras-bilaterais-no-reposit%C3%B3rio)
- [Auditoria Determinística com `channel_lint.py`](#auditoria-determin%C3%ADstica-com-channel_lintpy)

---

## Contrato de Composição com `humanizer`

A skill `fluxo-editorial` não duplica o catálogo da Wikipédia nem substitui a skill `humanizer`. Ela executa o refinamento de `humanizer` como Etapa 4 obrigatória sobre o rascunho já adaptado ao canal, preservando as regras físicas de plataforma e a integridade factual.

Ordem correta de execução:

1. **Calibragem e roteamento** (Etapa 1) define o canal e o objetivo.
2. **Voz e arco argumentativo** (Etapa 2) estrutura tese, tensão e aterramento.
3. **Adaptação formal** (Etapa 3) molda tamanho, blocos, metadados e taxonomia do canal.
4. **Refinamento via `humanizer`** (Etapa 4) remove padrões sintéticos, ajusta cadência e valida preservação factual.

---

## As Três Passagens Obrigatórias da Etapa 4

### 1. Diagnóstico (*Scan & Tell*)

Varra o texto adaptado procurando:

- **Léxico típico de IA:** termos de baixa perplexidade e inflação de importância (`divisor de águas`, `cenário dinâmico`, `farol de inovação`, `vale ressaltar`, `em última análise`, `mergulhar fundo`, `robusto`, `perfeito`, `sem atrito`).
- **Estruturas mecânicas:** falsos contrastes (`não se trata apenas de X, mas sim de Y`), tríades compulsivas de adjetivos e cláusulas finais em gerúndio vazio (`garantindo assim...`, `permitindo assim...`).
- **Simetria sintática:** frases seguidas com tamanho e cadência quase idênticos.
- **Hedging defensivo:** qualificadores que enfraquecem afirmações sem necessidade factual (`é importante notar que`, `pode-se dizer que talvez`).
- **Resíduos de RLHF:** saudações, desculpas, entusiasmos artificiais e encerramentos como `Certamente!` ou `Espero ter ajudado!`.

### 2. Reescrita com as 9 Alavancas

Aplique as alavancas de `humanizer` respeitando os limites do canal:

1. **Perplexidade lexical:** troque abstrações corporativas por substantivos e verbos concretos do domínio.
2. **Burstiness:** alterne frases curtas e médias/longas (no LinkedIn, respeite o teto de 3 frases por parágrafo; no comentário, mantenha leitura ágil).
3. **Cirurgia de hedging:** preserve incerteza apenas quando ela vier dos dados originais.
4. **Achatamento estrutural seletivo:** desmonte listas supérfluas na prosa do blog, mas mantenha o bloco único de "O Como Fazer", a seção "Para Aprofundar", as opções do e-mail e o respiro mobile do LinkedIn.
5. **Especificidade:** leve números, ferramentas e situações reais para o sujeito das frases.
6. **Calibração de tom:** elimine solenidade vazia e tom de assistente cortês.
7. **Transições naturais:** corte conectivos escolares (`Além disso`, `Por fim`, `Em conclusão`) quando a lógica entre frases já fizer a ligação.
8. **Normalização de pontuação:** reduza travessões e dois-pontos retóricos; prefira pontos finais e vírgulas diretas.
9. **Limpeza de RLHF:** remova qualquer preâmbulo ou despedida de modelo.

### 3. Auditoria Reversa

Antes de entregar:

- **Fidelidade factual:** cada número, data, nome próprio, métrica e alegação do rascunho original continua idêntico?
- **Fidelidade bibliográfica:** as fontes em **Para Aprofundar** do blog são reais e verificáveis?
- **Leitura em voz alta:** há tropeços de ritmo, repetições ou tom artificial de chatbot?
- **Conformidade de canal:** o bloco YAML existe apenas no blog? As hashtags existem apenas no LinkedIn? O comentário evitou bajulação? O e-mail abre com `Assunto:` e BLUF?

---

## Matriz Completa de Precedência

| Dimensão | Canal (`modulos-de-canal.md`) | Voz Padrão | `humanizer` | Regra de Desempate |
| :--- | :--- | :--- | :--- | :--- |
| **Fatos, números e fontes** | Exige fontes reais no Blog | Defende rigor | Proíbe alucinação | **Integridade factual vence sempre** |
| **Quebra de parágrafos** | Mobile 1–3 frases no LinkedIn; 2–4 no Blog | Ritmo fluido | Achatamento estrutural | **Canal vence** |
| **Listas e opções** | 1 bloco no Blog; 2–3 opções no E-mail | Ação concreta | Prefere prosa corrida | **Canal vence** |
| **BLUF vs. cena em 1ª pessoa** | E-mail exige BLUF no 1º parágrafo | Abertura em cena | Indiferente | **Canal vence** (BLUF no e-mail) |
| **Metadados e taxonomia** | YAML só no Blog; hashtags só no LinkedIn | Não se aplica | Remove ruído | **Canal vence** (nunca misturar) |
| **Registro e oralidade** | E-mail proíbe oralidade (`pra`, `tá`, `vc`) | Café com leigo inteligente | Permite proximidade | **Canal vence** no e-mail |
| **Cadência, léxico e clichês** | Não conflita | Alinhado | 9 alavancas | **`humanizer` vence** |
| **Pontuação (travessões, `:`)** | Sem `**Rótulo:**` mecânico no LinkedIn | Clareza direta | Reduz travessões e `:` | **`humanizer` vence** |
| **Amostra pessoal do usuário** | Respeita formato do canal | Voz padrão | Personal Voice Override | **Amostra vence** sobre voz padrão |

---

## Fronteiras Bilaterais no Repositório

| Skill | Quando Acionar | Por Que Não Usar Outra |
| :--- | :--- | :--- |
| **`fluxo-editorial`** | Artigos, blogs, LinkedIn, comentários estratégicos, e-mails executivos, escolha do canal ideal e derivação multi-canal com voz autoral + `humanizer` | Combina roteamento, arquitetura de argumento, metadados/regras de plataforma e refinamento de prosa |
| **`humanizer`** | Texto já pronto e formatado quando o usuário só quer remover marcas de IA e melhorar naturalidade | Evita impor protocolo de canal, YAML, hashtags ou calibração de voz não solicitados |
| **`scientific-writing`** | TCCs, dissertações, teses, monografias e artigos científicos | Rigor terminológico, impessoalidade, tempos verbais acadêmicos e cautela epistêmica prevalecem |
| **`asd-ste100-ptbr`** | Runbooks, procedimentos operacionais, manuais técnicos e respostas diretas sob escrita controlada | Teto rígido de 22/28 palavras por frase, voz ativa e repetição controlada de termos prevalecem |

---

## Auditoria Determinística com `channel_lint.py`

Quando houver acesso ao terminal, execute o linter CLI da skill sobre a peça gerada:

```bash
uv run python <skill_dir>/scripts/channel_lint.py --channel blog artigo.md
uv run python <skill_dir>/scripts/channel_lint.py --channel linkedin post.md --json
uv run python <skill_dir>/scripts/channel_lint.py --channel comentario resposta.md
uv run python <skill_dir>/scripts/channel_lint.py --channel email comunicado.md
```

O script valida deterministicamente 14 regras (`ECO-001` a `ECO-014`): faixa de palavras, vazamento de hashtags/YAML entre canais, contrato YAML do blog (`slug`, `meta_description` de 140–160 chars, 3–5 `tags`), seção `Para Aprofundar`, títulos genéricos, links externos e hashtags anti-cringe em *PascalCase* no LinkedIn, parágrafos longos no LinkedIn, bullets mecânicos `**Rótulo:**`, aberturas bajuladoras em comentários, `Assunto:` e oralidade em e-mails, e clichês comuns de IA/RLHF em todos os canais.

Um resultado `approved: true` (código `0`) garante conformidade estrutural, mas não substitui a revisão editorial humana nem a checagem de veracidade das fontes citadas.
