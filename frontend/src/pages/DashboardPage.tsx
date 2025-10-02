import React, { useCallback, useEffect, useMemo, useState } from 'react';

import api from '../api/http';
import type { BankAccount, Card, Transaction, User } from '../api/types';
import { useAuth } from '../context/AuthContext';

interface UserFormState {
  username: string;
  password: string;
  first_name: string;
  last_name: string;
  email: string;
}

interface CardRequestState {
  accountId: string;
  monthlySalary: string;
  cardType: 'DEBIT' | 'CREDIT' | '';
}

interface TransactionFormState {
  sourceAccountId: string;
  destinationIban: string;
  amount: string;
  description: string;
}

const emptyUserForm: UserFormState = {
  username: '',
  password: '',
  first_name: '',
  last_name: '',
  email: '',
};

const DashboardPage: React.FC = () => {
  const { user, logout } = useAuth();

  const [accounts, setAccounts] = useState<BankAccount[]>([]);
  const [cards, setCards] = useState<Card[]>([]);
  const [transactions, setTransactions] = useState<Transaction[]>([]);
  const [bankers, setBankers] = useState<User[]>([]);
  const [clients, setClients] = useState<User[]>([]);

  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [loadingData, setLoadingData] = useState(false);

  const [bankerForm, setBankerForm] = useState<UserFormState>(emptyUserForm);
  const [editingBankerId, setEditingBankerId] = useState<number | null>(null);
  const [clientForm, setClientForm] = useState<UserFormState>(emptyUserForm);
  const [editingClientId, setEditingClientId] = useState<number | null>(null);
  const [cardForm, setCardForm] = useState<CardRequestState>({ accountId: '', monthlySalary: '', cardType: '' });
  const [transactionForm, setTransactionForm] = useState<TransactionFormState>({
    sourceAccountId: '',
    destinationIban: '',
    amount: '',
    description: '',
  });

  const fetchAccounts = useCallback(async () => {
    const response = await api.get<BankAccount[]>('accounts/');
    setAccounts(response.data);
  }, []);

  const fetchCards = useCallback(async () => {
    const response = await api.get<Card[]>('cards/');
    setCards(response.data);
  }, []);

  const fetchTransactions = useCallback(async () => {
    const response = await api.get<Transaction[]>('transactions/');
    setTransactions(response.data);
  }, []);

  const fetchBankers = useCallback(async () => {
    const response = await api.get<User[]>('admin/bankers/');
    setBankers(response.data);
  }, []);

  const fetchClients = useCallback(async () => {
    const response = await api.get<User[]>('bankers/clients/');
    setClients(response.data);
  }, []);

  useEffect(() => {
    if (!user) {
      return;
    }
    setLoadingData(true);
    setErrorMessage(null);

    const loaders: Promise<unknown>[] = [fetchAccounts(), fetchCards()];
    if (user.role === 'ADMIN') {
      loaders.push(fetchBankers());
    }
    if (user.role === 'BANKER') {
      loaders.push(fetchClients(), fetchTransactions());
    }
    if (user.role === 'CLIENT') {
      loaders.push(fetchTransactions());
    }

    Promise.all(loaders)
      .catch(() => setErrorMessage('Failed to load dashboard data.'))
      .finally(() => setLoadingData(false));
  }, [user, fetchAccounts, fetchCards, fetchTransactions, fetchBankers, fetchClients]);

  const resetForms = useCallback(() => {
    setBankerForm(emptyUserForm);
    setEditingBankerId(null);
    setClientForm(emptyUserForm);
    setEditingClientId(null);
    setCardForm({ accountId: '', monthlySalary: '', cardType: '' });
    setTransactionForm({ sourceAccountId: '', destinationIban: '', amount: '', description: '' });
  }, []);

  const clearMessages = useCallback(() => {
    setStatusMessage(null);
    setErrorMessage(null);
  }, []);

  const handleBankerSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    clearMessages();
    try {
      if (editingBankerId) {
        const payload: Partial<UserFormState> = {
          username: bankerForm.username,
          first_name: bankerForm.first_name,
          last_name: bankerForm.last_name,
          email: bankerForm.email,
        };
        if (bankerForm.password) {
          payload.password = bankerForm.password;
        }
        await api.patch(`admin/bankers/${editingBankerId}/`, payload);
        setStatusMessage('Banker updated successfully.');
      } else {
        await api.post('admin/bankers/', bankerForm);
        setStatusMessage('Banker created successfully.');
      }
      await fetchBankers();
      resetForms();
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to save banker. Please check the form data.');
    }
  };

  const handleBankerEdit = (record: User) => {
    setEditingBankerId(record.id);
    setBankerForm({
      username: record.username,
      password: '',
      first_name: record.first_name,
      last_name: record.last_name,
      email: record.email ?? '',
    });
  };

  const handleBankerDelete = async (id: number) => {
    if (!window.confirm('Delete this banker?')) {
      return;
    }
    clearMessages();
    try {
      await api.delete(`admin/bankers/${id}/`);
      await fetchBankers();
      setStatusMessage('Banker deleted.');
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to delete banker.');
    }
  };

  const handleClientSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    clearMessages();
    try {
      if (editingClientId) {
        const payload: Partial<UserFormState> = {
          username: clientForm.username,
          first_name: clientForm.first_name,
          last_name: clientForm.last_name,
          email: clientForm.email,
        };
        if (clientForm.password) {
          payload.password = clientForm.password;
        }
        await api.patch(`bankers/clients/${editingClientId}/`, payload);
        setStatusMessage('Client updated successfully.');
      } else {
        await api.post('bankers/clients/', clientForm);
        setStatusMessage('Client created successfully.');
      }
      await fetchClients();
      resetForms();
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to save client.');
    }
  };

  const handleClientEdit = (record: User) => {
    setEditingClientId(record.id);
    setClientForm({
      username: record.username,
      password: '',
      first_name: record.first_name,
      last_name: record.last_name,
      email: record.email ?? '',
    });
  };

  const handleClientDelete = async (id: number) => {
    if (!window.confirm('Delete this client?')) {
      return;
    }
    clearMessages();
    try {
      await api.delete(`bankers/clients/${id}/`);
      await fetchClients();
      setStatusMessage('Client deleted.');
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to delete client.');
    }
  };

  const handleApproveAccount = async (id: string) => {
    clearMessages();
    try {
      await api.post(`accounts/${id}/approve/`);
      await fetchAccounts();
      setStatusMessage('Account approved.');
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to approve account.');
    }
  };

  const handleRejectAccount = async (id: string) => {
    const reason = window.prompt('Provide a rejection reason');
    if (!reason) {
      return;
    }
    clearMessages();
    try {
      await api.post(`accounts/${id}/reject/`, { reason, approve: false });
      await fetchAccounts();
      setStatusMessage('Account rejected.');
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to reject account.');
    }
  };

  const handleRequestAccount = async () => {
    clearMessages();
    try {
      await api.post('accounts/', {});
      await fetchAccounts();
      setStatusMessage('Account request submitted.');
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to submit account request.');
    }
  };
  
  const handleApproveCard = async (id: string) => {
    clearMessages();
    try {
      await api.post(`cards/${id}/decision/`, { approve: true });
      await fetchCards();
      await fetchAccounts();
      setStatusMessage('Card approved.');
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to approve card.');
    }
  };

  const handleRejectCard = async (id: string) => {
    const reason = window.prompt('Provide a rejection reason');
    if (!reason) {
      return;
    }
    clearMessages();
    try {
      await api.post(`cards/${id}/decision/`, { approve: false, reason });
      await fetchCards();
      setStatusMessage('Card rejected.');
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to reject card.');
    }
  };

  const handleRequestCard = async (event: React.FormEvent) => {
    event.preventDefault();
    clearMessages();
    if (!cardForm.accountId || !cardForm.monthlySalary || !cardForm.cardType) {
      setErrorMessage('Select an account, card type, and provide monthly salary.');
      return;
    }
    try {
      await api.post('cards/', {
        account_id: cardForm.accountId,
        monthly_salary: Number(cardForm.monthlySalary),
        card_type: cardForm.cardType,
      });

      await fetchCards();
      await fetchAccounts();

      setStatusMessage('Card request processed successfully.');
      setCardForm({ accountId: '', monthlySalary: '', cardType: '' });
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to submit card request. Ensure salary meets requirements for credit cards.');
    }
  };

  const handleTransactionSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    clearMessages();
    try {
      await api.post('transactions/', {
        source_account_id: transactionForm.sourceAccountId,
        destination_iban: transactionForm.destinationIban,
        amount: Number(transactionForm.amount),
        description: transactionForm.description,
      });
      await fetchTransactions();
      await fetchAccounts();
      setStatusMessage('Transaction completed successfully.');
      setTransactionForm({ sourceAccountId: '', destinationIban: '', amount: '', description: '' });
    } catch (error) {
      setStatusMessage(null);
      setErrorMessage('Unable to process transaction. Check balance, card status, and destination IBAN.');
    }
  };

  const bankerTitle = useMemo(() => (editingBankerId ? 'Edit Banker' : 'Create Banker'), [editingBankerId]);
  const clientTitle = useMemo(() => (editingClientId ? 'Edit Client' : 'Create Client'), [editingClientId]);

  const pendingAccounts = useMemo(() => accounts.filter((account) => account.status === 'PENDING'), [accounts]);
  const pendingCards = useMemo(() => cards.filter((card) => card.status === 'PENDING'), [cards]);
  const clientApprovedAccounts = useMemo(
    () => accounts.filter((account) => account.status === 'APPROVED' && !account.denial_reason),
    [accounts],
  );
  const clientAccountsWithoutCard = useMemo(
    () =>
      clientApprovedAccounts.filter(
        (account) => !cards.some((card) => card.account.id === account.id && card.status !== 'REJECTED'),
      ),
    [clientApprovedAccounts, cards],
  );

  if (!user) {
    return null;
  }

  return (
    <div className="dashboard">
      <header className="dashboard__header">
        <div>
          <h1>Banking Control Center</h1>
          <p>
            Signed in as <strong>{user.username}</strong> ({user.role})
          </p>
        </div>
        <button type="button" onClick={logout} className="secondary">
          Log out
        </button>
      </header>

      {statusMessage && <div className="status status--success">{statusMessage}</div>}
      {errorMessage && <div className="status status--error">{errorMessage}</div>}
      {loadingData && <div className="loading">Refreshing data…</div>}

      {/* ADMIN: Banker Management */}
      {user.role === 'ADMIN' && (
        <section className="card">
          <h2>Banker Management</h2>
          <div className="content-split">
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Username</th>
                    <th>Full Name</th>
                    <th>Email</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {bankers.map((banker) => (
                    <tr key={banker.id}>
                      <td>{banker.username}</td>
                      <td>
                        {banker.first_name} {banker.last_name}
                      </td>
                      <td>{banker.email}</td>
                      <td>
                        <button type="button" onClick={() => handleBankerEdit(banker)}>
                          Edit
                        </button>
                        <button type="button" className="danger" onClick={() => handleBankerDelete(banker.id)}>
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <form className="form-grid" onSubmit={handleBankerSubmit}>
              <h3>{bankerTitle}</h3>
              <label>
                Username
                <input
                  value={bankerForm.username}
                  onChange={(e) => setBankerForm({ ...bankerForm, username: e.target.value })}
                  required
                />
              </label>
              <label>
                Password {editingBankerId ? '(leave blank to keep current)' : ''}
                <input
                  type="password"
                  value={bankerForm.password}
                  onChange={(e) => setBankerForm({ ...bankerForm, password: e.target.value })}
                  required={!editingBankerId}
                />
              </label>
              <label>
                First Name
                <input
                  value={bankerForm.first_name}
                  onChange={(e) => setBankerForm({ ...bankerForm, first_name: e.target.value })}
                  required
                />
              </label>
              <label>
                Last Name
                <input
                  value={bankerForm.last_name}
                  onChange={(e) => setBankerForm({ ...bankerForm, last_name: e.target.value })}
                  required
                />
              </label>
              <label>
                Email
                <input
                  type="email"
                  value={bankerForm.email}
                  onChange={(e) => setBankerForm({ ...bankerForm, email: e.target.value })}
                  required
                />
              </label>
              <div className="form-actions">
                <button type="submit" className="primary">
                  {editingBankerId ? 'Update' : 'Create'}
                </button>
                {editingBankerId && (
                  <button type="button" onClick={resetForms}>
                    Cancel Edit
                  </button>
                )}
              </div>
            </form>
          </div>
        </section>
      )}

      {/* BANKER: Client Management */}
      {user.role === 'BANKER' && (
        <section className="card">
          <h2>Client Management</h2>
          <div className="content-split">
            <div className="table-wrapper">
              <table>
                <thead>
                  <tr>
                    <th>Username</th>
                    <th>Full Name</th>
                    <th>Email</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {clients.map((client) => (
                    <tr key={client.id}>
                      <td>{client.username}</td>
                      <td>
                        {client.first_name} {client.last_name}
                      </td>
                      <td>{client.email}</td>
                      <td>
                        <button type="button" onClick={() => handleClientEdit(client)}>
                          Edit
                        </button>
                        <button type="button" className="danger" onClick={() => handleClientDelete(client.id)}>
                          Delete
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <form className="form-grid" onSubmit={handleClientSubmit}>
              <h3>{clientTitle}</h3>
              <label>
                Username
                <input
                  value={clientForm.username}
                  onChange={(e) => setClientForm({ ...clientForm, username: e.target.value })}
                  required
                />
              </label>
              <label>
                Password {editingClientId ? '(leave blank to keep current)' : ''}
                <input
                  type="password"
                  value={clientForm.password}
                  onChange={(e) => setClientForm({ ...clientForm, password: e.target.value })}
                  required={!editingClientId}
                />
              </label>
              <label>
                First Name
                <input
                  value={clientForm.first_name}
                  onChange={(e) => setClientForm({ ...clientForm, first_name: e.target.value })}
                  required
                />
              </label>
              <label>
                Last Name
                <input
                  value={clientForm.last_name}
                  onChange={(e) => setClientForm({ ...clientForm, last_name: e.target.value })}
                  required
                />
              </label>
              <label>
                Email
                <input
                  type="email"
                  value={clientForm.email}
                  onChange={(e) => setClientForm({ ...clientForm, email: e.target.value })}
                  required
                />
              </label>
              <div className="form-actions">
                <button type="submit" className="primary">
                  {editingClientId ? 'Update' : 'Create'}
                </button>
                {editingClientId && (
                  <button type="button" onClick={resetForms}>
                    Cancel Edit
                  </button>
                )}
              </div>
            </form>
          </div>
        </section>
      )}

      <section className="card">
        <h2>Bank Accounts</h2>
        {user.role !== 'CLIENT' && <p className="meta">Pending approvals: {pendingAccounts.length}</p>}

        {accounts.length > 0 ? (
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>IBAN</th>
                  <th>Client</th>
                  <th>Status</th>
                  <th>Balance</th>
                  <th>Reviewed by</th>
                  {user.role !== 'CLIENT' && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {accounts.map((account) => (
                  <tr key={account.id}>
                    <td>{account.iban}</td>
                    <td>{account.client.username}</td>
                    <td>{account.status}</td>
                    <td>
                      {account.balance} {account.currency}
                    </td>
                    <td>{account.reviewed_by ? account.reviewed_by.username : '—'}</td>
                    {user.role !== 'CLIENT' && (
                      <td>
                        {account.status === 'PENDING' ? (
                          <>
                            <button type="button" onClick={() => handleApproveAccount(account.id)}>
                              Approve
                            </button>
                            <button type="button" className="danger" onClick={() => handleRejectAccount(account.id)}>
                              Reject
                            </button>
                          </>
                        ) : (
                          '—'
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p style={{ marginTop: '1rem', marginBottom: '1rem' }}>
            {user.role === 'CLIENT'
              ? 'You do not have any bank accounts yet. Request a new one below.'
              : 'There are no bank accounts to display.'}
          </p>
        )}

        {user.role === 'CLIENT' && (
          <div style={{ marginTop: '1rem' }}>
            <button type="button" className="primary" onClick={handleRequestAccount}>
              Request New Account
            </button>
          </div>
        )}
      </section>

      <section className="card">
        <h2>Cards</h2>
        {user.role === 'BANKER' && <p className="meta">Pending approvals: {pendingCards.length}</p>}
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Card ID</th>
                <th>Card Type</th>
                <th>Account IBAN</th>
                <th>Monthly Salary (€)</th>
                <th>Status</th>
                <th>Requested By</th>
                <th>Review</th>
              </tr>
            </thead>
            <tbody>
              {cards.map((card) => (
                <tr key={card.id}>
                  <td>{card.id}</td>
                  <td>{card.card_type}</td>
                  <td>{card.account.iban}</td>
                  <td>{card.monthly_salary}</td>
                  <td>{card.status}</td>
                  <td>{card.requested_by.username}</td>
                  <td>
                    {card.status === 'PENDING' && user.role === 'BANKER' ? (
                      <>
                        <button type="button" onClick={() => handleApproveCard(card.id)}>
                          Approve
                        </button>
                        <button type="button" className="danger" onClick={() => handleRejectCard(card.id)}>
                          Reject
                        </button>
                      </>
                    ) : card.status === 'REJECTED' ? (
                      card.denial_reason
                    ) : (
                      '—'
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {user.role === 'CLIENT' && (
          <form className="form-grid" onSubmit={handleRequestCard}>
            <h3>Request a New Card</h3>
            <label>
              Account
              <select
                value={cardForm.accountId}
                onChange={(event) => setCardForm({ ...cardForm, accountId: event.target.value })}
                required
              >
                <option value="">Select an account</option>
                {clientAccountsWithoutCard.map((account) => (
                  <option key={account.id} value={account.id}>
                    {account.iban}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Card Type
              <select
                value={cardForm.cardType}
                onChange={(event) =>
                  setCardForm({ ...cardForm, cardType: event.target.value as CardRequestState['cardType'] })
                }
                required
              >
                <option value="">Select card type</option>
                <option value="DEBIT">Debit</option>
                <option value="CREDIT">Credit</option>
              </select>
            </label>
            <label>
              Monthly salary (€)
              <input
                type="number"
                min={0}
                step={50}
                value={cardForm.monthlySalary}
                onChange={(event) => setCardForm({ ...cardForm, monthlySalary: event.target.value })}
                required
              />
            </label>
            <button type="submit" className="primary">
              Submit Card Request
            </button>
          </form>
        )}
      </section>

      {(user.role === 'CLIENT' || user.role === 'BANKER') && (
        <section className="card">
          <h2>Transactions</h2>
          <div className="table-wrapper">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Account</th>
                  <th>Type</th>
                  <th>Amount</th>
                  <th>Description</th>
                  <th>Counterparty</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
              {transactions.map((transaction) => (
                  <tr key={transaction.id}>
                    <td>{transaction.id}</td>
                    <td>{transaction.account}</td>
                    <td>{transaction.type}</td>
                    <td>
                      {transaction.amount} {transaction.currency}
                    </td>
                    <td>{transaction.description || '—'}</td>
                    <td>{transaction.counterparty ?? '—'}</td>

                    <td>{new Date(transaction.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {user.role === 'CLIENT' && (
            <form className="form-grid" onSubmit={handleTransactionSubmit}>
              <h3>New Transaction</h3>
              <label>
                From account
                <select
                  value={transactionForm.sourceAccountId}
                  onChange={(event) => setTransactionForm({ ...transactionForm, sourceAccountId: event.target.value })}
                  required
                >
                  <option value="">Select account</option>
                  {accounts
                    .filter((account) => account.status === 'APPROVED')
                    .filter((account) => cards.some((card) => card.account.id === account.id && card.status === 'APPROVED'))
                    .map((account) => (
                      <option key={account.id} value={account.id}>
                        {account.iban} (Balance: {account.balance} {account.currency})
                      </option>
                    ))}
                </select>
              </label>
              <label>
                Destination IBAN
                <input
                  value={transactionForm.destinationIban}
                  onChange={(event) => setTransactionForm({ ...transactionForm, destinationIban: event.target.value })}
                  required
                />
              </label>
              <label>
                Amount (€)
                <input
                  type="number"
                  min={0}
                  step={0.01}
                  value={transactionForm.amount}
                  onChange={(event) => setTransactionForm({ ...transactionForm, amount: event.target.value })}
                  required
                />
              </label>
              <label>
                Description (optional)
                <input
                  value={transactionForm.description}
                  onChange={(event) => setTransactionForm({ ...transactionForm, description: event.target.value })}
                />
              </label>
              <button type="submit" className="primary">
                Submit Transaction
              </button>
            </form>
          )}
        </section>
      )}
    </div>
  );
};

export default DashboardPage;