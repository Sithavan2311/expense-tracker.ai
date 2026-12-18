import React from 'react';
import { TrendingUp } from 'lucide-react';
import { incomeService } from '../services/financeService';
import { TransactionManager } from '../components/TransactionManager';

export function IncomePage() {
  return (
    <TransactionManager
      mode="income"
      service={incomeService}
      title="Income Ledger"
      subtitle="Record salaries, freelance payouts, and other revenue streams"
      accent="emerald"
      dateField="income_date"
      emptyIcon={TrendingUp}
    />
  );
}
