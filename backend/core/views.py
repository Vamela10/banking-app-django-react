from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from django.shortcuts import get_object_or_404
from .models import BankAccount, Card, Transaction
from .permissions import (
    IsAdminOrBankerUserRole,
    IsAdminUserRole,
    IsBankerUserRole,
    IsClientUserRole,
)
from .serializers import (
    BankAccountDecisionSerializer,
    BankAccountRequestSerializer,
    BankAccountSerializer,
    CustomTokenObtainPairSerializer,
    CardDecisionSerializer,
    CardRequestSerializer,
    CardSerializer,
    LogoutSerializer,
    TransactionReadOnlySerializer,
    TransactionCreateSerializer,
    UserCreateUpdateSerializer,
    UserSerializer,
)

User = get_user_model()

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]

class CustomTokenRefreshView(TokenRefreshView):
    permission_classes = [AllowAny]

class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({'detail': 'Logged out successfully.'}, status=status.HTTP_205_RESET_CONTENT)

class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        return Response(UserSerializer(request.user).data)


class AdminBankerViewSet(viewsets.ModelViewSet):
    queryset = User.objects.filter(role=User.Role.BANKER).order_by('username')
    permission_classes = [IsAdminUserRole]
    lookup_field = 'id'

    def get_serializer_class(self):
        if self.action in {'create', 'update', 'partial_update'}:
            return UserCreateUpdateSerializer
        return UserSerializer

    def get_serializer(self, *args, **kwargs):
        serializer_class = self.get_serializer_class()
        kwargs.setdefault('context', self.get_serializer_context())
        if serializer_class is UserCreateUpdateSerializer:
            kwargs.setdefault('target_role', User.Role.BANKER)
        return serializer_class(*args, **kwargs)


class BankerClientViewSet(viewsets.ModelViewSet):
    queryset = User.objects.filter(role=User.Role.CLIENT).order_by('-date_joined')
    permission_classes = [IsBankerUserRole]
    lookup_field = 'id'

    def get_serializer_class(self):
        if self.action in {'create', 'update', 'partial_update'}:
            return UserCreateUpdateSerializer
        return UserSerializer

    def get_serializer(self, *args, **kwargs):
        serializer_class = self.get_serializer_class()
        kwargs.setdefault('context', self.get_serializer_context())
        if serializer_class is UserCreateUpdateSerializer:
            kwargs.setdefault('target_role', User.Role.CLIENT)
        return serializer_class(*args, **kwargs)


class BankAccountViewSet(viewsets.GenericViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin):
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

    def get_queryset(self):
        user = self.request.user
        base_queryset = BankAccount.objects.select_related('client', 'reviewed_by')
        if user.role in {User.Role.ADMIN, User.Role.BANKER}:
            return base_queryset.order_by('-created_at')
        return base_queryset.filter(client=user).order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'create':
            return BankAccountRequestSerializer
        return BankAccountSerializer

    def create(self, request, *args, **kwargs):
        if request.user.role != User.Role.CLIENT:
            return Response({'detail': 'Only clients can request new bank accounts.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account = serializer.save()
        output_serializer = BankAccountSerializer(account, context=self.get_serializer_context())
        headers = self.get_success_headers(output_serializer.data)
        return Response(output_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=['post'], permission_classes=[IsBankerUserRole])
    def approve(self, request, id=None):
        account = self.get_object()
        if account.status != BankAccount.Status.PENDING:
            return Response({'detail': 'Only pending accounts can be approved.'}, status=status.HTTP_400_BAD_REQUEST)
        account.status = BankAccount.Status.APPROVED
        account.reviewed_by = request.user
        account.reviewed_at = timezone.now()
        account.denial_reason = ''
        account.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'denial_reason', 'updated_at'])
        return Response(BankAccountSerializer(account, context=self.get_serializer_context()).data)

    @action(detail=True, methods=['post'], permission_classes=[IsBankerUserRole])
    def reject(self, request, id=None):
        account = self.get_object()
        if account.status != BankAccount.Status.PENDING:
            return Response({'detail': 'Only pending accounts can be rejected.'}, status=status.HTTP_400_BAD_REQUEST)
        serializer = BankAccountDecisionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        account.status = BankAccount.Status.REJECTED
        account.reviewed_by = request.user
        account.reviewed_at = timezone.now()
        account.denial_reason = serializer.validated_data.get('reason', '')
        account.save(update_fields=['status', 'reviewed_by', 'reviewed_at', 'denial_reason', 'updated_at'])
        return Response(BankAccountSerializer(account, context=self.get_serializer_context()).data)


