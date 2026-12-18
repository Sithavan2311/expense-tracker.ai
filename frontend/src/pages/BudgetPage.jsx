import React, { useCallback, useEffect, useState } from 'react';
import { PiggyBank, Plus, Trash2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { budgetService, categoryService } from '../services/financeService';
import { formatCurrency, getCurrentMonth } from '../utils/formatters';
import { validateAmount, validateMonth } from '../utils/validators';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input, Select, Label, FieldError } from '../components/ui/Input';
import { Badge } from '../components/ui/Badge';
import { Dialog, ConfirmDialog } from '../components/ui/Dialog';
import { Alert, EmptyState, Spinner } from '../components/ui/Alert';

export function BudgetPage() {
  const { user } = useAuth();
  const { showToast } = useToast();

  const [month, setMonth] = useState(getCurrentMonth());
  const [budgets, setBudgets] = useState([]);
  const [expenseCategories, setExpenseCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [modalOpen, setModalOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    category_id: '',
    month: getCurrentMonth(),
    amount: '',
  });
  const [formErrors, setFormErrors] = useState({});

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [budgetRes, catRes] = await Promise.all([
        budgetService.list(month),
        categoryService.list('expense'),
      ]);
      setBudgets(budgetRes || []);
      setExpenseCategories(catRes || []);
    } catch (err) {
      setError(err.message || 'Failed to load budgets.');
    } finally {
      setLoading(false);
    }
  }, [month]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  function openBudgetModal() {
    setForm({ category_id: '', month, amount: '' });
    setFormErrors({});
    setModalOpen(true);
  }

  async function handleSave(e) {
    e.preventDefault();
    const next = {};
    const amtErr = validateAmount(form.amount);
    if (amtErr) next.amount = amtErr;
    const monthErr = validateMonth(form.month);
    if (monthErr) next.month = monthErr;
    setFormErrors(next);
    if (Object.keys(next).length > 0) return;

    setSubmitting(true);
    try {
      await budgetService.save({
        category_id: form.category_id || null,
        month: form.month,
        amount: Number(form.amount),
      });
      showToast('Monthly budget saved.');
      setModalOpen(false);
      setMonth(form.month);
      await loadData();
    } catch (err) {
      setFormErrors({ submit: err.message || 'Could not save budget.' });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete() {
    if (!deleteTarget) return;
    setSubmitting(true);
    try {
      await budgetService.remove(deleteTarget.id);
      showToast('Budget removed.');
      setDeleteTarget(null);
      await loadData();
    } catch (err) {
      showToast(err.message || 'Failed to delete budget.', 'error');
    } finally {
      setSubmitting(false);
    }
  }

  const exceededCount = budgets.filter((b) => b.is_exceeded).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Budgets</h1>
          <p className="text-sm text-slate-500">Set monthly spending limits and monitor real-time usage</p>
        </div>
        <div className="flex items-center gap-3">
          <Input
            type="month"
            aria-label="Budget month"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
            className="w-44"
          />
          <Button
            variant="amber"
            onClick={openBudgetModal}
          >
            <Plus className="h-4 w-4" />
            Set Budget
          </Button>
        </div>
      </div>

      {exceededCount > 0 && (
        <Alert
          variant="error"
          title="Budget Limit Exceeded"
          message={`${exceededCount} budget(s) exceeded for ${month}. Review your expenses to get back on track.`}
        />
      )}

      {error && <Alert variant="error" message={error} />}

      {loading ? (
        <Spinner label="Calculating budget usage..." />
      ) : budgets.length === 0 ? (
        <EmptyState
          icon={PiggyBank}
          title={`No budgets set for ${month}`}
          description="Create an overall or category-specific monthly spending target."
          action={
            <Button variant="amber" onClick={openBudgetModal}>
              <Plus className="h-4 w-4" />
              Set Budget
            </Button>
          }
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {budgets.map((b) => {
            const pct = Math.min(b.percentage, 100);
            const barColor = b.is_exceeded
              ? 'bg-rose-600'
              : b.percentage >= (user?.monthly_budget_alert_pct ?? 80)
              ? 'bg-amber-500'
              : 'bg-emerald-500';
            const badgeVariant = b.is_exceeded
              ? 'rose'
              : b.percentage >= (user?.monthly_budget_alert_pct ?? 80)
              ? 'amber'
              : 'emerald';

            return (
              <Card key={b.id} accent={b.is_exceeded ? 'rose' : 'amber'}>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <div>
                    <CardTitle>{b.category ? b.category.name : 'Overall Monthly Budget'}</CardTitle>
                    <p className="text-xs text-slate-500">Month: {b.month}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant={badgeVariant}>{b.percentage}% used</Badge>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Delete budget"
                      onClick={() => setDeleteTarget(b)}
                    >
                      <Trash2 className="h-4 w-4 text-rose-500" />
                    </Button>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="h-3 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full transition-all ${barColor}`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-slate-600">
                      Spent:{' '}
                      <strong className="text-slate-900">
                        {formatCurrency(b.spent, user?.currency)}
                      </strong>
                    </span>
                    <span className="text-slate-600">
                      Limit:{' '}
                      <strong className="text-slate-900">
                        {formatCurrency(b.amount, user?.currency)}
                      </strong>
                    </span>
                  </div>
                  <p
                    className={`text-xs font-semibold ${
                      b.remaining < 0 ? 'text-rose-600' : 'text-emerald-600'
                    }`}
                  >
                    {b.remaining < 0
                      ? `Exceeded by ${formatCurrency(Math.abs(b.remaining), user?.currency)}`
                      : `Remaining: ${formatCurrency(b.remaining, user?.currency)}`}
                  </p>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      <Dialog open={modalOpen} onClose={() => setModalOpen(false)} title="Set Monthly Budget">
        <form onSubmit={handleSave} className="space-y-4" noValidate>
          {formErrors.submit && <Alert variant="error" message={formErrors.submit} />}

          <div>
            <Label htmlFor="bdg-category">Scope (Category or Overall)</Label>
            <Select
              id="bdg-category"
              value={form.category_id}
              onChange={(e) => setForm({ ...form, category_id: e.target.value })}
            >
              <option value="">Overall Monthly Budget</option>
              {expenseCategories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </Select>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <Label htmlFor="bdg-month" required>
                Month
              </Label>
              <Input
                id="bdg-month"
                type="month"
                value={form.month}
                error={Boolean(formErrors.month)}
                onChange={(e) => setForm({ ...form, month: e.target.value })}
              />
              <FieldError message={formErrors.month} />
            </div>
            <div>
              <Label htmlFor="bdg-amount" required>
                Budget Amount ({user?.currency || 'USD'})
              </Label>
              <Input
                id="bdg-amount"
                type="number"
                step="0.01"
                min="0.01"
                placeholder="500.00"
                value={form.amount}
                error={Boolean(formErrors.amount)}
                onChange={(e) => setForm({ ...form, amount: e.target.value })}
              />
              <FieldError message={formErrors.amount} />
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" variant="amber" disabled={submitting}>
              {submitting ? 'Saving...' : 'Save Budget'}
            </Button>
          </div>
        </form>
      </Dialog>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete}
        loading={submitting}
        title="Delete Budget"
        message="Remove this budget target? Your recorded expenses will not be affected."
        confirmLabel="Delete"
      />
    </div>
  );
}
