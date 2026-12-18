import React from 'react';
import { Plus, X } from 'lucide-react';
import { Dialog } from '../ui/Dialog';
import { Alert } from '../ui/Alert';
import { Button } from '../ui/Button';
import { Input, Select, Textarea, Label, FieldError } from '../ui/Input';

export function TransactionFormDialog({
  open,
  onClose,
  onSubmit,
  editingItem,
  mode,
  accent,
  currency,
  categories,
  form,
  setForm,
  formErrors,
  submitting,
}) {
  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={
        editingItem
          ? `Edit ${mode === 'expense' ? 'Expense' : 'Income'}`
          : `Add ${mode === 'expense' ? 'Expense' : 'Income'}`
      }
    >
      <form onSubmit={onSubmit} className="space-y-4" noValidate>
        {formErrors.submit && <Alert variant="error" message={formErrors.submit} />}

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <Label htmlFor="tx-amount" required>
              Amount ({currency || 'USD'})
            </Label>
            <Input
              id="tx-amount"
              type="number"
              step="0.01"
              min="0.01"
              placeholder="0.00"
              value={form.amount}
              error={Boolean(formErrors.amount)}
              onChange={(e) => setForm({ ...form, amount: e.target.value })}
            />
            <FieldError message={formErrors.amount} />
          </div>

          <div>
            <Label htmlFor="tx-date" required>
              Date
            </Label>
            <Input
              id="tx-date"
              type="date"
              value={form.date}
              error={Boolean(formErrors.date)}
              onChange={(e) => setForm({ ...form, date: e.target.value })}
            />
            <FieldError message={formErrors.date} />
          </div>
        </div>

        <div>
          <Label htmlFor="tx-category" required>
            Category
          </Label>
          <Select
            id="tx-category"
            value={form.category_id}
            error={Boolean(formErrors.category_id)}
            onChange={(e) => setForm({ ...form, category_id: e.target.value })}
          >
            <option value="">Select category</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </Select>
          <FieldError message={formErrors.category_id} />
        </div>

        {mode === 'income' && (
          <div>
            <Label htmlFor="tx-source" required>
              Source
            </Label>
            <Input
              id="tx-source"
              placeholder="e.g., Monthly Salary, Client Invoice"
              value={form.source}
              error={Boolean(formErrors.source)}
              onChange={(e) => setForm({ ...form, source: e.target.value })}
            />
            <FieldError message={formErrors.source} />
          </div>
        )}

        <div>
          <Label htmlFor="tx-merchant">
            {mode === 'expense' ? 'Merchant / Store (where you bought)' : 'Merchant / Payer (optional)'}
          </Label>
          <Input
            id="tx-merchant"
            placeholder={mode === 'expense' ? 'e.g., Amazon, DMart, Electricity Board' : 'e.g., Client name, Bank'}
            value={form.merchant || ''}
            error={Boolean(formErrors.merchant)}
            onChange={(e) => setForm({ ...form, merchant: e.target.value })}
          />
          <FieldError message={formErrors.merchant} />
        </div>

        <div>
          <Label htmlFor="tx-desc">Description</Label>
          <Textarea
            id="tx-desc"
            placeholder="Optional notes (max 255 characters)"
            value={form.description}
            error={Boolean(formErrors.description)}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
          />
          <FieldError message={formErrors.description} />
        </div>

        {mode === 'expense' && (
          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <span className="text-sm font-medium text-slate-700">Split expense with others</span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() =>
                  setForm({ ...form, splits: [...(form.splits || []), { person_name: '', amount: '' }] })
                }
              >
                <Plus className="h-4 w-4" />
                Add split
              </Button>
            </div>
            {(form.splits || []).map((split, idx) => (
              <div key={idx} className="mb-2 flex gap-2">
                <Input
                  placeholder="Person name"
                  aria-label="Split person name"
                  value={split.person_name}
                  onChange={(e) => {
                    const splits = [...form.splits];
                    splits[idx] = { ...splits[idx], person_name: e.target.value };
                    setForm({ ...form, splits });
                  }}
                />
                <Input
                  type="number"
                  step="0.01"
                  min="0.01"
                  placeholder="Amount"
                  aria-label="Split amount"
                  className="w-32"
                  value={split.amount}
                  onChange={(e) => {
                    const splits = [...form.splits];
                    splits[idx] = { ...splits[idx], amount: e.target.value };
                    setForm({ ...form, splits });
                  }}
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="icon"
                  aria-label="Remove split"
                  onClick={() => setForm({ ...form, splits: form.splits.filter((_, i) => i !== idx) })}
                >
                  <X className="h-4 w-4 text-rose-500" />
                </Button>
              </div>
            ))}
            <FieldError message={formErrors.splits} />
            {(form.splits || []).length > 0 && (
              <p className="mt-1 text-xs text-slate-500">
                Your share:{' '}
                {Math.max(
                  0,
                  (Number(form.amount) || 0) -
                    (form.splits || []).reduce((sum, s) => sum + (Number(s.amount) || 0), 0)
                ).toFixed(2)}{' '}
                {currency || 'USD'}
              </p>
            )}
          </div>
        )}

        <div className="flex justify-end gap-3 pt-2">
          <Button variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" variant={accent} disabled={submitting}>
            {submitting ? 'Saving...' : editingItem ? 'Save Changes' : 'Create Record'}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
