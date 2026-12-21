import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { LogIn } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { validateEmail } from '../utils/validators';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Input, Label, FieldError } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { Alert } from '../components/ui/Alert';
import { BrandMark } from '../components/BrandMark';

export function LoginPage() {
  const { login } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [form, setForm] = useState({ email: '', password: '' });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  function validate() {
    const next = {};
    const emailErr = validateEmail(form.email);
    if (emailErr) next.email = emailErr;
    if (!form.password) next.password = 'Password is required.';
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function handleSubmit(e) {
    e.preventDefault();
    if (!validate()) return;

    setSubmitting(true);
    try {
      await login({ email: form.email, password: form.password });
      showToast('Signed in successfully.');
      navigate('/dashboard');
    } catch (err) {
      setErrors({ submit: err.message || 'Invalid credentials.' });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-indigo-50 via-white to-sky-50 p-4">
      <Card accent="indigo" className="w-full max-w-md shadow-lg">
        <CardHeader className="text-center">
          <Link to="/" aria-label="Expense Tracker home" className="mx-auto mb-2 flex h-11 w-11 items-center justify-center text-indigo-600">
            <BrandMark className="h-9 w-9" />
          </Link>
          <CardTitle className="text-xl">Welcome Back</CardTitle>
          <CardDescription>Sign in to manage your expenses and budgets</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {errors.submit && <Alert variant="error" message={errors.submit} />}

            <div>
              <Label htmlFor="login-email" required>
                Email Address
              </Label>
              <Input
                id="login-email"
                type="email"
                placeholder="you@example.com"
                value={form.email}
                error={Boolean(errors.email)}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
              />
              <FieldError message={errors.email} />
            </div>

            <div>
              <Label htmlFor="login-password" required>
                Password
              </Label>
              <Input
                id="login-password"
                type="password"
                placeholder="Enter your password"
                value={form.password}
                error={Boolean(errors.password)}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
              />
              <FieldError message={errors.password} />
            </div>

            <Button type="submit" variant="primary" className="w-full" disabled={submitting}>
              <LogIn className="h-4 w-4" />
              {submitting ? 'Signing In...' : 'Sign In'}
            </Button>
          </form>

          <p className="mt-4 text-center text-sm">
            <Link to="/forgot-password" className="font-medium text-amber-600 hover:underline">
              Forgot your password?
            </Link>
          </p>

          <p className="mt-3 text-center text-sm text-slate-500">
            New to Expense Tracker?{' '}
            <Link to="/register" className="font-semibold text-emerald-600 hover:underline">
              Create an account
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
