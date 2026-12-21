import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound } from 'lucide-react';
import { authService } from '../services/financeService';
import { validateEmail } from '../utils/validators';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Input, Label, FieldError } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { Alert } from '../components/ui/Alert';
import { BrandMark } from '../components/BrandMark';

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    const emailErr = validateEmail(email);
    if (emailErr) {
      setError(emailErr);
      return;
    }
    setError('');
    setSubmitting(true);
    try {
      const res = await authService.forgotPassword(email);
      setResult(res);
    } catch (err) {
      setError(err.message || 'Could not process reset request.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-indigo-50 via-white to-amber-50 p-4">
      <Card accent="amber" className="w-full max-w-md shadow-lg">
        <CardHeader className="text-center">
          <Link
            to="/"
            aria-label="Expense Tracker home"
            className="mx-auto mb-2 flex h-11 w-11 items-center justify-center text-indigo-600"
          >
            <BrandMark className="h-9 w-9" />
          </Link>
          <CardTitle className="text-xl">Forgot Password</CardTitle>
          <CardDescription>Request a single-use password reset token</CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {error && <Alert variant="error" message={error} />}
            {result && <Alert variant="success" message={result.message} />}
            {result?.dev_reset_token && (
              <Alert
                variant="info"
                title="Development Reset Link"
                message={
                  <span>
                    Use token:{' '}
                    <Link
                      to={`/reset-password?token=${encodeURIComponent(result.dev_reset_token)}`}
                      className="font-semibold underline"
                    >
                      Open Reset Page
                    </Link>
                  </span>
                }
              />
            )}

            <div>
              <Label htmlFor="fp-email" required>
                Email Address
              </Label>
              <Input
                id="fp-email"
                type="email"
                placeholder="you@example.com"
                value={email}
                error={Boolean(error)}
                onChange={(e) => setEmail(e.target.value)}
              />
              <FieldError message={error} />
            </div>

            <Button type="submit" variant="amber" className="w-full" disabled={submitting}>
              <KeyRound className="h-4 w-4" />
              {submitting ? 'Sending...' : 'Request Reset Link'}
            </Button>
          </form>

          <p className="mt-5 text-center text-sm text-slate-500">
            Remembered your password?{' '}
            <Link to="/login" className="font-semibold text-indigo-600 hover:underline">
              Back to Sign In
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
