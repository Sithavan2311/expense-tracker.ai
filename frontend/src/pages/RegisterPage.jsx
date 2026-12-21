import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, UserPlus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { validateEmail, validateFullName, validatePassword } from '../utils/validators';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Input, Label, FieldError } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { Alert } from '../components/ui/Alert';
import { BrandMark } from '../components/BrandMark';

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
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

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
          <Link to="/" aria-label="Expense Tracker home" className="mx-auto mb-2 flex h-11 w-11 items-center justify-center text-indigo-600">
            <BrandMark className="h-9 w-9" />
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
                placeholder="e.g. Alex Morgan"
                autoComplete="name"
                required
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
                autoComplete="email"
                required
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
              <div className="relative">
                <Input
                  id="reg-password"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="Create a strong password"
                  autoComplete="new-password"
                  required
                  aria-describedby="reg-password-help reg-password-error"
                  value={form.password}
                  error={Boolean(errors.password)}
                  className="pr-12"
                  onChange={(e) => setForm({ ...form, password: e.target.value })}
                />
                <button
                  type="button"
                  className="absolute inset-y-0 right-0 flex w-11 items-center justify-center rounded-r-lg text-slate-500 hover:text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-indigo-500"
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  aria-pressed={showPassword}
                  onClick={() => setShowPassword((visible) => !visible)}
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              <p id="reg-password-help" className="mt-1.5 text-xs text-slate-500">
                Use at least 8 characters with uppercase, lowercase, a number, and a symbol.
              </p>
              <div id="reg-password-error"><FieldError message={errors.password} /></div>
            </div>

            <div>
              <Label htmlFor="reg-confirm" required>
                Confirm Password
              </Label>
              <div className="relative">
                <Input
                  id="reg-confirm"
                  type={showConfirmPassword ? 'text' : 'password'}
                  placeholder="Enter your password again"
                  autoComplete="new-password"
                  required
                  aria-describedby="reg-confirm-error"
                  value={form.confirm_password}
                  error={Boolean(errors.confirm_password)}
                  className="pr-12"
                  onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
                />
                <button
                  type="button"
                  className="absolute inset-y-0 right-0 flex w-11 items-center justify-center rounded-r-lg text-slate-500 hover:text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-indigo-500"
                  aria-label={showConfirmPassword ? 'Hide confirmation password' : 'Show confirmation password'}
                  aria-pressed={showConfirmPassword}
                  onClick={() => setShowConfirmPassword((visible) => !visible)}
                >
                  {showConfirmPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              <div id="reg-confirm-error"><FieldError message={errors.confirm_password} /></div>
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
