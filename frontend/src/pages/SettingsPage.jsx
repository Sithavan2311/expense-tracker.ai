import React, { useEffect, useState } from 'react';
import { Bell, Check, Save } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { dashboardService } from '../services/financeService';
import { CURRENCIES } from '../utils/formatters';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Input, Select, Label, FieldError } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { Badge } from '../components/ui/Badge';
import { EmptyState } from '../components/ui/Alert';

export function SettingsPage() {
  const { user, updateProfile } = useAuth();
  const { showToast } = useToast();

  const [currency, setCurrency] = useState(user?.currency || 'USD');
  const [alertPct, setAlertPct] = useState(String(user?.monthly_budget_alert_pct ?? 80));
  const [pctError, setPctError] = useState('');
  const [saving, setSaving] = useState(false);

  const [notifications, setNotifications] = useState([]);

  useEffect(() => {
    dashboardService
      .listNotifications()
      .then((res) => setNotifications(res || []))
      .catch(() => setNotifications([]));
  }, []);

  async function handleSave(e) {
    e.preventDefault();
    const num = Number(alertPct);
    if (Number.isNaN(num) || num < 10 || num > 100) {
      setPctError('Alert threshold must be between 10 and 100.');
      return;
    }
    setPctError('');
    setSaving(true);
    try {
      await updateProfile({ currency, monthly_budget_alert_pct: num });
      showToast('Preferences saved.');
    } catch (err) {
      showToast(err.message || 'Could not save settings.', 'error');
    } finally {
      setSaving(false);
    }
  }

  async function handleMarkRead(id) {
    await dashboardService.markNotificationRead(id);
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Settings & Alerts</h1>
        <p className="text-sm text-slate-500">Configure currency formatting and budget notification thresholds</p>
      </div>

      <Card accent="indigo">
        <CardHeader>
          <CardTitle>Application Preferences</CardTitle>
          <CardDescription>Changes apply across all ledgers, budgets, and reports</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSave} className="space-y-4" noValidate>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <Label htmlFor="set-currency">Display Currency</Label>
                <Select
                  id="set-currency"
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value)}
                >
                  {CURRENCIES.map((c) => (
                    <option key={c.code} value={c.code}>
                      {c.label}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <Label htmlFor="set-alert">Budget Warning Threshold (%)</Label>
                <Input
                  id="set-alert"
                  type="number"
                  min="10"
                  max="100"
                  value={alertPct}
                  error={Boolean(pctError)}
                  onChange={(e) => setAlertPct(e.target.value)}
                />
                <FieldError message={pctError} />
              </div>
            </div>

            <Button type="submit" variant="primary" disabled={saving}>
              <Save className="h-4 w-4" />
              {saving ? 'Saving...' : 'Save Preferences'}
            </Button>
          </form>
        </CardContent>
      </Card>

      <Card accent="amber">
        <CardHeader>
          <div className="flex items-center gap-2">
            <Bell className="h-4 w-4 text-amber-500" />
            <CardTitle>Budget Notifications</CardTitle>
          </div>
        </CardHeader>
        <CardContent>
          {notifications.length === 0 ? (
            <EmptyState
              icon={Bell}
              title="No notifications yet"
              description="Budget warnings and overrun alerts will appear here."
            />
          ) : (
            <div className="divide-y divide-slate-100">
              {notifications.map((n) => (
                <div key={n.id} className="flex items-center justify-between gap-4 py-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-semibold text-slate-900">{n.title}</p>
                      <Badge variant={n.level === 'danger' ? 'rose' : 'amber'}>{n.level}</Badge>
                      {!n.is_read && <Badge variant="indigo">New</Badge>}
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">{n.message}</p>
                  </div>
                  {!n.is_read && (
                    <Button variant="outline" size="sm" onClick={() => handleMarkRead(n.id)}>
                      <Check className="h-3.5 w-3.5" />
                      Mark Read
                    </Button>
                  )}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
