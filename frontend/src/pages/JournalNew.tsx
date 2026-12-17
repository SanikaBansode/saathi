import { useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { JournalCreateResponse, Mood, SafetyPayload } from '../api/types';
import CrisisScreen from '../components/CrisisScreen';
import { ErrorNotice, PageHeading } from '../components/Feedback';
import { MoodPicker } from '../components/FormControls';
import SafetyBanner from '../components/SafetyBanner';
import { useI18n } from '../i18n';

export default function JournalNew() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [mood, setMood] = useState<Mood>('neutral');
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<JournalCreateResponse | null>(null);
  const [crisis, setCrisis] = useState<SafetyPayload | null>(null);

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!text.trim()) {
      setError(t('journalTextRequired'));
      return;
    }
    setBusy(true);
    try {
      const response = await api.createJournalEntry({ text: text.trim(), mood });
      if (response.blocked && response.safety.payload) {
        setCrisis(response.safety.payload);
        return;
      }
      setResult(response);
      setText('');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('errorGeneric'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('journalNew')} subtitle={t('journalSubtitle')} />

      {crisis && (
        <CrisisScreen payload={crisis} onContinue={() => navigate('/journal', { replace: true })} />
      )}

      {result && result.entry && (
        <section className="card space-y-4" aria-live="polite">
          <p className="text-base font-semibold text-sage-800">
            {result.safety.level === 'DISTRESS' ? t('journalSavedSupport') : t('journalSaved')}
          </p>
          {result.safety.level === 'DISTRESS' && <SafetyBanner safety={result.safety} />}
          <div className="flex flex-col gap-2 sm:flex-row">
            <Link to="/journal" className="btn-primary">
              {t('navJournal')}
            </Link>
            <button type="button" onClick={() => setResult(null)} className="btn-secondary">
              {t('journalNew')}
            </button>
          </div>
        </section>
      )}

      <form className="card space-y-5" onSubmit={onSubmit}>
        {error && <ErrorNotice message={error} />}
        <MoodPicker value={mood} onChange={setMood} disabled={busy} legend={t('journalMoodLabel')} />
        <div>
          <label htmlFor="journal-text" className="label text-base">
            {t('journalTextLabel')}
          </label>
          <textarea
            id="journal-text"
            className="input min-h-[180px]"
            maxLength={5000}
            placeholder={t('journalTextPlaceholder')}
            value={text}
            onChange={(event) => setText(event.target.value)}
            required
          />
          <p className="mt-1 text-xs text-slate-500">🔒 {t('journalPrivacy')}</p>
        </div>
        <button type="submit" className="btn-primary w-full" disabled={busy}>
          {busy ? t('saving') : t('journalSave')}
        </button>
      </form>
    </div>
  );
}
