# Fronteiras de Isolamento e Composition Root

## Sumário

- [Por que Separar API e Implementação](#por-que-separar-api-e-implementação)
- [Regras de Direção de Dependência](#regras-de-direção-de-dependência)
- [Isolamento Estrito Entre Módulos de API](#isolamento-estrito-entre-módulos-de-api)
- [Comunicação Entre Implementações sem Import Direto](#comunicação-entre-implementações-sem-import-direto)
- [Design do Composition Root](#design-do-composition-root)
- [Antipadrões Frequentes e Como Corrigir](#antipadrões-frequentes-e-como-corrigir)
- [Critério de Granularidade e Quando Não Aplicar](#critério-de-granularidade-e-quando-não-aplicar)

---

## Por que Separar API e Implementação

Quando módulos concretos importam uns aos outros diretamente, qualquer mudança interna em um adapter (trocar SQLite por PostgreSQL, mudar biblioteca HTTP, alterar formato de cache) propaga acoplamento em cascata, cria ciclos de importação e torna os testes unitários dependentes de infraestrutura.

A separação física `api/` vs. `impl/` quebra essa propagação ao transformar dependências concretas em contratos estáveis e autocontidos:

- **Substituição segura:** trocar uma implementação exige mexer apenas no novo arquivo em `impl/` e na linha de wiring do Composition Root.
- **Testabilidade imediata:** qualquer teste instancia uma implementação passando fakes ou stubs leves que implementam o contrato de `api/`.
- **Revisão objetiva:** violações deixam de ser opinião de code review e passam a ser erros determinísticos capturados pela AST e pelo CI.

---

## Regras de Direção de Dependência

```text
cli.py / main.py  --->  bootstrap.py (Composition Root)
                              |
                +-------------+-------------+
                v                           v
          impl/<mod_a>.py             impl/<mod_b>.py
                |                           |
                v                           v
          api/<contract_x>.py         api/<contract_y>.py
```

| Origem | Destino | Permitido | Regra |
| :--- | :--- | :--- | :--- |
| `api/<a>.py` | stdlib / tipos do próprio arquivo | Sim | Contrato autocontido |
| `api/<a>.py` | `api/<b>.py` | **Não** | `MOD-002` — APIs não podem importar outras APIs |
| `api/<a>.py` | `impl/<x>.py` | **Não** | `MOD-001` — API nunca depende de implementação |
| `impl/<x>.py` | `api/<a>.py` | Sim | Implementação satisfaz ou consome contrato |
| `impl/<x>.py` | `impl/<y>.py` | **Não** | `MOD-003` — Implementações não se importam diretamente |
| `bootstrap.py` | `api/*` e `impl/*` | Sim | Único ponto autorizado a fazer wiring concreto |
| `cli.py` / `main.py` | `bootstrap.py` e `api/*` | Sim | Entrada fina delega montagem para o Composition Root |
| `cli.py` / `main.py` | `impl/*` | **Não** | `MOD-004` — Evite instanciar `impl/` fora do Composition Root |

> Nota sobre `__init__.py`: evite re-exportar módulos de `impl/` em `src/<pkg>/__init__.py` ou `src/<pkg>/impl/__init__.py`. Um `__init__.py` agregador cria acoplamento implícito e mascara violações de fronteira.

---

## Isolamento Estrito Entre Módulos de API

A regra mais subestimada da arquitetura é que **um módulo de API não importa outro módulo de API**.

### O problema de `api/a.py` importar `api/b.py`

Quando `api/orders.py` importa `Customer` de `api/customers.py`, os dois contratos passam a formar um grafo acoplado: mudar um campo em `customers.py` quebra consumidores que só precisam de `orders.py`, e o projeto rapidamente degenera em um módulo gigante `api/models.py` do qual tudo depende.

### Como manter cada módulo de `api/` autocontido

1. **Prefira tipos primitivos e identificadores explícitos nas fronteiras:** passe `customer_id: str` em vez do objeto inteiro `Customer` entre contratos distintos.
2. **Defina DTOs locais pequenos com `@dataclass(frozen=True)` ou `TypedDict`:** cada módulo de API declara apenas os campos que realmente consome ou produz.
3. **Prefira `typing.Protocol` em Python (tipagem estrutural):** o contrato descreve o comportamento esperado sem exigir herança acoplada; use `abc.ABC` apenas quando precisar de verificação explícita de registro ou invariantes em tempo de instanciação.
4. **Declare exceções de contrato no próprio módulo de API:** por exemplo, `RepositoryError` em `api/repository.py`, permitindo que implementações traduzam erros de driver (`psycopg`, `sqlite3`, `httpx`) para o erro de contrato esperado.

---

## Comunicação Entre Implementações sem Import Direto

Quando `impl/order_service.py` precisa persistir um pedido e enviar notificação, ele **nunca** faz `from mypkg.impl.smtp_notifier import SmtpNotifier`. Use um dos três mecanismos abaixo:

### 1. Injeção pelo Construtor (Padrão Principal)

`OrderService` declara no `__init__` os `Protocol`s importados de `api/repository.py` e `api/notifier.py`. O `bootstrap.py` instancia `PostgresRepository`, `SmtpNotifier` e os entrega ao construtor de `OrderService`.

### 2. Factories (Quando o Objeto Depende de Parâmetros em Tempo de Execução)

Se `OrderService` precisa criar uma instância por requisição (por exemplo, um cliente autenticado por tenant), injete um `Callable[[str], PaymentGateway]` definido em `api/payment.py`. O `bootstrap.py` fornece a função factory que instancia o adapter concreto.

### 3. Delegates / Callbacks

Para colaboração pontual de operação única (como publicar evento ou calcular hash customizado), injete um `Protocol` com `__call__` ou um `Callable` tipado definido no módulo de contrato.

---

## Design do Composition Root

O Composition Root é o módulo dedicado na borda da aplicação (`bootstrap.py`, `wiring.py`, `container.py`, `di.py` ou `composition_root.py`). Em projetos mínimos sem `bootstrap.py`, o uso de `main.py` ou `cli.py` como ponto de composição exige declaração explícita na auditoria (`--composition-roots main,cli`).

### Regras de ouro para o Composition Root

- **Apenas montagem, sem regra de negócio:** leia configurações/variáveis de ambiente, instancie adapters em `impl/`, injete dependências e devolva os serviços prontos (preferencialmente tipados com os contratos de `api/`).
- **Um Composition Root por ponto de entrada:** se o repositório expõe uma CLI e um servidor HTTP, ambos podem reutilizar `bootstrap.build_app(config)` em vez de duplicar a montagem.
- **Testes de wiring:** mantenha um teste dedicado garantindo que `bootstrap.build_app(...)` conecta corretamente todas as implementações para o ambiente de teste.

---

## Antipadrões Frequentes e Como Corrigir

| Antipadrão | Sintoma | Correção |
| :--- | :--- | :--- |
| **God `api/types.py`** | Todos os contratos importam um único arquivo compartilhado de modelos. | Mantenha tipos locais em cada arquivo de `api/` e troque identificadores primitivos entre contextos. |
| **Helper compartilhado dentro de `impl/utils.py`** | Vários módulos de `impl/` importam `impl/utils.py` (`MOD-003`). | Se for contrato ou regra estrutural, promova para contrato injetado; se for utilitário puro sem estado, torne-o um contrato injetável ou função pura isolada fora de `impl/`. |
| **Service Locator global** | `impl/a.py` chama `registry.get("notifier")` em tempo de execução. | Substitua por injeção explícita no construtor; Service Locator oculta dependências e impede validação estática. |
| **CLI importando `impl/` direto** | `cli.py` instancia `SqliteRepository()` diretamente (`MOD-004`). | Crie `bootstrap.py` com função `create_service(...)` e faça `cli.py` chamar apenas o Composition Root. |
| **Vazamento de tipos de infraestrutura na API** | `api/repository.py` recebe `sqlalchemy.Session` ou `httpx.Client` na assinatura. | Remova a biblioteca externa de `api/`; encapsule a sessão/cliente dentro do adapter em `impl/`. |

---

## Critério de Granularidade e Quando Não Aplicar

Aplique a separação `api/` vs. `impl/` sempre que existir mais de um componente colaborando, integração com I/O externo (banco, HTTP, fila, sistema de arquivos), múltiplos adapters possíveis ou necessidade de evoluir o serviço em equipe.

Evite fracionamento artificial quando:

- O código for um script descartável em `scratch/`.
- O artefato for uma ferramenta CLI autocontida de arquivo único sem múltiplos componentes de domínio (como o próprio `scripts/boundary_cli.py` desta skill).
- O notebook em `notebooks/` estiver em fase puramente exploratória (assim que virar código reutilizável em `src/`, aplique as fronteiras).
