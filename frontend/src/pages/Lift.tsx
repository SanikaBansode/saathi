import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { LiftToday } from '../api/types';
import { ErrorNotice, LoadingBlock, PageHeading } from '../components/Feedback';
import { useI18n } from '../i18n';

export default function Lift() {
  const { t } = useI18n();
  const [today, setToday] = useState<LiftToday | null>(null);
  const [selected, setSelected] = useState<string[]>([]);
  const [showAll, setShowAll] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.liftToday();
      setToday(data);
      setSelected(data.done);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('liftLoadFailed'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  const toggle = (id: string) => {
    setSaved(false);
    setSelected((prev) => (prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]));
  };

  const onSave = async () => {
    setSaveError(null);
    setBusy(true);
    try {
      const response = await api.saveLift(selected);
      setToday((prev) => (prev ? { ...prev, done: response.done } : prev));
      setSaved(true);
    } catch (err) {
      setSaveError(err instanceof ApiError ? err.message : t('liftSaveFailed'));
    } finally {
      setBusy(false);
    }
  };

  if (loading && !today) {
    return <LoadingBlock label={t('loading')} />;
  }

  if (error && !today) {
    return <ErrorNotice message={error} onRetry={() => void load()} retryLabel={t('tryAgain')} />;
  }

  if (!today) return null;

  // Keep actions the student already saved visible, even when they are not in today's three.
  const suggestedIds = new Set(today.suggested.map((action) => action.id));
  const savedExtras = today.all_actions.filter(
    (action) => today.done.includes(action.id) && !suggestedIds.has(action.id)
  );
  const visible = showAll ? today.all_actions : [...today.suggested, ...savedExtras];

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('liftTitle')} subtitle={t('liftSubtitle')} />

      {today.gentle_note && (
        <section className="card border-2 border-lavender-200 bg-lavender-50" aria-labelledby="lift-low-title">
          <h2 id="lift-low-title" className="text-lg font-bold text-lavender-900">
            {t('liftLowMoodTitle')}
          </h2>
          <p className="mt-1 text-sm leading-relaxed text-lavender-900">{t('liftLowMoodText')}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Link to="/calm" className="btn-secondary text-sm">
              {t('liftLowMoodCalm')}
            </Link>
            <Link to="/safety" className="btn-lavender text-sm">
              {t('liftLowMoodHelp')}
            </Link>
          </div>
        </section>
      )}

      <section className="card" aria-labelledby="lift-today-title">
        <h2 id="lift-today-title" className="text-xl font-bold text-calm-900">
          {t('liftTodayTitle')}
        </h2>
        <p className="mt-1 text-sm text-slate-600">{t('liftPickHint')}</p>

        <div className="mt-3 space-y-2">
          {visible.map((action) => {
            const active = selected.includes(action.id);
            return (
              <button
                key={action.id}
                type="button"
                aria-pressed={active}
                onClick={() => toggle(action.id)}
                className={`flex w-full items-start gap-3 rounded-2xl p-3 text-left ring-1 transition ${
                  active ? 'bg-sage-50 ring-sage-300' : 'bg-white ring-calm-200 hover:bg-calm-50'
                }`}
              >
                <span aria-hidden="true" className="text-2xl">
                  {action.icon}
                </span>
                <span className="flex-1">
                  <span className="block text-sm font-bold text-calm-900">{action.title}</span>
                  <span className="block text-sm text-slate-600">{action.text}</span>
                </span>
                <span
                  aria-hidden="true"
                  className={`mt-1 grid h-6 w-6 shrink-0 place-items-center rounded-full text-xs font-bold ${
                    active ? 'bg-sage-600 text-white' : 'bg-calm-100 text-calm-700'
                  }`}
                >
                  {active ? '✓' : '+'}
                </span>
              </button>
            );
          })}
        </div>

        <button type="button" className="btn-ghost mt-2 text-sm" onClick={() => setShowAll((value) => !value)}>
          {showAll ? t('liftFewerIdeas') : t('liftMoreIdeas')}
        </button>

        <div className="mt-3 space-y-2">
          {saveError && <ErrorNotice message={saveError} />}
          <button type="button" className="btn-primary w-full" onClick={() => void onSave()} disabled={busy}>
            {busy ? t('saving') : t('liftSave')}
          </button>
          {saved && (
            <p role="status" className="text-sm font-semibold text-sage-800">
              {t('liftSaved')}
            </p>
          )}
          <p className="text-xs text-slate-500">{t('liftDoneToday', { count: today.done.length })}</p>
        </div>
      </section>

      <section className="card" aria-labelledby="lift-habits-title">
        <h2 id="lift-habits-title" className="text-xl font-bold text-calm-900">
          {t('liftHabitsTitle')}
        </h2>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
          <li>{t('liftHabit1')}</li>
          <li>{t('liftHabit2')}</li>
          <li>{t('liftHabit3')}</li>
        </ul>
        <p className="mt-3 text-xs leading-relaxed text-slate-500">{t('liftNote')}</p>
      </section>
    </div>
  );
}
