import React, { useState } from 'react';
import { Plus, Search } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { useTransactions } from '../hooks/useTransactions';
import { formatCurrency, getTodayISO } from '../utils/formatters';
import { validateAmount, validateDate, validateDescription } from '../utils/validators';
import { Card, CardContent, CardHeader, CardTitle } from './ui/Card';
import { Button } from './ui/Button';
import { Input, Select } from './ui/Input';
import { ConfirmDialog } from './ui/Dialog';
import { Alert, EmptyState, Spinner } from './ui/Alert';
import { TransactionTable } from './transactions/TransactionTable';
import { TransactionFormDialog } from './transactions/TransactionFormDialog';

/**
 * Orchestrates Income & Expense CRUD using useTransactions hook and modular subcomponents.
 */
export function TransactionManager({
  mode,
  service,
  title,
  subtitle,
  accent,
  dateField,
  emptyIcon,
}) {
  const { user } = useAuth();
  const { showToast } = useToast();
  const {
    items,
    categories,
    loading,
    error,
    search,
    setSearch,
    categoryFilter,
    setCategoryFilter,
    page,
    setPage,
    totalPages,
    totalCount,
    reload,
  } = useTransactions({ service, mode });

  const [modalOpen, setModalOpen] = useState(false);
  const [editingItem, setEditingItem] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [formErrors, setFormErrors] = useState({});
  const [form, setForm] = useState({
    amount: '',
    category_id: '',
    date: getTodayISO(),
    source: '',
    merchant: '',
    description: '',
    splits: [],
  });

  function openCreateModal() {
    setEditingItem(null);
    setForm({
      amount: '',
      category_id: categories[0]?.id || '',
      date: getTodayISO(),
      source: '',
      merchant: '',
      description: '',
      splits: [],
    });
    setFormErrors({});
    setModalOpen(true);
  }

  function openEditModal(record) {
    setEditingItem(record);
    setForm({
      amount: String(record.amount),
      category_id: record.category_id,
      date: record[dateField],
      source: record.source || '',
      merchant: record.merchant || '',
      description: record.description || '',
      splits: (record.splits || []).map((s) => ({
        person_name: s.person_name,
        amount: String(s.amount),
      })),
    });
    setFormErrors({});
    setModalOpen(true);
  }

  function validateForm() {
    const errors = {};
    const amountErr = validateAmount(form.amount);
    if (amountErr) errors.amount = amountErr;
    if (!form.category_id) errors.category_id = 'Category is required.';
    const dateErr = validateDate(form.date);
    if (dateErr) errors.date = dateErr;
    if (mode === 'income' && !form.source.trim()) {
      errors.source = 'Income source is required.';
    }
    const descErr = validateDescription(form.description);
    if (descErr) errors.description = descErr;
    if (form.merchant && form.merchant.trim().length > 255) {
      errors.merchant = 'Merchant must be at most 255 characters.';
    }
    if (mode === 'expense' && form.splits.length > 0) {
      const totalAmount = Number(form.amount);
      let splitTotal = 0;
      for (const s of form.splits) {
        if (!s.person_name.trim()) {
          errors.splits = 'Split person name is required.';
          break;
        }
        const amt = Number(s.amount);
        if (!amt || amt <= 0) {
          errors.splits = 'Split amount must be greater than zero.';
          break;
        }
        splitTotal += amt;
      }
      if (!errors.splits && totalAmount > 0 && splitTotal > totalAmount) {
        errors.splits = 'Split amounts cannot exceed the total expense amount.';
      }
    }
    setFormErrors(errors);
    return Object.keys(errors).length === 0;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (!validateForm()) return;

    setSubmitting(true);
    try {
      const payload = {
        amount: Number(form.amount),
        category_id: form.category_id,
        [dateField]: form.date,
        merchant: form.merchant.trim(),
        description: form.description.trim(),
        ...(mode === 'income' ? { source: form.source.trim() } : {}),
        ...(mode === 'expense'
          ? {
              splits: form.splits
                .filter((s) => s.person_name.trim() && Number(s.amount) > 0)
                .map((s) => ({ person_name: s.person_name.trim(), amount: Number(s.amount) })),
            }
          : {}),
      };

      if (editingItem) {
        await service.update(editingItem.id, payload);
        showToast(`${mode === 'expense' ? 'Expense' : 'Income'} updated successfully.`);
      } else {
        await service.create(payload);
        showToast(`${mode === 'expense' ? 'Expense' : 'Income'} added successfully.`);
      }
      setModalOpen(false);
      await reload();
    } catch (err) {
      setFormErrors({ submit: err.message || 'Could not save record.' });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    setSubmitting(true);
    try {
      await service.remove(deleteTarget.id);
      showToast(`${mode === 'expense' ? 'Expense' : 'Income'} deleted.`);
      setDeleteTarget(null);
      await reload();
    } catch (err) {
      showToast(err.message || 'Delete failed.', 'error');
    } finally {
      setSubmitting(false);
    }
  }

  const pageTotal = items.reduce((sum, r) => sum + Number(r.amount || 0), 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">{title}</h1>
          <p className="text-sm text-slate-500">{subtitle}</p>
        </div>
        <Button variant={accent} onClick={openCreateModal}>
          <Plus className="h-4 w-4" />
          Add {mode === 'expense' ? 'Expense' : 'Income'}
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Card accent={accent}>
          <CardHeader className="pb-1">
            <CardTitle className="text-sm text-slate-500">Shown on Current Page</CardTitle>
          </CardHeader>
          <CardContent>
            <p className={`text-2xl font-bold ${accent === 'rose' ? 'text-rose-600' : 'text-emerald-600'}`}>
              {formatCurrency(pageTotal, user?.currency)}
            </p>
          </CardContent>
        </Card>
        <Card accent="indigo">
          <CardHeader className="pb-1">
            <CardTitle className="text-sm text-slate-500">Matching Records</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-2xl font-bold text-indigo-600">{totalCount}</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
              <Input
                placeholder={`Search ${mode}s...`}
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-9"
              />
            </div>
            <div className="w-full sm:w-56">
              <Select
                aria-label="Filter by category"
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
              >
                <option value="">All Categories</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </Select>
            </div>
          </div>
        </CardHeader>

        <CardContent>
          {error && <Alert variant="error" message={error} className="mb-4" />}

          {loading ? (
            <Spinner label={`Loading ${mode}s...`} />
          ) : items.length === 0 ? (
            <EmptyState
              icon={emptyIcon}
              title={`No ${mode} records found`}
              description={
                search || categoryFilter
                  ? 'Try clearing your search or category filter.'
                  : `Start tracking by adding your first ${mode} entry.`
              }
              action={
                <Button variant={accent} onClick={openCreateModal}>
                  <Plus className="h-4 w-4" />
                  Add {mode === 'expense' ? 'Expense' : 'Income'}
                </Button>
              }
            />
          ) : (
            <TransactionTable
              items={items}
              mode={mode}
              accent={accent}
              dateField={dateField}
              currency={user?.currency}
              page={page}
              totalPages={totalPages}
              onPageChange={setPage}
              onEdit={openEditModal}
              onDelete={setDeleteTarget}
            />
          )}
        </CardContent>
      </Card>

      <TransactionFormDialog
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onSubmit={handleSubmit}
        editingItem={editingItem}
        mode={mode}
        accent={accent}
        currency={user?.currency}
        categories={categories}
        form={form}
        setForm={setForm}
        formErrors={formErrors}
        submitting={submitting}
      />

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleConfirmDelete}
        loading={submitting}
        title={`Delete ${mode === 'expense' ? 'Expense' : 'Income'}`}
        message="Are you sure you want to delete this record? Totals and budgets will recalculate immediately."
        confirmLabel="Delete"
      />
    </div>
  );
}
