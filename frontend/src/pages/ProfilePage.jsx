import React, { useState } from 'react';
import { UserCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { validateFullName } from '../utils/validators';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/Card';
import { Input, Label, FieldError } from '../components/ui/Input';
import { Button } from '../components/ui/Button';
import { Alert } from '../components/ui/Alert';

export function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const { showToast } = useToast();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    const err = validateFullName(fullName);
    if (err) {
      setError(err);
      return;
    }
    setError('');
    setSaving(true);
    try {
      await updateProfile({ full_name: fullName.trim() });
      showToast('Profile updated successfully.');
    } catch (apiErr) {
      setError(apiErr.message || 'Could not update profile.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Profile</h1>
        <p className="text-sm text-slate-500">Manage your personal account identity</p>
      </div>

      <Card accent="sky">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-gradient-to-br from-sky-500 to-indigo-600 text-lg font-bold text-white">
              {(user?.full_name || 'U').charAt(0).toUpperCase()}
            </div>
            <div>
              <CardTitle>{user?.full_name}</CardTitle>
              <CardDescription>{user?.email}</CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4" noValidate>
            {error && <Alert variant="error" message={error} />}

            <div>
              <Label htmlFor="prof-name" required>
                Full Name
              </Label>
              <Input
                id="prof-name"
                value={fullName}
                error={Boolean(error)}
                onChange={(e) => setFullName(e.target.value)}
              />
              <FieldError message={error} />
            </div>

            <div>
              <Label htmlFor="prof-email">Email Address</Label>
              <Input id="prof-email" value={user?.email || ''} disabled />
            </div>

            <Button type="submit" variant="sky" disabled={saving}>
              <UserCheck className="h-4 w-4" />
              {saving ? 'Saving...' : 'Update Profile'}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
