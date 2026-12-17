import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { ApiError } from '../api/client';
import type { Language } from '../api/types';
import { ErrorNotice } from '../components/Feedback';
import { PublicShell } from '../components/Layout';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../i18n';

const LANGUAGES: { value: Language; key: 'langEn' | 'langHi' | 'langHinglish' }[] = [
  { value: 'en', key: 'langEn' },
  { value: 'hi', key: 'langHi' },
  { value: 'hinglish', key: 'langHinglish' },
];

export default function Register() {
  const { t, setLang } = useI18n();
  const { register, user, loading } = useAuth();
  const navigate = useNavigate();
  const [nickname, setNickname] = useState('');
  const [pin, setPin] = useState('');
  const [language, setLanguage] = useState<Language>('en');
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (!loading && user) return <Navigate to="/home" replace />;

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!/^[A-Za-z0-9_]{3,20}$/.test(nickname.trim())) {
      setError(t('nicknameHint'));
      return;
    }
    if (!/^\d{4,6}$/.test(pin)) {
      setError(t('pinHint'));
      return;
    }
    if (!consent) {
      setError(t('consent'));
      return;
    }
    setBusy(true);
    try {
      await register(nickname.trim(), pin, language);
      setLang(language);
      navigate('/quiz', { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('registerFailed'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <PublicShell>
      <section className="card mx-auto max-w-xl animate-fade-up">
        <h1 className="text-2xl font-bold text-calm-900">{t('registerTitle')}</h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-600">{t('registerSubtitle')}</p>

        <form className="mt-6 space-y-5" onSubmit={onSubmit} noValidate>
          {error && <ErrorNotice message={error} />}
          <div>
            <label htmlFor="nickname" className="label">
              {t('nicknameLabel')}
            </label>
            <input
              id="nickname"
              name="nickname"
              className="input"
              autoComplete="username"
              value={nickname}
              onChange={(event) => setNickname(event.target.value)}
              aria-describedby="nickname-hint"
              required
            />
            <p id="nickname-hint" className="mt-1 text-xs text-slate-500">
              {t('nicknameHint')}
            </p>
          </div>
          <div>
            <label htmlFor="pin" className="label">
              {t('pinLabel')}
            </label>
            <input
              id="pin"
              name="pin"
              type="password"
              inputMode="numeric"
              pattern="[0-9]*"
              maxLength={6}
              className="input tracking-[0.4em]"
              autoComplete="new-password"
              value={pin}
              onChange={(event) => setPin(event.target.value.replace(/\D/g, ''))}
              aria-describedby="pin-hint"
              required
            />
            <p id="pin-hint" className="mt-1 text-xs text-slate-500">
              {t('pinHint')}
            </p>
          </div>

          <fieldset>
            <legend className="label">{t('languageLabel')}</legend>
            <div className="grid grid-cols-3 gap-2">
              {LANGUAGES.map((item) => (
                <label
                  key={item.value}
                  className={`flex min-h-[48px] cursor-pointer items-center justify-center rounded-2xl px-3 py-2 text-center text-sm font-semibold ring-1 transition ${
                    language === item.value
                      ? 'bg-calm-600 text-white ring-calm-600'
                      : 'bg-white text-calm-800 ring-calm-200 hover:bg-calm-50'
                  }`}
                >
                  <input
                    type="radio"
                    name="language"
                    value={item.value}
                    checked={language === item.value}
                    onChange={() => setLanguage(item.value)}
                    className="sr-only"
                  />
                  {t(item.key)}
                </label>
              ))}
            </div>
            <p className="mt-1 text-xs text-slate-500">{t('languageHint')}</p>
          </fieldset>

          <label className="flex items-start gap-3 rounded-2xl bg-calm-50 p-4 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={consent}
              onChange={(event) => setConsent(event.target.checked)}
              className="mt-1 h-5 w-5 rounded border-calm-300"
              required
            />
            <span>{t('consent')}</span>
          </label>

          <button type="submit" className="btn-primary w-full" disabled={busy}>
            {busy ? t('saving') : t('registerButton')}
          </button>
        </form>

        <p className="mt-5 text-center text-sm text-slate-600">
          {t('haveAccount')}{' '}
          <Link to="/login" className="link">
            {t('loginButton')}
          </Link>
        </p>
      </section>
    </PublicShell>
  );
}
