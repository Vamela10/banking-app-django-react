import uuid
from decimal import Decimal
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        BANKER = "BANKER", "Banker"
        CLIENT = "CLIENT", "Client"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CLIENT)

    def is_admin(self) -> bool:
        return self.role == self.Role.ADMIN

    def is_banker(self) -> bool:
        return self.role == self.Role.BANKER

    def is_client(self) -> bool:
        return self.role == self.Role.CLIENT


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


def generate_iban() -> str:
    base = uuid.uuid4().hex.upper()
    return f"EU{base[:2]}{base[2:10]}{base[10:18]}"


class BankAccount(TimeStampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name="bank_accounts")
    iban = models.CharField(max_length=32, unique=True, default=generate_iban)
    currency = models.CharField(max_length=3, default="EUR")
    balance = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_accounts",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    denial_reason = models.TextField(blank=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("iban",)),
            models.Index(fields=("status",)),
        ]

    def __str__(self) -> str:
        return f"{self.iban} ({self.client.username})"


class Card(TimeStampedModel):
    class CardType(models.TextChoices):
        DEBIT = "DEBIT", "Debit"
        CREDIT = "CREDIT", "Credit"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.OneToOneField(BankAccount, on_delete=models.CASCADE, related_name="card")
    card_type = models.CharField(max_length=10, choices=CardType.choices)  # Fusha e re qe percakton tipin
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="card_requests")
    monthly_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_cards",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    denial_reason = models.TextField(blank=True)

    class Meta:
        ordering = ("-created_at",)

    def __str__(self) -> str:
        return f"{self.get_card_type_display()} Card {self.id} for {self.account.iban}"


class Transaction(TimeStampedModel):
    class Type(models.TextChoices):
        DEBIT = "DEBIT", "Debit"
        CREDIT = "CREDIT", "Credit"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name="transactions")
    amount = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    currency = models.CharField(max_length=3, default="EUR")
    type = models.CharField(max_length=6, choices=Type.choices)
    description = models.CharField(max_length=255, blank=True)
    counterparty_account = models.ForeignKey(
        BankAccount,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="counterparty_transactions",
    )
    initiated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="initiated_transactions")
    related_transaction = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pair",
    )

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("account", "created_at")),
            models.Index(fields=("type",)),
        ]

    def __str__(self) -> str:
        direction = "-" if self.type == self.Type.DEBIT else "+"
        return f"{direction}{self.amount} {self.currency} on {self.account.iban}"

    @property
    def signed_amount(self) -> Decimal:
        multiplier = Decimal("-1") if self.type == self.Type.DEBIT else Decimal("1")
        return self.amount * multiplier
