import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { ApiError } from '../api/client';
import { ErrorNotice } from '../components/Feedback';
import { PublicShell } from '../components/Layout';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../i18n';

export default function Login() {
  const { t } = useI18n();
  const { login, user, loading } = useAuth();
  const navigate = useNavigate();
  const [nickname, setNickname] = useState('');
  const [pin, setPin] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!loading && user) return <Navigate to="/home" replace />;

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const loggedIn = await login(nickname.trim(), pin);
      navigate(loggedIn.onboarding_complete ? '/home' : '/quiz', { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('loginFailed'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <PublicShell>
      <section className="card mx-auto max-w-md animate-fade-up">
        <h1 className="text-2xl font-bold text-calm-900">{t('loginTitle')}</h1>
        <p className="mt-2 text-sm text-slate-600">{t('loginSubtitle')}</p>

        <form className="mt-6 space-y-5" onSubmit={onSubmit} noValidate>
          {error && <ErrorNotice message={error} />}
          <div>
            <label htmlFor="login-nickname" className="label">
              {t('nicknameLabel')}
            </label>
            <input
              id="login-nickname"
              className="input"
              autoComplete="username"
              value={nickname}
              onChange={(event) => setNickname(event.target.value)}
              required
            />
          </div>
          <div>
            <label htmlFor="login-pin" className="label">
              {t('pinLabel')}
            </label>
            <input
              id="login-pin"
              type="password"
              inputMode="numeric"
              pattern="[0-9]*"
              maxLength={6}
              className="input tracking-[0.4em]"
              autoComplete="current-password"
              value={pin}
              onChange={(event) => setPin(event.target.value.replace(/\D/g, ''))}
              required
            />
          </div>
          <button type="submit" className="btn-primary w-full" disabled={busy}>
            {busy ? t('loading') : t('loginButton')}
          </button>
        </form>

        <div className="mt-5 rounded-2xl bg-lavender-50 p-4 text-sm text-lavender-900">
          <p className="font-semibold">{t('demoTitle')}</p>
          <p className="mt-1">{t('demoText')}</p>
          <button
            type="button"
            className="btn-secondary mt-3 min-h-[44px] text-sm"
            onClick={() => {
              setNickname('demo');
              setPin('123456');
            }}
          >
            {t('demoTitle')}
          </button>
        </div>

        <p className="mt-5 text-center text-sm text-slate-600">
          {t('noAccount')}{' '}
          <Link to="/register" className="link">
            {t('ctaRegister')}
          </Link>
        </p>
      </section>
    </PublicShell>
  );
}
