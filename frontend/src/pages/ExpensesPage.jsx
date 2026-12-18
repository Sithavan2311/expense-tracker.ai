import React from 'react';
import { TrendingDown } from 'lucide-react';
import { expenseService } from '../services/financeService';
import { TransactionManager } from '../components/TransactionManager';

export function ExpensesPage() {
  return (
    <TransactionManager
      mode="expense"
      service={expenseService}
      title="Expense Ledger"
      subtitle="Track daily spending, bills, and purchases with category validation"
      accent="rose"
      dateField="expense_date"
      emptyIcon={TrendingDown}
    />
  );
}
