# Exemplo Prático: Refatoração para API vs. Impl em Python

## Sumário

- [Cenário Inicial Acoplado](#cenário-inicial-acoplado)
- [Diagnóstico das Violações](#diagnóstico-das-violações)
- [Estrutura Refatorada](#estrutura-refatorada)
- [Contratos em api/](#contratos-em-api)
- [Implementações Isoladas em impl/](#implementações-isoladas-em-impl)
- [Composition Root em bootstrap.py](#composition-root-em-bootstrappy)
- [Teste Unitário sem Acoplamento Concreto](#teste-unitário-sem-acoplamento-concreto)

---

## Cenário Inicial Acoplado

Suponha um serviço de cobrança onde a lógica de negócio instancia diretamente o banco e o cliente de e-mail:

```python
# src/billing_service/impl/invoice_processor.py  (ACOPLADO - EVITAR)
from billing_service.impl.postgres_store import PostgresInvoiceStore
from billing_service.impl.smtp_mailer import SmtpMailer


class InvoiceProcessor:
    def __init__(self, dsn: str, smtp_host: str) -> None:
        self._store = PostgresInvoiceStore(dsn)
        self._mailer = SmtpMailer(smtp_host)

    def close_invoice(self, invoice_id: str, customer_email: str, total: float) -> None:
        self._store.mark_paid(invoice_id, total)
        self._mailer.send(customer_email, f"Fatura {invoice_id} paga.")
```

---

## Diagnóstico das Violações

Rodando `boundary_cli.py audit`, o projeto original acusa:

- **`MOD-003` (`error`):** `billing_service.impl.invoice_processor` importa diretamente `billing_service.impl.postgres_store`.
- **`MOD-003` (`error`):** `billing_service.impl.invoice_processor` importa diretamente `billing_service.impl.smtp_mailer`.
- **`MOD-006` (`warning`):** não existe Composition Root centralizando o wiring das implementações.

---

## Estrutura Refatorada

```text
billing-service/
├── pyproject.toml
├── src/
│   └── billing_service/
│       ├── __init__.py
│       ├── api/
│       │   ├── __init__.py
│       │   ├── invoice_store.py
│       │   ├── mailer.py
│       │   └── processor.py
│       ├── impl/
│       │   ├── __init__.py
│       │   ├── postgres_store.py
│       │   ├── smtp_mailer.py
│       │   └── invoice_processor.py
│       ├── bootstrap.py
│       └── cli.py
└── tests/
    └── test_invoice_processor.py
```

---

## Contratos em `api/`

Cada módulo de `api/` depende apenas da biblioteca padrão e não importa nenhum outro arquivo de `api/` nem de `impl/`.

```python
# src/billing_service/api/invoice_store.py
"""Contrato de persistencia de faturas."""

from typing import Protocol


class InvoiceStore(Protocol):
    """Define operacoes de persistencia para fechamento de faturas."""

    def mark_paid(self, invoice_id: str, total: float) -> None:
        """Registra o pagamento de uma fatura pelo identificador."""
        ...
```

```python
# src/billing_service/api/mailer.py
"""Contrato de envio de notificacoes por e-mail."""

from typing import Protocol


class Mailer(Protocol):
    """Define o envio de mensagens transacionais."""

    def send(self, recipient: str, message: str) -> None:
        """Envia uma mensagem textual para o destinatario informado."""
        ...
```

```python
# src/billing_service/api/processor.py
"""Contrato publico de fechamento de faturas."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class InvoiceReceipt:
    """Resumo imutavel devolvido apos o fechamento de uma fatura."""

    invoice_id: str
    total: float
    notified: bool


class InvoiceProcessorContract(Protocol):
    """Define o caso de uso de fechamento e notificacao de faturas."""

    def close_invoice(
        self, invoice_id: str, customer_email: str, total: float
    ) -> InvoiceReceipt:
        """Fecha a fatura e devolve o recibo consolidado."""
        ...
```

---

## Implementações Isoladas em `impl/`

`InvoiceProcessor` importa apenas contratos de `api/`. Nenhum arquivo em `impl/` conhece outro arquivo em `impl/`.

```python
# src/billing_service/impl/invoice_processor.py
"""Implementacao concreta do fechamento de faturas."""

from billing_service.api.invoice_store import InvoiceStore
from billing_service.api.mailer import Mailer
from billing_service.api.processor import InvoiceReceipt


class InvoiceProcessor:
    """Orquestra persistencia e notificacao usando contratos injetados."""

    def __init__(self, store: InvoiceStore, mailer: Mailer) -> None:
        """Inicializa o processador com dependencias injetadas.

        Args:
            store: Contrato de persistencia de faturas.
            mailer: Contrato de envio de notificacoes.
        """
        self._store = store
        self._mailer = mailer

    def close_invoice(
        self, invoice_id: str, customer_email: str, total: float
    ) -> InvoiceReceipt:
        """Registra o pagamento e dispara a notificacao ao cliente.

        Args:
            invoice_id: Identificador unico da fatura.
            customer_email: Endereco de e-mail do cliente.
            total: Valor monetario pago.

        Returns:
            Recibo imutavel confirmando o fechamento.
        """
        self._store.mark_paid(invoice_id, total)
        self._mailer.send(customer_email, f"Fatura {invoice_id} paga.")
        return InvoiceReceipt(invoice_id=invoice_id, total=total, notified=True)
```

---

## Composition Root em `bootstrap.py`

Somente `bootstrap.py` importa os componentes concretos de `impl/` simultaneamente para montá-los:

```python
# src/billing_service/bootstrap.py
"""Composition Root do servico de cobranca."""

from billing_service.api.processor import InvoiceProcessorContract
from billing_service.impl.invoice_processor import InvoiceProcessor
from billing_service.impl.postgres_store import PostgresInvoiceStore
from billing_service.impl.smtp_mailer import SmtpMailer


def build_invoice_processor(dsn: str, smtp_host: str) -> InvoiceProcessorContract:
    """Instancia e conecta as implementacoes concretas do servico.

    Args:
        dsn: String de conexao do banco de dados.
        smtp_host: Endereco do servidor SMTP.

    Returns:
        Instancia concreta exposta sob o contrato publico da API.
    """
    store = PostgresInvoiceStore(dsn=dsn)
    mailer = SmtpMailer(host=smtp_host)
    return InvoiceProcessor(store=store, mailer=mailer)
```

---

## Teste Unitário sem Acoplamento Concreto

O teste unitário de `InvoiceProcessor` não toca banco nem SMTP e usa fakes simples em `pytest`:

```python
# tests/test_invoice_processor.py
"""Testes unitarios do InvoiceProcessor usando fakes de contrato."""

from billing_service.impl.invoice_processor import InvoiceProcessor


class FakeStore:
    """Stub em memoria que satisfaz o protocolo InvoiceStore."""

    def __init__(self) -> None:
        self.paid: list[tuple[str, float]] = []

    def mark_paid(self, invoice_id: str, total: float) -> None:
        self.paid.append((invoice_id, total))


class FakeMailer:
    """Stub em memoria que satisfaz o protocolo Mailer."""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send(self, recipient: str, message: str) -> None:
        self.sent.append((recipient, message))


def test_close_invoice_persists_and_notifies() -> None:
    """Garante registro do pagamento e disparo da notificacao."""
    store = FakeStore()
    mailer = FakeMailer()
    processor = InvoiceProcessor(store=store, mailer=mailer)

    receipt = processor.close_invoice("INV-42", "ana@example.com", 199.90)

    assert receipt.invoice_id == "INV-42"
    assert receipt.notified is True
    assert store.paid == [("INV-42", 199.90)]
    assert mailer.sent == [("ana@example.com", "Fatura INV-42 paga.")]
```
