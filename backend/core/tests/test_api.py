from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from core.models import BankAccount, Card, User


class BankingAPITestCase(APITestCase):
    def setUp(self):
        self.client_user = User.objects.create_user(
            username='client1', password='strongpass123', role=User.Role.CLIENT
        )
        self.peer_client = User.objects.create_user(
            username='client2', password='strongpass123', role=User.Role.CLIENT
        )
        self.banker_user = User.objects.create_user(
            username='banker1', password='strongpass123', role=User.Role.BANKER)
        self.client.force_authenticate(user=self.client_user)

    def test_client_can_request_new_account(self):
        response = self.client.post(reverse('accounts-list'), {})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(BankAccount.objects.filter(client=self.client_user).count(), 1)
        account = BankAccount.objects.get(client=self.client_user)
        self.assertEqual(account.status, BankAccount.Status.PENDING)


    def test_banker_can_approve_account_and_client_cannot(self):
        pending_account = BankAccount.objects.create(
            client=self.client_user,
            status=BankAccount.Status.PENDING
        )
        approve_url = reverse('accounts-approve', kwargs={'id': pending_account.id})
        response_client_fails = self.client.post(approve_url, {})
        self.assertEqual(response_client_fails.status_code, status.HTTP_403_FORBIDDEN)


        self.client.force_authenticate(user=self.banker_user)
        response_banker_succeeds = self.client.post(approve_url, {})
        self.assertEqual(response_banker_succeeds.status_code, status.HTTP_200_OK)

        pending_account.refresh_from_db()
        self.assertEqual(pending_account.status, BankAccount.Status.APPROVED)
        self.assertEqual(pending_account.reviewed_by, self.banker_user)

        response_already_approved = self.client.post(approve_url, {})
        self.assertEqual(response_already_approved.status_code, status.HTTP_400_BAD_REQUEST)

    def test_transaction_requires_approved_card_and_sufficient_balance(self):
        source_account = BankAccount.objects.create(
            client=self.client_user,
            status=BankAccount.Status.APPROVED,
            balance=Decimal('300.00'),
        )
        destination_account = BankAccount.objects.create(
            client=self.peer_client,
            status=BankAccount.Status.APPROVED,
            balance=Decimal('50.00'),
        )

        insufficient_response = self.client.post(
            reverse('transactions-list'),
            {
                'source_account_id': str(source_account.id),
                'destination_iban': destination_account.iban,
                'amount': '50.00',
                'description': 'Rent payment',
            },
        )
        self.assertEqual(insufficient_response.status_code, status.HTTP_400_BAD_REQUEST)

        Card.objects.create(
            account=source_account,
            requested_by=self.client_user,
            monthly_salary=Decimal('1500.00'),
            status=Card.Status.APPROVED,
        )

        high_amount_response = self.client.post(
            reverse('transactions-list'),
            {
                'source_account_id': str(source_account.id),
                'destination_iban': destination_account.iban,
                'amount': '600.00',
                'description': 'Large transfer',
            },
        )
        self.assertEqual(high_amount_response.status_code, status.HTTP_400_BAD_REQUEST)

        success_response = self.client.post(
            reverse('transactions-list'),
            {
                'source_account_id': str(source_account.id),
                'destination_iban': destination_account.iban,
                'amount': '100.00',
                'description': 'Monthly savings',
            },
        )
        self.assertEqual(success_response.status_code, status.HTTP_201_CREATED)
        source_account.refresh_from_db()
        destination_account.refresh_from_db()
        self.assertEqual(source_account.balance, Decimal('200.00'))
        self.assertEqual(destination_account.balance, Decimal('150.00'))
        self.assertIn('debit', success_response.data)
        self.assertIn('credit', success_response.data)
