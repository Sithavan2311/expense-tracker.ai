import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { ShieldCheck } from 'lucide-react';
import { authService } from '../services/financeService';
import { useToast } from '../context/ToastContext';
import { validatePassword } from '../utils/validators';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Input, Label, FieldError } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { Alert } from '../components/ui/Alert';
import { BrandMark } from '../components/BrandMark';

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    token: searchParams.get('token') || '',
    new_password: '',
    confirm_password: '',
  });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  function validate() {
    const next = {};
    if (!form.token.trim()) next.token = 'Reset token is required.';
    const pwErr = validatePassword(form.new_password);
    if (pwErr) next.new_password = pwErr;
    if (form.confirm_password !== form.new_password) {
      next.confirm_password = 'Passwords do not match.';
    }
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      await authService.resetPassword({
        token: form.token.trim(),
        new_password: form.new_password,
      });
      showToast('Password reset successful. Please sign in.');
      navigate('/login');
    } catch (err) {
      setErrors({ submit: err.message || 'Password reset failed.' });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-indigo-50 via-white to-emerald-50 p-4">
      <Card accent="indigo" className="w-full max-w-md shadow-lg">
        <CardHeader className="text-center">
          <Link
            to="/"
            aria-label="Expense Tracker home"
            className="mx-auto mb-2 flex h-11 w-11 items-center justify-center text-indigo-600"
          >
            <BrandMark className="h-9 w-9" />
          </Link>
          <CardTitle className="text-xl">Reset Password</CardTitle>
          <CardDescription>Choose a strong new password for your account</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {errors.submit && <Alert variant="error" message={errors.submit} />}

            <div>
              <Label htmlFor="rp-token" required>
                Reset Token
              </Label>
              <Input
                id="rp-token"
                placeholder="Paste your reset token"
                value={form.token}
                error={Boolean(errors.token)}
                onChange={(e) => setForm({ ...form, token: e.target.value })}
              />
              <FieldError message={errors.token} />
            </div>

            <div>
              <Label htmlFor="rp-new" required>
                New Password
              </Label>
              <Input
                id="rp-new"
                type="password"
                placeholder="Min 8 chars, upper, lower, digit, symbol"
                value={form.new_password}
                error={Boolean(errors.new_password)}
                onChange={(e) => setForm({ ...form, new_password: e.target.value })}
              />
              <FieldError message={errors.new_password} />
            </div>

            <div>
              <Label htmlFor="rp-confirm" required>
                Confirm New Password
              </Label>
              <Input
                id="rp-confirm"
                type="password"
                placeholder="Re-enter new password"
                value={form.confirm_password}
                error={Boolean(errors.confirm_password)}
                onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
              />
              <FieldError message={errors.confirm_password} />
            </div>

            <Button type="submit" variant="primary" className="w-full" disabled={submitting}>
              <ShieldCheck className="h-4 w-4" />
              {submitting ? 'Updating...' : 'Reset Password'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
