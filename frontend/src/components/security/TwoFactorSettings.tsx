import React, { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'react-hot-toast';
import { ShieldCheckIcon, ShieldExclamationIcon } from '@heroicons/react/24/outline';
import { authService, MFASetup } from '../../services/auth';
import { useAuthStore } from '../../store/authStore';

const errorText = (err: any, fallback: string) => err?.response?.data?.detail || fallback;

const RecoveryCodes: React.FC<{ codes: string[]; onDone: () => void }> = ({ codes, onDone }) => {
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(codes.join('\n'));
      toast.success('Recovery codes copied');
    } catch {
      toast.error('Copy failed — select and copy them manually');
    }
  };
  return (
    <div className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-4 dark:border-amber-800 dark:bg-amber-900/20">
      <p className="text-sm font-medium text-amber-900 dark:text-amber-200">
        Save these recovery codes somewhere safe. Each works once if you lose your phone.
        They won't be shown again.
      </p>
      <ul className="mt-3 grid grid-cols-2 gap-2 font-mono text-sm text-gray-900 dark:text-gray-100">
        {codes.map((c) => (
          <li key={c} className="rounded bg-white px-2 py-1 dark:bg-gray-800">{c}</li>
        ))}
      </ul>
      <div className="mt-4 flex gap-3">
        <button type="button" onClick={copy} className="btn btn-secondary btn-sm">Copy codes</button>
        <button type="button" onClick={onDone} className="btn btn-primary btn-sm">I've saved them</button>
      </div>
    </div>
  );
};

