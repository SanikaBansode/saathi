import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { JournalEntry, Mood } from '../api/types';
import { ErrorNotice, LoadingBlock, PageHeading } from '../components/Feedback';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

function moodKey(mood: Mood): TranslationKey {
  return `mood_${mood}` as TranslationKey;
}

function moodChip(mood: Mood): string {
  switch (mood) {
    case 'happy':
      return 'bg-sage-100 text-sage-800';
    case 'calm':
      return 'bg-calm-100 text-calm-800';
    case 'neutral':
      return 'bg-lavender-100 text-lavender-800';
    case 'low':
      return 'bg-amber-100 text-amber-900';
    default:
      return 'bg-rose-100 text-rose-900';
  }
}

function formatDate(value: string): string {
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString(undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' });
}

export default function Journal() {
  const { t } = useI18n();
  const [entries, setEntries] = useState<JournalEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setEntries(await api.journalEntries());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('journalLoadFailed'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  const onDelete = async (id: number) => {
    if (!window.confirm(t('journalDeleteConfirm'))) return;
    setDeleteError(null);
    try {
      await api.deleteJournalEntry(id);
      setEntries((prev) => prev.filter((entry) => entry.id !== id));
    } catch (err) {
      setDeleteError(err instanceof ApiError ? err.message : t('journalDeleteFailed'));
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('journalTitle')} subtitle={t('journalSubtitle')} />
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <Link to="/journal/new" className="btn-primary">
          {t('journalNew')}
        </Link>
        <p className="rounded-2xl bg-lavender-50 px-4 py-2 text-xs font-medium text-lavender-900">
          🔒 {t('journalPrivacy')}
        </p>
      </div>

      {loading && <LoadingBlock label={t('loading')} />}
      {error && <ErrorNotice message={error} onRetry={() => void load()} retryLabel={t('tryAgain')} />}
      {deleteError && <ErrorNotice message={deleteError} />}

      {!loading && !error && entries.length === 0 && (
        <section className="card text-center">
          <span aria-hidden="true" className="text-4xl">
            📔
          </span>
          <p className="mt-2 text-base text-slate-600">{t('journalEmpty')}</p>
          <Link to="/journal/new" className="btn-primary mt-4">
            {t('journalEmptyCta')}
          </Link>
        </section>
      )}

      <ul className="space-y-4">
        {entries.map((entry) => (
          <li key={entry.id} className="card">
            <article aria-label={formatDate(entry.created_at)}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <span className={`chip ${moodChip(entry.mood)}`}>{t(moodKey(entry.mood))}</span>
                  <p className="mt-1 text-xs text-slate-500">{formatDate(entry.created_at)}</p>
                </div>
                <button
                  type="button"
                  onClick={() => void onDelete(entry.id)}
                  className="btn-ghost min-h-[44px] text-rose-700 hover:bg-rose-50"
                  aria-label={`${t('journalDelete')} – ${formatDate(entry.created_at)}`}
                >
                  {t('journalDelete')}
                </button>
              </div>
              <p className="mt-3 whitespace-pre-wrap text-base leading-relaxed text-slate-800">{entry.text}</p>
            </article>
          </li>
        ))}
      </ul>
    </div>
  );
}
