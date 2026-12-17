import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { Safety, SafetyPayload } from '../api/types';
import CrisisScreen from '../components/CrisisScreen';
import { ErrorNotice, PageHeading } from '../components/Feedback';
import { useI18n } from '../i18n';

export default function Safety() {
  const { t } = useI18n();
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Safety | null>(null);
  const [crisis, setCrisis] = useState<SafetyPayload | null>(null);

  const onCheck = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!text.trim()) return;
    setBusy(true);
    try {
      const response = await api.safetyCheck(text.trim(), 'check');
      setResult(response);
      if (response.level === 'CRISIS' && response.payload) {
        setCrisis(response.payload);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('safetyCheckFailed'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('safetyTitle')} subtitle={t('safetySubtitle')} />

      {crisis && <CrisisScreen payload={crisis} onContinue={() => setCrisis(null)} />}

      <section className="card border-2 border-calm-200" aria-labelledby="helplines-title">
        <h2 id="helplines-title" className="text-xl font-bold text-calm-900">
          {t('safetyImmediateTitle')}
        </h2>
        <p className="mt-1 text-sm text-slate-600">{t('safetyImmediateText')}</p>
        <div className="mt-4 space-y-3">
          <a
            href="tel:14416"
            className="flex min-h-[68px] flex-col items-center justify-center rounded-2xl bg-calm-600 px-4 py-3 text-white transition hover:bg-calm-700"
          >
            <span className="text-3xl font-extrabold tracking-wide">14416</span>
            <span className="text-sm text-calm-50">{t('safetyHelpline1Name')}</span>
          </a>
          <a
            href="tel:18008914416"
            className="flex min-h-[64px] flex-col items-center justify-center rounded-2xl bg-white px-4 py-3 text-calm-800 ring-2 ring-calm-300 transition hover:bg-calm-50"
          >
            <span className="text-2xl font-extrabold tracking-wide">1-800-891-4416</span>
            <span className="text-sm text-calm-700">{t('safetyHelpline2Name')}</span>
          </a>
        </div>
        <div className="mt-4 rounded-2xl bg-rose-50 p-4">
          <a href="tel:112" className="btn-danger w-full">
            🚨 {t('safetyEmergency')}
          </a>
          <p className="mt-2 text-sm text-rose-900">{t('safetyEmergencyText')}</p>
        </div>
      </section>

      <section className="card" aria-labelledby="trusted-title">
        <h2 id="trusted-title" className="text-xl font-bold text-calm-900">
          {t('safetyTrustedTitle')}
        </h2>
        <p className="mt-2 text-base leading-relaxed text-slate-700">{t('safetyTrustedText')}</p>
        <h3 className="mt-4 text-base font-bold text-calm-900">{t('safetyStepsTitle')}</h3>
        <ol className="mt-2 list-decimal space-y-2 pl-5 text-base text-slate-700">
          <li>{t('safetyStep1')}</li>
          <li>{t('safetyStep2')}</li>
          <li>{t('safetyStep3')}</li>
        </ol>
        <Link to="/calm" className="btn-sage mt-4">
          🌿 {t('safetyCalmLink')}
        </Link>
      </section>

      <section className="card" aria-labelledby="safety-check-title">
        <h2 id="safety-check-title" className="text-xl font-bold text-calm-900">
          {t('safetyCheckTitle')}
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">{t('safetyCheckText')}</p>
        <form className="mt-4 space-y-3" onSubmit={onCheck}>
          {error && <ErrorNotice message={error} />}
          <label htmlFor="safety-text" className="sr-only">
            {t('safetyCheckPlaceholder')}
          </label>
          <textarea
            id="safety-text"
            className="input min-h-[96px]"
            maxLength={5000}
            placeholder={t('safetyCheckPlaceholder')}
            value={text}
            onChange={(event) => setText(event.target.value)}
          />
          <button type="submit" className="btn-primary w-full" disabled={busy || !text.trim()}>
            {busy ? t('safetyChecking') : t('safetyCheckButton')}
          </button>
        </form>

        {result && (
          <div
            role="status"
            aria-live="polite"
            className={`mt-4 rounded-2xl p-4 text-sm font-medium ${
              result.level === 'SAFE'
                ? 'bg-sage-50 text-sage-900'
                : result.level === 'DISTRESS'
                  ? 'bg-amber-50 text-amber-950'
                  : 'bg-rose-50 text-rose-950'
            }`}
          >
            <p>
              {result.level === 'SAFE'
                ? t('safetyResultSafe')
                : result.level === 'DISTRESS'
                  ? t('safetyResultDistress')
                  : t('safetyResultCrisis')}
            </p>
            {result.payload && result.level === 'DISTRESS' && (
              <ul className="mt-2 list-disc space-y-1 pl-5 font-normal">
                {result.payload.steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