const TwoFactorSettings: React.FC = () => {
  const queryClient = useQueryClient();
  const { fetchUser, logoutAll } = useAuthStore();
  const { data: status, isLoading } = useQuery({
    queryKey: ['mfa-status'],
    queryFn: () => authService.getMFAStatus(),
  });

  const [setup, setSetup] = useState<MFASetup | null>(null);
  const [code, setCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [recoveryCodes, setRecoveryCodes] = useState<string[] | null>(null);
  const [mode, setMode] = useState<'idle' | 'disable' | 'regenerate'>('idle');

  const refresh = async () => {
    await queryClient.invalidateQueries({ queryKey: ['mfa-status'] });
    await fetchUser();
  };

  const start = async () => {
    setBusy(true);
    try {
      setSetup(await authService.startMFASetup());
      setCode('');
    } catch (err) {
      toast.error(errorText(err, 'Could not start setup'));
    } finally {
      setBusy(false);
    }
  };

  const confirm = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await authService.confirmMFASetup(code.trim());
      setRecoveryCodes(res.recovery_codes);
      setSetup(null);
      setCode('');
      toast.success('Two-factor authentication enabled. Other devices were signed out.');
      await refresh();
    } catch (err) {
      toast.error(errorText(err, 'Invalid code'));
    } finally {
      setBusy(false);
    }
  };

  const submitCodeAction = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    try {
      if (mode === 'disable') {
        await authService.disableMFA(code.trim());
        toast.success('Two-factor authentication disabled');
      } else if (mode === 'regenerate') {
        const res = await authService.regenerateRecoveryCodes(code.trim());
        setRecoveryCodes(res.recovery_codes);
      }
      setMode('idle');
      setCode('');
      await refresh();
    } catch (err) {
      toast.error(errorText(err, 'Invalid code'));
    } finally {
      setBusy(false);
    }
  };

  const signOutEverywhere = async () => {
    if (!window.confirm('Sign out of Montlify on every device, including this one?')) return;
    await logoutAll();
    window.location.href = '/login';
  };

  return (
    <div className="space-y-6">
      <div className="card">
        <div className="flex items-start gap-3">
          {status?.enabled ? (
            <ShieldCheckIcon className="h-6 w-6 flex-shrink-0 text-green-600" />
          ) : (
            <ShieldExclamationIcon className="h-6 w-6 flex-shrink-0 text-gray-400" />
          )}
          <div className="flex-1">
            <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Two-factor authentication</h2>
            <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
              {isLoading
                ? 'Loading…'
                : status?.enabled
                  ? `Enabled. ${status.recovery_codes_remaining} recovery code(s) left.`
                  : 'Add a second step to sign-in using an authenticator app (Google Authenticator, 1Password, Authy…).'}
            </p>
            {status?.required && !status.enabled && (
              <p className="mt-2 text-sm font-medium text-red-600 dark:text-red-400">
                Your account has staff access — two-factor authentication is required before admin
                actions will work.
              </p>
            )}
          </div>
        </div>

        {recoveryCodes && <RecoveryCodes codes={recoveryCodes} onDone={() => setRecoveryCodes(null)} />}

        {!status?.enabled && !setup && (
          <button type="button" onClick={start} disabled={busy || isLoading} className="btn btn-primary mt-4">
            Set up two-factor authentication
          </button>
        )}

        {setup && (
          <form onSubmit={confirm} className="mt-4 space-y-4">
            <p className="text-sm text-gray-700 dark:text-gray-300">
              1. Scan this QR code with your authenticator app.
            </p>
            <img src={setup.qr_svg} alt="Two-factor setup QR code" className="h-48 w-48 rounded bg-white p-2" />
            <p className="text-xs text-gray-500 dark:text-gray-400">
              Can't scan? Enter this key manually: <span className="font-mono break-all">{setup.secret}</span>
            </p>
            <label className="block text-sm text-gray-700 dark:text-gray-300">
              2. Enter the 6-digit code it shows
              <input
                className="input mt-1 max-w-xs tracking-widest"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={6}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                required
              />
            </label>
            <div className="flex gap-3">
              <button type="submit" disabled={busy || code.trim().length !== 6} className="btn btn-primary">
                Verify and enable
              </button>
              <button type="button" onClick={() => setSetup(null)} className="btn btn-ghost">Cancel</button>
            </div>
          </form>
        )}

        {status?.enabled && mode === 'idle' && !recoveryCodes && (
          <div className="mt-4 flex flex-wrap gap-3">
            <button type="button" onClick={() => setMode('regenerate')} className="btn btn-secondary">
              New recovery codes
            </button>
            <button type="button" onClick={() => setMode('disable')} className="btn btn-danger">
              Disable
            </button>
          </div>
        )}

        {status?.enabled && mode !== 'idle' && (
          <form onSubmit={submitCodeAction} className="mt-4 space-y-3">
            <label className="block text-sm text-gray-700 dark:text-gray-300">
              {mode === 'disable'
                ? 'Enter a code from your authenticator app (or a recovery code) to disable 2FA'
                : 'Enter a code from your authenticator app to generate new recovery codes'}
              <input
                className="input mt-1 max-w-xs tracking-widest"
                autoComplete="one-time-code"
                value={code}
                onChange={(e) => setCode(e.target.value)}
                required
              />
            </label>
            <div className="flex gap-3">
              <button type="submit" disabled={busy || !code.trim()}
                className={mode === 'disable' ? 'btn btn-danger' : 'btn btn-primary'}>
                {mode === 'disable' ? 'Disable 2FA' : 'Generate codes'}
              </button>
              <button type="button" onClick={() => { setMode('idle'); setCode(''); }} className="btn btn-ghost">
                Cancel
              </button>
            </div>
          </form>
        )}
      </div>

      <div className="card">
        <h2 className="text-xl font-semibold text-gray-900 dark:text-white">Sessions</h2>
        <p className="mt-1 text-sm text-gray-600 dark:text-gray-400">
          Lost a device or signed in somewhere public? Sign out everywhere at once.
        </p>
        <button type="button" onClick={signOutEverywhere} className="btn btn-secondary mt-4">
          Sign out of all devices
        </button>
      </div>
    </div>
  );
};

export default TwoFactorSettings;
