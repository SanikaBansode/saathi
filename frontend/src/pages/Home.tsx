import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { Mood, ProgressSummary, TodayResponse } from '../api/types';
import { ErrorNotice, LoadingBlock } from '../components/Feedback';
import { MoodPicker } from '../components/FormControls';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

function moodKey(mood: Mood): TranslationKey {
  return `mood_${mood}` as TranslationKey;
}

const QUICK_LINKS: { to: string; icon: string; title: TranslationKey; text: TranslationKey; accent: string }[] = [
  { to: '/journal', icon: '📔', title: 'quickJournal', text: 'quickJournalText', accent: 'bg-lavender-50' },
  { to: '/roleplay', icon: '🎭', title: 'quickRoleplay', text: 'quickRoleplayText', accent: 'bg-calm-50' },
  { to: '/reframe', icon: '💭', title: 'quickReframe', text: 'quickReframeText', accent: 'bg-sage-50' },
  { to: '/calm', icon: '🌿', title: 'quickCalm', text: 'quickCalmText', accent: 'bg-sage-50' },
  { to: '/family', icon: '👨‍👩‍👧', title: 'quickFamily', text: 'quickFamilyText', accent: 'bg-lavender-50' },
  { to: '/lift', icon: '☀️', title: 'quickLift', text: 'quickLiftText', accent: 'bg-sage-50' },
  { to: '/games', icon: '🎮', title: 'quickGames', text: 'quickGamesText', accent: 'bg-calm-50' },
  { to: '/progress', icon: '📈', title: 'quickProgress', text: 'quickProgressText', accent: 'bg-calm-50' },
  { to: '/safety', icon: '🆘', title: 'quickSafety', text: 'quickSafetyText', accent: 'bg-rose-50' },
];

