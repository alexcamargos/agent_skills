# Taxonomia de Armadilhas Estatísticas, Vieses e Paradoxos Analíticos

Erros em análises exploratórias e diagnósticos de dados frequentemente não decorrem de cálculos matemáticos incorretos, mas de falhas conceituais na amostragem, agregação e interpretação probabilística. 

Este catálogo consolida as principais armadilhas metodológicas enfrentadas por analistas e agentes de inteligência artificial, detalhando a mecânica do erro, exemplos práticos e o protocolo de mitigação.

---

## 🧭 Visão Comparativa das Armadilhas

| Armadilha Metodológica | Mecanismo Central | Risco Principal no Negócio / Decisão | Protocolo de Mitigação |
| :--- | :--- | :--- | :--- |
| **1. Paradoxo de Simpson** | Confundidor e desbalanceamento de pesos na agregação distorcem a tendência global. | Tomar decisões no agregado que prejudicam todos os subgrupos reais. | Segmentação obrigatória pelas variáveis demográficas e operacionais críticas. |
| **2. Viés de Berkson (Colisor)** | Filtrar a amostra condicionando em um efeito comum cria correlação negativa espúria. | Achar que dois atributos positivos se repelem ou se anulam mutuamente. | Mapear o funil de seleção e avaliar a população não filtrada. |
| **3. Viés de Sobrevivência** | Amostrar apenas os casos bem-sucedidos ou que chegaram ao fim do processo. | Copiar práticas de "vencedores" que também eram adotadas por falidos. | Incluir dados de churn, dropouts, falhas e o grupo de controle original. |
| **4. Falácia da Taxa Base** | Ignorar a probabilidade a priori da população ao interpretar testes positivos. | Superestimar drasticamente o poder preditivo de alertas ou modelos de score. | Aplicação rigorosa do Teorema de Bayes ponderado pela prevalência real. |
| **5. Regressão à Média** | Flutuações estatísticas extremas retornam naturalmente à média histórica. | Atribuir a recuperação natural de uma métrica a uma intervenção recente. | Utilizar grupos de controle concorrentes (diferenças-em-diferenças). |
| **6. Viés de Seleção Adversa** | Usuários que optam voluntariamente por um produto têm perfil atípico de risco. | Precificar produtos com base no comportamento de voluntários distorcidos. | Randomização compulsória em testes pilotos ou ponderação por propensão. |

---

## 🔬 Análise Detalhada dos Mecanismos

### 1. Paradoxo de Simpson (*Simpson's Paradox*)
- **Definição:** Fenômeno estatístico no qual uma tendência ou correlação observada em múltiplos subgrupos individuais desaparece ou **se inverte completamente** quando esses grupos são combinados no agregado.
- **Caso Real Clássico:** Admissões na UC Berkeley (1973). No agregado, a universidade admitia proporcionalmente mais homens que mulheres (aparente viés de gênero). Ao desagregar por departamento, descobriu-se que as mulheres se candidatavam majoritariamente aos cursos mais concorridos (com menor taxa geral de aprovação), enquanto homens se candidatavam a cursos menos concorridos. Em quase todos os departamentos individuais, a taxa de aprovação feminina era igual ou superior.
- **Gatilho de Detecção para Agentes:** Sempre que uma métrica macro apresentar alta ou queda súbita, o agente deve fatiar o dado por canal, região, tipo de plano ou dispositivo antes de emitir parecer conclusivo.

### 2. Viés de Berkson / Viés de Colisor (*Berkson's Fallacy*)
- **Definição:** Criação de uma associação estatística falsa entre duas variáveis independentes provocada pela seleção condicional em uma terceira variável que sofre influência de ambas ($X \rightarrow C \leftarrow Y$).
- **Exemplo Prático:** Dizer que *"aplicativos fáceis de usar são inseguros e aplicativos seguros são difíceis de usar"*. Se um usuário só tolera manter no celular apps que sejam ou incrivelmente úteis/fáceis OU extremamente seguros para o banco (filtro de retenção = colisor), na amostra sobrevivente haverá correlação negativa entre usabilidade e segurança, mesmo que no mercado como um todo elas não tenham relação.

### 3. Viés de Sobrevivência (*Survivorship Bias*)
- **Definição:** Concentrar a investigação analítica exclusivamente em entidades que "sobreviveram" a um determinado filtro temporal ou competitivo, ignorando as que falharam e foram expurgadas.
- **Caso Histórico Clássico:** Blindagem dos aviões na Segunda Guerra Mundial (Abraham Wald). A força aérea queria reforçar a blindagem nas áreas que voltavam mais crivadas de balas (asas e fuselagem). Wald demonstrou que a blindagem deveria ser colocada onde **não** havia marcas de tiros (os motores), pois os aviões atingidos nos motores não voltavam para serem examinados.
- **Exemplo em Negócios:** Entrevistar apenas clientes ativos há 2 anos para descobrir melhorias de produto, ignorando os 80% que deram churn nos primeiros 30 dias.

### 4. Falácia da Taxa Base (*Base Rate Neglect*)
- **Definição:** Julgar a probabilidade de um evento com base em evidências específicas, ignorando a frequência de base (*prior probability*) do evento na população total.
- **Equação Bayesiana:**
  $$P(\text{Evento} \mid \text{Positivo}) = \frac{P(\text{Positivo} \mid \text{Evento}) \times P(\text{Evento})}{P(\text{Positivo})}$$
- **Exemplo:** Um modelo de detecção de fraude bancária tem sensibilidade de 99% e especificidade de 99%. A taxa base de fraudes reais é de 1 a cada 1.000 transações (0.1%).
  - Em 100.000 transações: haverá 100 fraudes reais (99 detectadas) e 99.900 transações legítimas (999 falsos positivos).
  - Dado um alerta do modelo, a probabilidade real de ser fraude é de apenas $\frac{99}{99 + 999} \approx 9\%$. O analista desatento supõe ser 99%.

### 5. Regressão à Média (*Regression to the Mean*)
- **Definição:** Se uma variável aleatória assume um valor extremo em sua primeira medição, ela tenderá naturalmente a se aproximar da média nas medições subsequentes devido à pura variação estocástica.
- **Exemplo:** A equipe de vendas com o pior desempenho no 1T recebe um treinamento de choque em abril. No 2T, o desempenho sobe 15%. O gestor conclui que o treinamento causou a melhora, quando na verdade grande parte foi o retorno estatístico natural da ponta inferior da distribuição.

---

## 🛡️ Checklist de Verificação de Sanidade para Agentes

Ao concluir qualquer parecer analítico, o modelo deve responder internamente às seguintes perguntas de guarda:
1. *Esta conclusão se mantém se eu quebrar os dados pelos três maiores segmentos operacionais?* (Teste anti-Simpson)
2. *Minha amostra inclui os cancelados, rejeitados e inativos?* (Teste anti-Sobrevivência)
3. *A taxa de base do fenômeno foi contabilizada na estimativa de probabilidade?* (Teste anti-Taxa Base)
4. *Existe uma variável oculta que afeta simultaneamente a causa e o efeito alegados?* (Teste anti-Confundidor)
5. *A recuperação observada não é apenas o efeito estocástico de um ponto de partida anômalo?* (Teste anti-Regressão à Média)
