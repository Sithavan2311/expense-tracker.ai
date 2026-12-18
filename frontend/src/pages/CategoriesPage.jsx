import React, { useCallback, useEffect, useState } from 'react';
import { Plus, Tags, Trash2 } from 'lucide-react';
import { categoryService } from '../services/financeService';
import { useToast } from '../context/ToastContext';
import { validateCategoryName } from '../utils/validators';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Input, Select, Label, FieldError } from '../components/ui/Input';
import { Badge } from '../components/ui/Badge';
import { Dialog, ConfirmDialog } from '../components/ui/Dialog';
import { Alert, EmptyState, Spinner } from '../components/ui/Alert';

const COLOR_PRESETS = ['#f43f5e', '#f59e0b', '#10b981', '#0ea5e9', '#6366f1', '#8b5cf6', '#ec4899', '#14b8a6'];

export function CategoriesPage() {
  const { showToast } = useToast();
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [modalOpen, setModalOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({ name: '', type: 'expense', color: '#6366f1' });
  const [formErrors, setFormErrors] = useState({});

  const loadCategories = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await categoryService.list();
      setCategories(data || []);
    } catch (err) {
      setError(err.message || 'Failed to load categories.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCategories();
  }, [loadCategories]);

  async function handleCreate(e) {
    e.preventDefault();
    const nameErr = validateCategoryName(form.name);
    if (nameErr) {
      setFormErrors({ name: nameErr });
      return;
    }
    setSubmitting(true);
    try {
      await categoryService.create({ ...form, name: form.name.trim() });
      showToast('Category created.');
      setModalOpen(false);
      setForm({ name: '', type: 'expense', color: '#6366f1' });
      setFormErrors({});
      await loadCategories();
    } catch (err) {
      setFormErrors({ submit: err.message || 'Could not create category.' });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete() {
    if (!deleteTarget) return;
    setSubmitting(true);
    try {
      await categoryService.remove(deleteTarget.id);
      showToast('Category removed.');
      setDeleteTarget(null);
      await loadCategories();
    } catch (err) {
      showToast(err.message || 'Delete failed.', 'error');
      setDeleteTarget(null);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Categories</h1>
          <p className="text-sm text-slate-500">Organize your expenses and income with color tags</p>
        </div>
        <Button variant="primary" onClick={() => setModalOpen(true)}>
          <Plus className="h-4 w-4" />
          New Category
        </Button>
      </div>

      {error && <Alert variant="error" message={error} />}

      {loading ? (
        <Spinner label="Loading categories..." />
      ) : categories.length === 0 ? (
        <EmptyState
          icon={Tags}
          title="No categories found"
          description="Create your first category to classify transactions."
          action={
            <Button onClick={() => setModalOpen(true)}>
              <Plus className="h-4 w-4" />
              New Category
            </Button>
          }
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {categories.map((cat) => (
            <Card key={cat.id} accent="violet" className="transition-shadow hover:shadow-md">
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <div className="flex items-center gap-3">
                  <span
                    className="h-4 w-4 rounded-full ring-2 ring-slate-200"
                    style={{ backgroundColor: cat.color || '#6366f1' }}
                  />
                  <CardTitle>{cat.name}</CardTitle>
                </div>
                <Button
                  variant="ghost"
                  size="icon"
                  aria-label={`Delete ${cat.name}`}
                  onClick={() => setDeleteTarget(cat)}
                >
                  <Trash2 className="h-4 w-4 text-rose-500" />
                </Button>
              </CardHeader>
              <CardContent>
                <Badge variant={cat.type === 'income' ? 'emerald' : 'rose'}>
                  {cat.type === 'income' ? 'Income' : 'Expense'}
                </Badge>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      <Dialog open={modalOpen} onClose={() => setModalOpen(false)} title="Create Category">
        <form onSubmit={handleCreate} className="space-y-4" noValidate>
          {formErrors.submit && <Alert variant="error" message={formErrors.submit} />}

          <div>
            <Label htmlFor="cat-name" required>
              Category Name
            </Label>
            <Input
              id="cat-name"
              placeholder="e.g., Groceries, Subscriptions"
              value={form.name}
              error={Boolean(formErrors.name)}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
            <FieldError message={formErrors.name} />
          </div>

          <div>
            <Label htmlFor="cat-type" required>
              Type
            </Label>
            <Select
              id="cat-type"
              value={form.type}
              onChange={(e) => setForm({ ...form, type: e.target.value })}
            >
              <option value="expense">Expense</option>
              <option value="income">Income</option>
            </Select>
          </div>

          <div>
            <Label>Tag Color</Label>
            <div className="flex flex-wrap gap-2">
              {COLOR_PRESETS.map((hex) => (
                <button
                  key={hex}
                  type="button"
                  aria-label={`Color ${hex}`}
                  onClick={() => setForm({ ...form, color: hex })}
                  className={`h-8 w-8 rounded-full transition-transform ${
                    form.color === hex ? 'scale-110 ring-2 ring-slate-900 ring-offset-2' : ''
                  }`}
                  style={{ backgroundColor: hex }}
                />
              ))}
            </div>
          </div>

          <div className="flex justify-end gap-3 pt-2">
            <Button variant="outline" onClick={() => setModalOpen(false)}>
              Cancel
            </Button>
            <Button type="submit" disabled={submitting}>
              {submitting ? 'Creating...' : 'Create Category'}
            </Button>
          </div>
        </form>
      </Dialog>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        onConfirm={handleDelete}
        loading={submitting}
        title="Delete Category"
        message={`Delete "${deleteTarget?.name}"? Categories with existing transactions cannot be deleted.`}
        confirmLabel="Delete"
      />
    </div>
  );
}