export default function Home() {
  const { t } = useI18n();
  const { user } = useAuth();
  const [summary, setSummary] = useState<ProgressSummary | null>(null);
  const [today, setToday] = useState<TodayResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [moodBusy, setMoodBusy] = useState(false);
  const [moodMessage, setMoodMessage] = useState<string | null>(null);
  const [moodError, setMoodError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [summaryData, todayData] = await Promise.all([api.progressSummary(), api.todayChallenge()]);
      setSummary(summaryData);
      setToday(todayData);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('homeLoadFailed'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  const onMood = async (mood: Mood) => {
    setMoodError(null);
    setMoodMessage(null);
    setMoodBusy(true);
    try {
      await api.setMood(mood);
      setSummary((prev) => (prev ? { ...prev, mood_today: mood } : prev));
      setMoodMessage(t('moodSaved'));
    } catch (err) {
      setMoodError(err instanceof ApiError ? err.message : t('moodSaveFailed'));
    } finally {
      setMoodBusy(false);
    }
  };

  if (loading && !summary) {
    return (
      <div className="space-y-4">
        <LoadingBlock label={t('loading')} />
      </div>
    );
  }

  if (error && !summary) {
    return <ErrorNotice message={error} onRetry={() => void load()} retryLabel={t('tryAgain')} />;
  }

  if (!summary) return null;

  const name = user?.nickname ?? summary.nickname;
  const completedToday = today?.challenge?.status === 'completed';
  const noChallenge = today !== null && today.challenge === null;
  const streakDays =
    summary.streak.current === 0
      ? t('streakZero')
      : summary.streak.current === 1
        ? t('streakOneDay')
        : t('streakDays', { count: summary.streak.current });

  return (
    <div className="space-y-5">
      <header>
        <h1 className="text-2xl font-bold tracking-tight text-calm-900 sm:text-3xl">
          {t('greeting', { name })}
        </h1>
        <p className="mt-1 text-base text-slate-600">{t('homeSubGreeting')}</p>
      </header>

      {summary.quiz_due && (
        <section className="card border-2 border-lavender-200 bg-lavender-50" aria-labelledby="quiz-due-title">
          <h2 id="quiz-due-title" className="text-lg font-bold text-lavender-900">
            {t('quizDueTitle')}
          </h2>
          <p className="mt-1 text-sm text-lavender-900">{t('quizDueText')}</p>
          <Link to="/quiz?retake=1" className="btn-lavender mt-3">
            {t('retakeQuiz')}
          </Link>
        </section>
      )}

      <section aria-label={t('todayCta')} className="grid gap-4 sm:grid-cols-3">
        <div className="card flex items-center gap-3">
          <span aria-hidden="true" className="text-3xl">
            🔥
          </span>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('streakTitle')}</p>
            <p className="text-2xl font-bold text-calm-900">{streakDays}</p>
            <p className="text-xs text-slate-500">{t('longestStreak', { count: summary.streak.longest })}</p>
          </div>
        </div>
        <div className="card flex items-center gap-3">
          <span aria-hidden="true" className="text-3xl">
            ⭐
          </span>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('pointsTitle')}</p>
            <p className="text-2xl font-bold text-calm-900">{summary.total_points}</p>
            <p className="text-xs text-slate-500">{t('freezeNote')}</p>
          </div>
        </div>
        <div className="card flex items-center gap-3">
          <span aria-hidden="true" className="text-3xl">
            🪜
          </span>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('levelTitle')}</p>
            <p className="text-2xl font-bold text-calm-900">
              {summary.current_level} <span className="text-base font-medium text-slate-500">/ 5</span>
            </p>
            <p className="text-xs text-slate-500">
              {summary.challenges_completed} / {summary.total_challenges} {t('progressCompleted')}
            </p>
          </div>
        </div>
      </section>

      <section className="card bg-gradient-to-br from-white via-calm-50 to-sage-50" aria-labelledby="today-title">
        <h2 id="today-title" className="text-lg font-bold text-calm-900">
          {t('todayCta')}
        </h2>
        {!today && <p className="mt-2 text-sm text-slate-600">{t('offlineTip')}</p>}
        {today && noChallenge && <p className="mt-2 text-base text-slate-700">{t('allDone')}</p>}
        {today && today.challenge && completedToday && (
          <div className="mt-2 space-y-3">
            <p className="text-base font-medium text-sage-800">{t('todayDone')}</p>
            <Link to="/challenge" className="btn-secondary">
              {t('viewToday')}
            </Link>
          </div>
        )}
        {today && today.challenge && !completedToday && (
          <div className="mt-3 space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-calm-700">
              {t('dayLabel', { day: today.challenge.challenge.day })} ·{' '}
              {t('levelLabel', { level: today.challenge.challenge.level })} · {today.challenge.challenge.points}{' '}
              {t('points')}
            </p>
            <h3 className="text-xl font-bold text-calm-900">{today.challenge.challenge.title}</h3>
            <p className="text-base leading-relaxed text-slate-600">{today.challenge.challenge.description}</p>
            <Link to="/challenge" className="btn-primary">
              {t('viewToday')}
            </Link>
          </div>
        )}
      </section>

      <section className="card" aria-labelledby="mood-title">
        <h2 id="mood-title" className="mb-3 text-lg font-bold text-calm-900">
          {t('moodTitle')}
        </h2>
        <MoodPicker
          value={summary.mood_today}
          onChange={(mood) => void onMood(mood)}
          disabled={moodBusy}
          legend={t('moodTitle')}
        />
        {moodMessage && (
          <p role="status" className="mt-3 text-sm font-medium text-sage-700">
            {moodMessage}
          </p>
        )}
        {moodError && <div className="mt-3">{<ErrorNotice message={moodError} />}</div>}
        {summary.mood_today && (
          <p className="mt-2 text-xs text-slate-500">
            {t('progressMoodToday')}: {t(moodKey(summary.mood_today))}
          </p>
        )}
      </section>

      <section aria-labelledby="quick-title">
        <h2 id="quick-title" className="mb-3 text-lg font-bold text-calm-900">
          {t('quickTitle')}
        </h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {QUICK_LINKS.map((link) => (
            <Link
              key={link.to}
              to={link.to}
              className={`card flex min-h-[92px] items-center gap-3 transition hover:-translate-y-0.5 hover:shadow-lg motion-reduce:hover:translate-y-0 ${link.accent}`}
            >
              <span aria-hidden="true" className="text-3xl">
                {link.icon}
              </span>
              <span>
                <span className="block text-base font-bold text-calm-900">{t(link.title)}</span>
                <span className="block text-sm text-slate-600">{t(link.text)}</span>
              </span>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
