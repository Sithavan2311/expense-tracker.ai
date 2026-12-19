import React from 'react';
import { beforeEach, describe, expect, it } from 'vitest';
import { MemoryRouter } from 'react-router-dom';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AuthProvider } from '../context/AuthContext';
import { ToastProvider } from '../context/ToastContext';
import { AppRoutes } from '../App';

function renderAt(initialRoute) {
  return render(
    <MemoryRouter
      initialEntries={[initialRoute]}
      future={{ v7_startTransition: true, v7_relativeSplatPath: true }}
    >
      <ToastProvider>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </ToastProvider>
    </MemoryRouter>
  );
}

describe('Frontend Integration & Security Tests', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('TC-FE-06: renders Landing Page with navigation CTAs', async () => {
    renderAt('/');
    expect((await screen.findAllByText(/Expense Tracker/i)).length).toBeGreaterThan(0);
    expect(screen.getByRole('link', { name: /Get Started/i })).toBeInTheDocument();
  });

  it('TC-FE-07: redirects unauthenticated user from /dashboard to /login', async () => {
    renderAt('/dashboard');
    await waitFor(() => {
      expect(screen.getByText(/Welcome Back/i)).toBeInTheDocument();
    });
  });

  it('TC-FE-08: registers a user and shows clean empty dashboard state', async () => {
    const user = userEvent.setup();
    renderAt('/register');

    await user.type(await screen.findByLabelText(/Full Name/i), 'Sithavan Test');
    await user.type(screen.getByLabelText(/Email Address/i), 'sithavan@test.com');
    await user.type(screen.getByLabelText(/^Password/i), 'Secret@123');
    await user.type(screen.getByLabelText(/Confirm Password/i), 'Secret@123');
    await user.click(screen.getByRole('button', { name: /Create Account/i }));

    await waitFor(
      () => {
        expect(screen.getByText(/Welcome, Sithavan Test/i)).toBeInTheDocument();
      },
      { timeout: 10000 }
    );
    expect(screen.getByText(/No transactions yet/i)).toBeInTheDocument();
  });

  it('TC-FE-09: rejects duplicate email registration and wrong login password', async () => {
    const user = userEvent.setup();
    renderAt('/register');

    await user.type(await screen.findByLabelText(/Full Name/i), 'User One');
    await user.type(screen.getByLabelText(/Email Address/i), 'dup@test.com');
    await user.type(screen.getByLabelText(/^Password/i), 'Secret@123');
    await user.type(screen.getByLabelText(/Confirm Password/i), 'Secret@123');
    await user.click(screen.getByRole('button', { name: /Create Account/i }));

    await waitFor(() => {
      expect(screen.getByText(/Welcome, User One/i)).toBeInTheDocument();
    });

    await user.click(screen.getByRole('button', { name: /Sign Out/i }));
    await waitFor(() => {
      expect(screen.getByText(/Welcome Back/i)).toBeInTheDocument();
    });

    await user.type(screen.getByLabelText(/Email Address/i), 'dup@test.com');
    await user.type(screen.getByLabelText(/Password/i), 'Wrong@123');
    await user.click(screen.getByRole('button', { name: /Sign In/i }));
    expect(await screen.findByText(/Invalid email or password/i)).toBeInTheDocument();

    await user.click(screen.getByRole('link', { name: /Create an account/i }));
    await user.type(await screen.findByLabelText(/Full Name/i), 'User Two');
    await user.type(screen.getByLabelText(/Email Address/i), 'dup@test.com');
    await user.type(screen.getByLabelText(/^Password/i), 'Secret@123');
    await user.type(screen.getByLabelText(/Confirm Password/i), 'Secret@123');
    await user.click(screen.getByRole('button', { name: /Create Account/i }));

    expect(await screen.findByText(/already exists/i)).toBeInTheDocument();
  });

  it('TC-FE-10: rejects negative expense amount and saves valid expense', async () => {
    const user = userEvent.setup();
    renderAt('/register');

    await user.type(await screen.findByLabelText(/Full Name/i), 'Sithavan Test');
    await user.type(screen.getByLabelText(/Email Address/i), 'exp@test.com');
    await user.type(screen.getByLabelText(/^Password/i), 'Secret@123');
    await user.type(screen.getByLabelText(/Confirm Password/i), 'Secret@123');
    await user.click(screen.getByRole('button', { name: /Create Account/i }));

    await waitFor(
      () => {
        expect(screen.getByText(/Welcome, Sithavan Test/i)).toBeInTheDocument();
      },
      { timeout: 10000 }
    );

    await user.click(screen.getByRole('link', { name: /^Expenses$/i }));
    await waitFor(() => {
      expect(screen.getByText(/Expense Ledger/i)).toBeInTheDocument();
    });

    await user.click(screen.getAllByRole('button', { name: /Add Expense/i })[0]);
    await user.type(screen.getByLabelText(/Amount/i), '-50');
    await user.click(screen.getByRole('button', { name: /Create Record/i }));

    expect(await screen.findByText(/Amount must be greater than zero/i)).toBeInTheDocument();

    const amountInput = screen.getByLabelText(/Amount/i);
    await user.clear(amountInput);
    await user.type(amountInput, '45.50');
    await user.type(screen.getByLabelText(/Description/i), 'Team Lunch');
    await user.click(screen.getByRole('button', { name: /Create Record/i }));

    await waitFor(() => {
      expect(screen.getByText('Team Lunch')).toBeInTheDocument();
    });
  });

  it('TC-FE-11: completes forgot password and reset password flow', async () => {
    const user = userEvent.setup();
    renderAt('/register');

    await user.type(await screen.findByLabelText(/Full Name/i), 'Reset User');
    await user.type(screen.getByLabelText(/Email Address/i), 'resetui@test.com');
    await user.type(screen.getByLabelText(/^Password/i), 'OldPass@123');
    await user.type(screen.getByLabelText(/Confirm Password/i), 'OldPass@123');
    await user.click(screen.getByRole('button', { name: /Create Account/i }));

    await waitFor(
      () => {
        expect(screen.getByText(/Welcome, Reset User/i)).toBeInTheDocument();
      },
      { timeout: 5000 }
    );

    await user.click(screen.getByRole('button', { name: /Sign Out/i }));
    await user.click(await screen.findByRole('link', { name: /Forgot your password/i }));

    await screen.findByText(/Forgot Password/i);
    await user.type(screen.getByLabelText(/Email Address/i), 'resetui@test.com');
    await user.click(screen.getByRole('button', { name: /Request Reset Link/i }));

    const resetLink = await screen.findByRole('link', { name: /Open Reset Page/i });
    await user.click(resetLink);

    await user.type(await screen.findByLabelText(/^New Password/i), 'NewPass@456');
    await user.type(screen.getByLabelText(/Confirm New Password/i), 'NewPass@456');
    await user.click(screen.getByRole('button', { name: /Reset Password/i }));

    await waitFor(() => {
      expect(screen.getByText(/Welcome Back/i)).toBeInTheDocument();
    });
  });
});
