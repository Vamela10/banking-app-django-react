export type Role = 'ADMIN' | 'BANKER' | 'CLIENT';

export interface User {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  email: string;
  role: Role;
}

export interface BankAccount {
  id: string;
  iban: string;
  currency: string;
  balance: string;
  status: 'PENDING' | 'APPROVED' | 'REJECTED';
  denial_reason: string;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
  client: User;
  reviewed_by: User | null;
}

export interface Card {
  id: string;
  card_type: 'DEBIT' | 'CREDIT'; // <-- Fusha e re e shtuar
  monthly_salary: string;
  status: 'PENDING' | 'APPROVED' | 'REJECTED';
  denial_reason: string;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
  account: BankAccount;
  requested_by: User;
  reviewed_by: User | null;
}

export interface Transaction {
  id: string;
  account: string; // Kjo eshte string, e sakte
  type: 'DEBIT' | 'CREDIT';
  amount: string;
  currency: string;
  description: string;
  counterparty: string | null;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  access: string;
  refresh: string;
  user: User;
}

