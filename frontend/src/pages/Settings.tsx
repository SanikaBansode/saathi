import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import { ErrorNotice, PageHeading } from '../components/Feedback';
import { LanguageSelect } from '../components/Layout';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

const GOALS: { id: string; key: TranslationKey }[] = [
  { id: 'speaking', key: 'goalSpeaking' },
  { id: 'family', key: 'goalFamily' },
  { id: 'social', key: 'goalSocial' },
  { id: 'saying_no', key: 'goalSayingNo' },
  { id: 'exam_pressure', key: 'goalExamPressure' },
];

export default function Settings() {
  const { t } = useI18n();
  const { user, updateUser, logout } = useAuth();
  const navigate = useNavigate();

  const [selectedGoals, setSelectedGoals] = useState<string[]>(user?.goals ?? []);
  const [goalsBusy, setGoalsBusy] = useState(false);
  const [goalsMessage, setGoalsMessage] = useState<string | null>(null);
  const [goalsError, setGoalsError] = useState<string | null>(null);

  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);

  const [pin, setPin] = useState('');
  const [deleteBusy, setDeleteBusy] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  if (!user) return null;

  const toggleGoal = (id: string) => {
    setSelectedGoals((prev) => (prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]));
  };

  const onSaveGoals = async () => {
    setGoalsError(null);
    setGoalsMessage(null);
    setGoalsBusy(true);
    try {
      await updateUser({ goals: selectedGoals });
      setGoalsMessage(t('settingsSaved'));
    } catch (err) {
      setGoalsError(err instanceof ApiError ? err.message : t('settingsSaveFailed'));
    } finally {
      setGoalsBusy(false);
    }
  };

  const onExport = async () => {
    setExportError(null);
    setExporting(true);
    try {
      const data = await api.exportData();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'mindcare-export.json';
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setExportError(err instanceof ApiError ? err.message : t('settingsExportFailed'));
    } finally {
      setExporting(false);
    }
  };

  const onDelete = async () => {
    setDeleteError(null);
    if (!/^\d{4,6}$/.test(pin)) {
      setDeleteError(t('settingsDeleteFailed'));
      return;
    }
    if (!window.confirm(t('settingsDeleteText'))) return;
    setDeleteBusy(true);
    try {
      await api.deleteMe(pin);
      logout();
      navigate('/', { replace: true });
    } catch (err) {
      setDeleteError(err instanceof ApiError ? err.message : t('settingsDeleteFailed'));
    } finally {
      setDeleteBusy(false);
    }
  };

  const onLogout = () => {
    logout();
    navigate('/', { replace: true });
  };

  const joined = new Date(user.created_at).toLocaleDateString();

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('settingsTitle')} />

      <section className="card" aria-labelledby="profile-title">
        <h2 id="profile-title" className="text-lg font-bold text-calm-900">
          {t('settingsProfileTitle')}
        </h2>
        <dl className="mt-3 space-y-2 text-sm">
          <div className="flex justify-between gap-3">
            <dt className="font-semibold text-slate-600">{t('settingsNickname')}</dt>
            <dd className="font-medium text-slate-900">{user.nickname}</dd>
          </div>
          <div className="flex justify-between gap-3">
            <dt className="font-semibold text-slate-600">{t('settingsJoined', { date: joined })}</dt>
            <dd />
          </div>
        </dl>
        <button type="button" onClick={onLogout} className="btn-secondary mt-4 w-full sm:w-auto">
          {t('logout')}
        </button>
      </section>

      <section className="card" aria-labelledby="language-title">
        <h2 id="language-title" className="text-lg font-bold text-calm-900">
          {t('settingsLanguageTitle')}
        </h2>
        <p className="mt-1 text-sm text-slate-600">{t('settingsLanguageHint')}</p>
        <div className="mt-3 max-w-xs">
          <LanguageSelect />
        </div>
      </section>

      <section className="card" aria-labelledby="goals-title">
        <h2 id="goals-title" className="text-lg font-bold text-calm-900">
          {t('settingsGoalsTitle')}
        </h2>
        <p className="mt-1 text-sm text-slate-600">{t('settingsGoalsHint')}</p>
        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          {GOALS.map((goal) => {
            const active = selectedGoals.includes(goal.id);
            return (
              <label
                key={goal.id}
                className={`flex min-h-[52px] cursor-pointer items-center gap-2 rounded-2xl px-4 py-2 text-sm font-semibold ring-1 transition ${
                  active ? 'bg-sage-600 text-white ring-sage-600' : 'bg-white text-slate-700 ring-calm-200 hover:bg-sage-50'
                }`}
              >
                <input type="checkbox" checked={active} onChange={() => toggleGoal(goal.id)} className="sr-only" />
                <span>{t(goal.key)}</span>
                {active && <span aria-hidden="true" className="ml-auto">✓</span>}
              </label>
            );
          })}
        </div>
        {goalsError && <div className="mt-3"><ErrorNotice message={goalsError} /></div>}
        {goalsMessage && (
          <p role="status" className="mt-3 text-sm font-semibold text-sage-700">
            {goalsMessage}
          </p>
        )}
        <button type="button" className="btn-primary mt-4" onClick={() => void onSaveGoals()} disabled={goalsBusy}>
          {goalsBusy ? t('saving') : t('settingsSave')}
        </button>
      </section>

      <section className="card" aria-labelledby="data-title">
        <h2 id="data-title" className="text-lg font-bold text-calm-900">
          {t('settingsDataTitle')}
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">{t('settingsDataText')}</p>
        {exportError && <div className="mt-3"><ErrorNotice message={exportError} /></div>}
        <button type="button" className="btn-secondary mt-3" onClick={() => void onExport()} disabled={exporting}>
          {exporting ? t('settingsExporting') : t('settingsExport')}
        </button>
      </section>

      <section className="card border border-rose-200" aria-labelledby="delete-title">
        <h2 id="delete-title" className="text-lg font-bold text-rose-800">
          {t('settingsDeleteTitle')}
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">{t('settingsDeleteText')}</p>
        {deleteError && <div className="mt-3"><ErrorNotice message={deleteError} /></div>}
        <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-end">
          <div className="sm:flex-1">
            <label htmlFor="delete-pin" className="label">
              {t('settingsDeletePin')}
            </label>
            <input
              id="delete-pin"
              type="password"
              inputMode="numeric"
              maxLength={6}
              className="input tracking-[0.4em]"
              value={pin}
              onChange={(event) => setPin(event.target.value.replace(/\D/g, ''))}
            />
          </div>
          <button type="button" className="btn-danger" onClick={() => void onDelete()} disabled={deleteBusy}>
            {deleteBusy ? t('loading') : t('settingsDeleteButton')}
          </button>
        </div>
      </section>

      <section className="card" aria-labelledby="about-title">
        <h2 id="about-title" className="text-lg font-bold text-calm-900">
          {t('settingsAboutTitle')}
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">{t('settingsAboutText')}</p>
      </section>
    </div>
  );
}
