from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import BankAccount, Card, Transaction, User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    fieldsets = DjangoUserAdmin.fieldsets + (("Role", {"fields": ("role",)}),)
    add_fieldsets = DjangoUserAdmin.add_fieldsets + ((None, {"fields": ("role",)}),)
    list_display = ("username", "email", "first_name", "last_name", "role", "is_staff")
    list_filter = ("role", "is_staff", "is_superuser", "is_active")


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = ("iban", "client", "status", "balance", "created_at")
    list_filter = ("status", "currency", "created_at")
    search_fields = ("iban", "client__username", "client__email")


@admin.register(Card)
class DebitCardAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "status", "monthly_salary", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("id", "account__iban", "requested_by__username")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "account", "type", "amount", "created_at")
    list_filter = ("type", "currency", "created_at")
    search_fields = ("id", "account__iban", "counterparty_account__iban")
    readonly_fields = ("created_at", "updated_at")