class CardViewSet(viewsets.ModelViewSet):
    queryset = Card.objects.select_related('account', 'requested_by', 'reviewed_by').all()

    def get_serializer_class(self):
        if self.action == 'create':
            return CardRequestSerializer
        if self.action == 'decision':
            return CardDecisionSerializer
        return CardSerializer

    def get_permissions(self):
        if self.action == 'create':
            self.permission_classes = [IsClientUserRole]
        elif self.action == 'decision':
            self.permission_classes = [IsBankerUserRole]
        else:
            self.permission_classes = [IsAuthenticated]
        return super().get_permissions()

    def get_queryset(self):
        user = self.request.user
        if user.is_client():
            return self.queryset.filter(requested_by=user).order_by('-created_at')
        if user.is_banker():
            return self.queryset.order_by('-created_at')
        return self.queryset.order_by('-created_at')

    @action(detail=True, methods=['post'], url_path='decision')
    def decision(self, request, pk=None):
        card = self.get_object()
        if card.status != Card.Status.PENDING:
            return Response(
                {'detail': 'This card has already been reviewed.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        if data['approve']:
            card.status = Card.Status.APPROVED
            card.denial_reason = ''
            if card.card_type == Card.CardType.DEBIT:
                account = card.account
                account.balance += card.monthly_salary
                account.save(update_fields=['balance', 'updated_at'])
                Transaction.objects.create(
                    account=account,
                    amount=card.monthly_salary,
                    currency=account.currency,
                    type=Transaction.Type.CREDIT,
                    description=f"Initial deposit from Debit Card ({card.id}) approval.",
                    initiated_by=request.user
                )
        else:
            card.status = Card.Status.REJECTED
            card.denial_reason = data.get('reason', 'Not provided')
        card.reviewed_by = request.user
        card.reviewed_at = timezone.now()
        card.save()
        return Response(CardSerializer(card, context=self.get_serializer_context()).data)

class TransactionViewSet(viewsets.GenericViewSet, mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin):
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'
    filterset_fields = ['account__id', 'account__iban', 'type']

    def get_queryset(self):
        user = self.request.user
        queryset = Transaction.objects.select_related('account', 'initiated_by', 'counterparty_account', 'account__client')
        if user.role in {User.Role.ADMIN, User.Role.BANKER}:
            return queryset.order_by('-created_at')
        return queryset.filter(account__client=user).order_by('-created_at')

    def get_serializer_class(self):
        if self.action == 'create':
            return TransactionCreateSerializer
        return TransactionReadOnlySerializer

    def create(self, request, *args, **kwargs):
        if request.user.role != User.Role.CLIENT:
            return Response({'detail': 'Only clients can initiate transactions.'}, status=status.HTTP_403_FORBIDDEN)
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        debit_transaction = serializer.save()
        credit_transaction = serializer.context.get('created_credit_transaction')
        data = {
            'debit': TransactionReadOnlySerializer(debit_transaction, context=self.get_serializer_context()).data,
            'credit': TransactionReadOnlySerializer(credit_transaction, context=self.get_serializer_context()).data,
        }
        headers = self.get_success_headers(data['debit'])
        return Response(data, status=status.HTTP_201_CREATED, headers=headers)