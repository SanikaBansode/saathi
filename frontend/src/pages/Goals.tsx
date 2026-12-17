import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ApiError } from '../api/client';
import { ErrorNotice, PageHeading } from '../components/Feedback';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

const GOALS: { id: string; key: TranslationKey; emoji: string }[] = [
  { id: 'speaking', key: 'goalSpeaking', emoji: '🎤' },
  { id: 'family', key: 'goalFamily', emoji: '👪' },
  { id: 'social', key: 'goalSocial', emoji: '🤝' },
  { id: 'saying_no', key: 'goalSayingNo', emoji: '✋' },
  { id: 'exam_pressure', key: 'goalExamPressure', emoji: '📚' },
];

export default function Goals() {
  const { t } = useI18n();
  const { user, updateUser } = useAuth();
  const navigate = useNavigate();
  const [selected, setSelected] = useState<string[]>(user?.goals ?? []);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const toggle = (id: string) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]));
  };

  const onSave = async () => {
    setError(null);
    setBusy(true);
    try {
      await updateUser({ goals: selected });
      navigate('/home', { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('errorGeneric'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl">
      <PageHeading title={t('goalsTitle')} subtitle={t('goalsSubtitle')} />
      <div className="card space-y-4">
        {error && <ErrorNotice message={error} />}
        <fieldset>
          <legend className="sr-only">{t('goalsTitle')}</legend>
          <div className="grid gap-3 sm:grid-cols-2">
            {GOALS.map((goal) => {
              const active = selected.includes(goal.id);
              return (
                <label
                  key={goal.id}
                  className={`flex min-h-[64px] cursor-pointer items-center gap-3 rounded-2xl px-4 py-3 text-base font-semibold ring-1 transition ${
                    active
                      ? 'bg-sage-600 text-white ring-sage-600'
                      : 'bg-white text-slate-700 ring-calm-200 hover:bg-sage-50'
                  }`}
                >
                  <input
                    type="checkbox"
                    checked={active}
                    onChange={() => toggle(goal.id)}
                    className="sr-only"
                  />
                  <span aria-hidden="true" className="text-2xl">
                    {goal.emoji}
                  </span>
                  <span>{t(goal.key)}</span>
                  {active && <span aria-hidden="true" className="ml-auto">✓</span>}
                </label>
              );
            })}
          </div>
        </fieldset>
        <div className="flex flex-col gap-2 sm:flex-row">
          <button type="button" onClick={onSave} className="btn-primary flex-1" disabled={busy}>
            {busy ? t('saving') : t('goalsSave')}
          </button>
          <button type="button" onClick={() => navigate('/home', { replace: true })} className="btn-secondary">
            {t('goalsSkip')}
          </button>
        </div>
      </div>
    </div>
  );
}
