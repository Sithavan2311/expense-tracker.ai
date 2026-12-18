import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Wallet, UserPlus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { validateEmail, validateFullName, validatePassword } from '../utils/validators';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Input, Label, FieldError } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { Alert } from '../components/ui/Alert';

export function RegisterPage() {
  const { register } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    confirm_password: '',
  });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  function validate() {
    const next = {};
    const nameErr = validateFullName(form.full_name);
    if (nameErr) next.full_name = nameErr;
    const emailErr = validateEmail(form.email);
    if (emailErr) next.email = emailErr;
    const passErr = validatePassword(form.password);
    if (passErr) next.password = passErr;
    if (form.confirm_password !== form.password) {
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
      await register({
        full_name: form.full_name,
        email: form.email,
        password: form.password,
      });
      showToast('Account created! Welcome to Expense Tracker.');
      navigate('/dashboard');
    } catch (err) {
      setErrors({ submit: err.message || 'Registration failed.' });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-indigo-50 via-white to-emerald-50 p-4">
      <Card accent="emerald" className="w-full max-w-md shadow-lg">
        <CardHeader className="text-center">
          <Link to="/" className="mx-auto mb-2 flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white">
            <Wallet className="h-5 w-5" />
          </Link>
          <CardTitle className="text-xl">Create Your Account</CardTitle>
          <CardDescription>Start tracking expenses, income, and budgets securely</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {errors.submit && <Alert variant="error" message={errors.submit} />}

            <div>
              <Label htmlFor="reg-name" required>
                Full Name
              </Label>
              <Input
                id="reg-name"
                placeholder="Sithavan Kumar"
                value={form.full_name}
                error={Boolean(errors.full_name)}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              />
              <FieldError message={errors.full_name} />
            </div>

            <div>
              <Label htmlFor="reg-email" required>
                Email Address
              </Label>
              <Input
                id="reg-email"
                type="email"
                placeholder="you@example.com"
                value={form.email}
                error={Boolean(errors.email)}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
              <FieldError message={errors.email} />
            </div>

            <div>
              <Label htmlFor="reg-password" required>
                Password
              </Label>
              <Input
                id="reg-password"
                type="password"
                placeholder="Min 8 chars, upper, lower, number & symbol"
                value={form.password}
                error={Boolean(errors.password)}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
              />
              <FieldError message={errors.password} />
            </div>

            <div>
              <Label htmlFor="reg-confirm" required>
                Confirm Password
              </Label>
              <Input
                id="reg-confirm"
                type="password"
                placeholder="Re-enter password"
                value={form.confirm_password}
                error={Boolean(errors.confirm_password)}
                onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
              />
              <FieldError message={errors.confirm_password} />
            </div>

            <Button type="submit" variant="emerald" className="w-full" disabled={submitting}>
              <UserPlus className="h-4 w-4" />
              {submitting ? 'Creating Account...' : 'Create Account'}
            </Button>
          </form>

          <p className="mt-5 text-center text-sm text-slate-500">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-indigo-600 hover:underline">
              Sign in
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
