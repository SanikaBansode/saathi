import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { FamilyOverview, FamilyResult } from '../api/types';
import { ErrorNotice, LoadingBlock, PageHeading } from '../components/Feedback';
import { useI18n } from '../i18n';

const SCALE = [1, 2, 3, 4, 5];

export default function Family() {
  const { t } = useI18n();
  const [overview, setOverview] = useState<FamilyOverview | null>(null);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [result, setResult] = useState<FamilyResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.familyOverview();
      setOverview(data);
      const next: Record<string, number> = {};
      for (const statement of data.statements) next[statement.id] = 3;
      setAnswers(next);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('familyLoadFailed'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setSaveError(null);
    setBusy(true);
    try {
      const response = await api.saveFamilyCheckin(answers);
      setResult(response);
      setOverview((prev) =>
        prev
          ? {
              ...prev,
              today: response.checkin,
              history: [response.checkin, ...prev.history.filter((item) => item.date !== response.checkin.date)],
            }
          : prev
      );
    } catch (err) {
      setSaveError(err instanceof ApiError ? err.message : t('familySaveFailed'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && !overview) {
    return <LoadingBlock label={t('loading')} />;
  }

  if (error && !overview) {
    return <ErrorNotice message={error} onRetry={() => void load()} retryLabel={t('tryAgain')} />;
  }

  if (!overview) return null;

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('familyTitle')} subtitle={t('familySubtitle')} />

      <section className="card" aria-labelledby="family-check-title">
        <h2 id="family-check-title" className="text-xl font-bold text-calm-900">
          {t('familyCheckTitle')}
        </h2>
        <p className="mt-1 text-sm text-slate-600">{t('familyCheckHint')}</p>

        {result && (
          <div className="mt-4 rounded-2xl bg-sage-50 p-4" aria-live="polite">
            <p className="text-xs font-bold uppercase tracking-wide text-sage-800">{t('familyResultTitle')}</p>
            <p className="mt-1 text-lg font-bold text-sage-950">{result.checkin.band_title}</p>
            <p className="text-sm text-sage-900">
              {t('familyScoreLabel', { score: result.checkin.score, max: overview.statements.length * 5 })}
            </p>
            <p className="mt-3 text-xs font-bold uppercase tracking-wide text-sage-800">{t('familyTipsTitle')}</p>
            <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-sage-950">
              {result.tips.map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
          </div>
        )}

        {!result && overview.today && (
          <div className="mt-4 rounded-2xl bg-calm-50 p-4">
            <p className="text-sm font-semibold text-calm-900">{overview.today.band_title}</p>
            <p className="text-xs text-slate-600">
              {t('familyScoreLabel', { score: overview.today.score, max: overview.statements.length * 5 })}
            </p>
          </div>
        )}

        <form className="mt-4 space-y-3" onSubmit={onSubmit}>
          {saveError && <ErrorNotice message={saveError} />}
          {overview.statements.map((statement) => (
            <fieldset key={statement.id} className="rounded-2xl bg-calm-50/70 p-3">
              <legend className="px-1 text-sm font-semibold text-calm-900">{statement.text}</legend>
              <div className="mt-2 flex gap-2">
                {SCALE.map((value) => {
                  const active = answers[statement.id] === value;
                  return (
                    <label
                      key={value}
                      className={`flex min-h-[44px] flex-1 cursor-pointer items-center justify-center rounded-xl text-sm font-bold ring-1 transition ${
                        active ? 'bg-calm-600 text-white ring-calm-600' : 'bg-white text-calm-800 ring-calm-200'
                      }`}
                    >
                      <input
                        type="radio"
                        name={statement.id}
                        value={value}
                        checked={active}
                        onChange={() => setAnswers((prev) => ({ ...prev, [statement.id]: value }))}
                        className="sr-only"
                      />
                      {value}
                    </label>
                  );
                })}
              </div>
            </fieldset>
          ))}
          <button type="submit" className="btn-primary w-full" disabled={busy}>
            {busy ? t('familyCheckBusy') : t('familyCheckSubmit')}
          </button>
          <p className="text-xs leading-relaxed text-slate-500">{t('familyNote')}</p>
        </form>
      </section>

      <section className="card" aria-labelledby="family-scripts-title">
        <h2 id="family-scripts-title" className="text-xl font-bold text-calm-900">
          {t('familyScriptsTitle')}
        </h2>
        <p className="mt-1 text-sm text-slate-600">{t('familyScriptsHint')}</p>
        <div className="mt-3 space-y-2">
          {overview.scripts.map((script) => (
            <details key={script.id} className="rounded-2xl bg-calm-50/70 p-3">
              <summary className="cursor-pointer text-sm font-bold text-calm-900">{script.title}</summary>
              <p className="mt-2 text-sm text-slate-600">{script.situation}</p>
              <dl className="mt-2 space-y-2 text-sm">
                <div>
                  <dt className="text-xs font-bold uppercase tracking-wide text-calm-700">{t('familyScriptOpen')}</dt>
                  <dd className="text-slate-800">“{script.opening}”</dd>
                </div>
                <div>
                  <dt className="text-xs font-bold uppercase tracking-wide text-calm-700">{t('familyScriptSay')}</dt>
                  <dd className="text-slate-800">“{script.say}”</dd>
                </div>
                <div>
                  <dt className="text-xs font-bold uppercase tracking-wide text-calm-700">{t('familyScriptAsk')}</dt>
                  <dd className="text-slate-800">“{script.ask}”</dd>
                </div>
                <div>
                  <dt className="text-xs font-bold uppercase tracking-wide text-rose-700">{t('familyScriptAvoid')}</dt>
                  <dd className="text-slate-800">{script.avoid}</dd>
                </div>
              </dl>
            </details>
          ))}
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          <Link to="/roleplay" className="btn-secondary text-sm">
            {t('familyPracticeLink')}
          </Link>
          <Link to="/calm" className="btn-secondary text-sm">
            {t('familyCalmLink')}
          </Link>
        </div>
      </section>

      <section className="card" aria-labelledby="family-reset-title">
        <h2 id="family-reset-title" className="text-xl font-bold text-calm-900">
          {t('familyResetTitle')}
        </h2>
        <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm text-slate-700">
          <li>{t('familyReset1')}</li>
          <li>{t('familyReset2')}</li>
          <li>{t('familyReset3')}</li>
        </ol>
      </section>

      <section className="card" aria-labelledby="family-history-title">
        <h2 id="family-history-title" className="text-xl font-bold text-calm-900">
          {t('familyHistoryTitle')}
        </h2>
        {overview.history.length === 0 ? (
          <p className="mt-2 text-sm text-slate-600">{t('familyHistoryEmpty')}</p>
        ) : (
          <ul className="mt-2 space-y-1 text-sm text-slate-700">
            {overview.history.map((item) => (
              <li key={item.date} className="flex items-center justify-between gap-3 rounded-xl bg-calm-50/70 px-3 py-2">
                <span>{item.date}</span>
                <span className="font-semibold text-calm-900">
                  {item.band_title} · {item.score}/{overview.statements.length * 5}
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
