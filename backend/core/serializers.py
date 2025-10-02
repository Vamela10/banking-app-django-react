from decimal import Decimal
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.exceptions import ValidationError
from .models import BankAccount, Card, Transaction

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email', 'role']
        read_only_fields = fields

class UserCreateUpdateSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8, required=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'password', 'first_name', 'last_name', 'email']
        read_only_fields = ['id']

    def __init__(self, *args, **kwargs):
        self.target_role = kwargs.pop('target_role')
        super().__init__(*args, **kwargs)
        if self.instance is not None:
            self.fields['password'].required = False

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User(role=self.target_role, **validated_data)
        user.set_password(password)
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.role = self.target_role
        instance.save()
        return instance


class BankAccountSerializer(serializers.ModelSerializer):
    client = UserSerializer(read_only=True)
    reviewed_by = UserSerializer(read_only=True)

    class Meta:
        model = BankAccount
        fields = [
            'id', 'client', 'iban', 'currency', 'balance', 'status',
            'reviewed_by', 'reviewed_at', 'denial_reason', 'created_at', 'updated_at'
        ]
        read_only_fields = fields


class BankAccountRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankAccount
        fields = []

    def create(self, validated_data):
        request = self.context['request']
        return BankAccount.objects.create(client=request.user)

class BankAccountDecisionSerializer(serializers.Serializer):
    approve = serializers.BooleanField()
    reason = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if not attrs['approve'] and not attrs.get('reason'):
            raise serializers.ValidationError('A rejection reason is required when disapproving.')
        return attrs

class CardSerializer(serializers.ModelSerializer):
    account = BankAccountSerializer(read_only=True)
    requested_by = UserSerializer(read_only=True)
    reviewed_by = UserSerializer(read_only=True)

    class Meta:
        model = Card
        fields = [
            'id', 'account', 'card_type', 'requested_by', 'monthly_salary', 'status',
            'reviewed_by', 'reviewed_at', 'denial_reason', 'created_at', 'updated_at'
        ]
        read_only_fields = fields

class CardRequestSerializer(serializers.ModelSerializer):
    account_id = serializers.UUIDField(write_only=True, required=True)

    class Meta:
        model = Card
        fields = ['account_id', 'monthly_salary', 'card_type']

    def validate(self, data):
        request_user = self.context['request'].user
        account_id = data.get('account_id')
        try:
            account = BankAccount.objects.get(id=account_id, client=request_user)
        except BankAccount.DoesNotExist:
            raise ValidationError('The specified bank account does not exist or does not belong to you.')
        if account.status != BankAccount.Status.APPROVED:
            raise ValidationError('Cards can only be requested for APPROVED bank accounts.')
        if Card.objects.filter(account=account).exclude(status=Card.Status.REJECTED).exists():
             raise ValidationError('An active or pending card already exists for this bank account.')
        return data

    def create(self, validated_data):
        request_user = self.context['request'].user
        account = BankAccount.objects.get(id=validated_data['account_id'])
        card_type = validated_data['card_type']
        monthly_salary = validated_data['monthly_salary']

        status = Card.Status.PENDING
        denial_reason = ''

        if card_type == Card.CardType.CREDIT and monthly_salary < 500:
            status = Card.Status.REJECTED
            denial_reason = 'Monthly salary is below the required minimum of €500 for a credit card.'

        card = Card.objects.create(
            account=account,
            requested_by=request_user,
            monthly_salary=monthly_salary,
            card_type=card_type,
            status=status,
            denial_reason=denial_reason
        )
        return card

class CardDecisionSerializer(serializers.Serializer):
    approve = serializers.BooleanField()
    reason = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        if not attrs['approve'] and not attrs.get('reason'):
            raise serializers.ValidationError('A rejection reason is required when disapproving.')
        return attrs


class TransactionReadOnlySerializer(serializers.ModelSerializer):
    account = serializers.StringRelatedField(read_only=True)
    counterparty = serializers.CharField(source='counterparty_account.iban', read_only=True, allow_null=True)

    class Meta:
        model = Transaction
        fields = [
            'id', 'account', 'type', 'amount', 'currency',
            'description', 'counterparty', 'created_at', 'updated_at'
        ]

class TransactionCreateSerializer(serializers.Serializer):
    source_account_id = serializers.UUIDField()
    destination_iban = serializers.CharField()
    amount = serializers.DecimalField(max_digits=14, decimal_places=2)
    description = serializers.CharField(required=False, allow_blank=True)

    def validate_amount(self, value: Decimal) -> Decimal:
        if value <= Decimal('0'):
            raise serializers.ValidationError('Amount must be greater than zero.')
        return value.quantize(Decimal('0.01'))

    def validate(self, attrs):
        user = self.context['request'].user
        try:
            source_account = BankAccount.objects.get(id=attrs['source_account_id'], client=user)
        except BankAccount.DoesNotExist as exc:
            raise serializers.ValidationError('Source account not found.') from exc
        if source_account.status != BankAccount.Status.APPROVED:
            raise serializers.ValidationError('Source account must be approved.')
        card = getattr(source_account, 'card', None)
        if not card or card.status != Card.Status.APPROVED:
            raise serializers.ValidationError('An approved card must be linked to the source account.')
        try:
            destination_account = BankAccount.objects.get(iban=attrs['destination_iban'], status=BankAccount.Status.APPROVED)
        except BankAccount.DoesNotExist as exc:
            raise serializers.ValidationError('Destination account could not be found or is not approved.') from exc
        if destination_account.id == source_account.id:
            raise serializers.ValidationError('Destination account must be different from the source account.')
        if source_account.balance < attrs['amount']:
            raise serializers.ValidationError('Insufficient balance.')
        attrs['source_account'] = source_account
        attrs['destination_account'] = destination_account
        return attrs

    def _perform_transfer(self, source_account, destination_account, amount, description, user):
        with transaction.atomic():
            source = BankAccount.objects.select_for_update().get(id=source_account.id)
            destination = BankAccount.objects.select_for_update().get(id=destination_account.id)

            source.balance -= amount
            destination.balance += amount
            source.save(update_fields=['balance', 'updated_at'])
            destination.save(update_fields=['balance', 'updated_at'])

            debit = Transaction.objects.create(
                account=source, amount=amount, currency=source.currency, type=Transaction.Type.DEBIT,
                description=description, counterparty_account=destination, initiated_by=user
            )
            credit = Transaction.objects.create(
                account=destination, amount=amount, currency=destination.currency, type=Transaction.Type.CREDIT,
                description=description, counterparty_account=source, initiated_by=user, related_transaction=debit
            )
            debit.related_transaction = credit
            debit.save(update_fields=['related_transaction'])

        return debit, credit

    def create(self, validated_data):
        source_account = validated_data['source_account']
        destination_account = validated_data['destination_account']
        amount = validated_data['amount']
        description = validated_data.get('description', '')
        user = self.context['request'].user

        debit_transaction, credit_transaction = self._perform_transfer(
            source_account=source_account,
            destination_account=destination_account,
            amount=amount,
            description=description,
            user=user
        )

        self.context['created_credit_transaction'] = credit_transaction
        return debit_transaction

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role
        token['username'] = user.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def save(self, **kwargs):
        token = RefreshToken(self.validated_data['refresh'])
        token.blacklist()