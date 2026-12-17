import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { Challenge, CompleteResponse, TodayResponse, UserChallenge } from '../api/types';
import { ErrorNotice, LoadingBlock, PageHeading } from '../components/Feedback';
import { FearSlider } from '../components/FormControls';
import { useI18n } from '../i18n';

function statusLabelKey(status: UserChallenge['status']) {
  switch (status) {
    case 'completed':
      return 'statusCompleted' as const;
    case 'skipped':
      return 'statusSkipped' as const;
    case 'active':
      return 'statusActive' as const;
    default:
      return 'statusAssigned' as const;
  }
}

function statusChipClass(status: UserChallenge['status']): string {
  switch (status) {
    case 'completed':
      return 'bg-sage-100 text-sage-800';
    case 'skipped':
      return 'bg-slate-100 text-slate-600';
    case 'active':
      return 'bg-calm-100 text-calm-800';
    default:
      return 'bg-lavender-100 text-lavender-800';
  }
}

export default function ChallengePage() {
  const { t } = useI18n();
  const [today, setToday] = useState<TodayResponse | null>(null);
  const [challenge, setChallenge] = useState<UserChallenge | null>(null);
  const [easierSuggestion, setEasierSuggestion] = useState<Challenge | null>(null);
  const [history, setHistory] = useState<UserChallenge[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [fearBefore, setFearBefore] = useState(5);
  const [fearAfter, setFearAfter] = useState(5);
  const [note, setNote] = useState('');
  const [completedResult, setCompletedResult] = useState<CompleteResponse | null>(null);
  const [skipDismissed, setSkipDismissed] = useState(false);

  const refreshHistory = useCallback(async () => {
    try {
      setHistory(await api.challengeHistory());
    } catch {
      // History is secondary. Keep the current list if it fails.
    }
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    setActionError(null);
    try {
      const [todayData, historyData] = await Promise.all([api.todayChallenge(), api.challengeHistory()]);
      setToday(todayData);
      setChallenge(todayData.challenge);
      setEasierSuggestion(todayData.easier_suggestion);
      setHistory(historyData);
      setCompletedResult(null);
      setSkipDismissed(false);
      setFearBefore(5);
      setFearAfter(5);
      setNote('');
    } catch (err) {
      setLoadError(err instanceof ApiError ? err.message : t('challengeTodayFailed'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  const onStart = async (challengeId: number, useEasier = false) => {
    setActionError(null);
    setBusy(true);
    try {
      const result = await api.startChallenge(challengeId, fearBefore, useEasier);
      setChallenge(result.challenge);
      setEasierSuggestion(result.easier_suggestion);
      setFearAfter(5);
      setNote('');
      void refreshHistory();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : t('challengeStartFailed'));
    } finally {
      setBusy(false);
    }
  };

  const onComplete = async () => {
    if (!challenge) return;
    setActionError(null);
    setBusy(true);
    try {
      const result = await api.completeChallenge(challenge.challenge_id, fearAfter, note.trim() || undefined);
      setChallenge(result.challenge);
      setCompletedResult(result);
      setEasierSuggestion(null);
      void refreshHistory();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : t('challengeCompleteFailed'));
    } finally {
      setBusy(false);
    }
  };

  const onAcceptSkip = async () => {
    setActionError(null);
    setBusy(true);
    try {
      const result = await api.todayChallenge(true);
      setToday(result);
      setChallenge(result.challenge);
      setEasierSuggestion(result.easier_suggestion);
      setFearBefore(5);
      setFearAfter(5);
      void refreshHistory();
    } catch (err) {
      setActionError(err instanceof ApiError ? err.message : t('challengeTodayFailed'));
    } finally {
      setBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto max-w-2xl space-y-4">
        <PageHeading title={t('challengeTitle')} subtitle={t('challengeSubtitle')} />
        <LoadingBlock label={t('challengeLoading')} />
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="mx-auto max-w-2xl space-y-4">
        <PageHeading title={t('challengeTitle')} subtitle={t('challengeSubtitle')} />
        <ErrorNotice message={loadError} onRetry={() => void load()} retryLabel={t('tryAgain')} />
      </div>
    );
  }

  const status = challenge?.status;
  const showSkipOffer = Boolean(today?.skip_offer && today.skip_suggestion && status === 'assigned' && !skipDismissed);

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('challengeTitle')} subtitle={t('challengeSubtitle')} />
      {actionError && <ErrorNotice message={actionError} />}

      {!challenge && (
        <section className="card text-center" aria-labelledby="all-done-title">
          <span aria-hidden="true" className="text-4xl">
            🎉
          </span>
          <h2 id="all-done-title" className="mt-2 text-xl font-bold text-calm-900">
            {t('allDoneTitle')}
          </h2>
          <p className="mt-2 text-base text-slate-600">{t('allDoneText')}</p>
          <Link to="/home" className="btn-primary mt-4">
            {t('backHome')}
          </Link>
        </section>
      )}

      {challenge && status === 'completed' && (
        <section className="card border-2 border-sage-200 bg-sage-50 text-center" aria-labelledby="completed-title" data-testid="challenge-completed">
          <span aria-hidden="true" className="text-4xl">
            🌟
          </span>
          <h2 id="completed-title" className="mt-2 text-2xl font-bold text-sage-900">
            {t('completedTitle')}
          </h2>
          <p className="mt-2 text-base text-sage-900">
            {challenge.fear_before !== null && challenge.fear_after !== null
              ? challenge.fear_after < challenge.fear_before
                ? t('completedFearDrop', { before: challenge.fear_before, after: challenge.fear_after })
                : t('completedFearSame')
              : t('nextTomorrow')}
          </p>
          {completedResult && (
            <div className="mt-4 space-y-1">
              <p className="text-2xl font-extrabold text-sage-800">{t('pointsEarned', { points: completedResult.points_awarded })}</p>
              {completedResult.points_awarded > challenge.challenge.points && (
                <p className="text-sm text-sage-800">{t('bonusEarned')}</p>
              )}
              <p className="text-base font-semibold text-sage-900">
                {t('totalPoints', { points: completedResult.total_points })}
              </p>
              <p className="text-sm text-sage-800">
                {t('streakNow', { days: t('streakDays', { count: completedResult.streak.current }) })}
              </p>
            </div>
          )}
          <p className="mt-3 text-sm text-sage-800">{t('nextTomorrow')}</p>
          <div className="mt-4 flex flex-col justify-center gap-2 sm:flex-row">
            <Link to="/home" className="btn-primary">
              {t('backHome')}
            </Link>
            <Link to="/progress" className="btn-secondary">
              {t('navProgress')}
            </Link>
          </div>
        </section>
      )}

      {challenge && (status === 'assigned' || status === 'active') && (
        <section className="card animate-fade-up" aria-labelledby="today-challenge-title" data-testid="today-challenge">
          <p className="text-xs font-semibold uppercase tracking-wide text-calm-700">
            {t('dayLabel', { day: challenge.challenge.day })} · {t('levelLabel', { level: challenge.challenge.level })} ·{' '}
            {challenge.challenge.points} {t('points')}
          </p>
          <h2 id="today-challenge-title" className="mt-1 text-2xl font-bold leading-snug text-calm-900">
            {challenge.challenge.title}
          </h2>
          <p className="mt-2 text-base leading-relaxed text-slate-700">{challenge.challenge.description}</p>

          {status === 'assigned' && (
            <div className="mt-5 space-y-5">
              {showSkipOffer && today?.skip_suggestion && (
                <div className="rounded-2xl border border-lavender-200 bg-lavender-50 p-4">
                  <h3 className="text-base font-bold text-lavender-900">{t('skipOfferTitle')}</h3>
                  <p className="mt-1 text-sm text-lavender-900">{t('skipOfferText')}</p>
                  <p className="mt-2 text-sm font-semibold text-lavender-900">
                    {t('dayLabel', { day: today.skip_suggestion.day })}: {today.skip_suggestion.title}
                  </p>
                  <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                    <button type="button" onClick={() => void onAcceptSkip()} className="btn-lavender text-sm" disabled={busy}>
                      {t('skipAccept', { day: today.skip_suggestion.day })}
                    </button>
                    <button type="button" onClick={() => setSkipDismissed(true)} className="btn-secondary text-sm">
                      {t('skipDecline')}
                    </button>
                  </div>
                </div>
              )}
              <FearSlider
                id="fear-before"
                label={t('fearBeforeLabel')}
                value={fearBefore}
                onChange={setFearBefore}
                lowLabel={t('fearScaleLow')}
                highLabel={t('fearScaleHigh')}
              />
              <button
                type="button"
                onClick={() => void onStart(challenge.challenge_id)}
                className="btn-primary w-full"
                disabled={busy}
              >
                {t('challengeStart')}
              </button>
            </div>
          )}

          {status === 'active' && (
            <div className="mt-5 space-y-5">
              <div className="rounded-2xl bg-calm-50 p-4">
                <h3 className="text-base font-bold text-calm-900">{t('challengeActiveTitle')}</h3>
                <p className="mt-1 text-sm text-calm-800">{t('challengeActiveText')}</p>
                {challenge.fear_before !== null && (
                  <p className="mt-2 text-sm font-medium text-calm-800">
                    {t('fearBeforeRecorded', { value: challenge.fear_before })}
                  </p>
                )}
              </div>

              {easierSuggestion && easierSuggestion.id !== challenge.challenge_id && (
                <div className="rounded-2xl border border-sage-200 bg-sage-50 p-4">
                  <h3 className="text-base font-bold text-sage-900">{t('easierTitle')}</h3>
                  <p className="mt-1 text-sm text-sage-900">{t('easierText')}</p>
                  <p className="mt-2 text-sm font-semibold text-sage-900">
                    {t('easierName', { title: easierSuggestion.title })}
                  </p>
                  <button
                    type="button"
                    onClick={() => void onStart(challenge.challenge_id, true)}
                    className="btn-sage mt-3 text-sm"
                    disabled={busy}
                  >
                    {t('easierSwitch')}
                  </button>
                </div>
              )}

              <FearSlider
                id="fear-after"
                label={t('fearAfterLabel')}
                value={fearAfter}
                onChange={setFearAfter}
                lowLabel={t('fearScaleLow')}
                highLabel={t('fearScaleHigh')}
              />
              <div>
                <label htmlFor="challenge-note" className="label">
                  {t('challengeNoteLabel')}
                </label>
                <textarea
                  id="challenge-note"
                  className="input min-h-[88px]"
                  maxLength={500}
                  placeholder={t('challengeNotePlaceholder')}
                  value={note}
                  onChange={(event) => setNote(event.target.value)}
                />
              </div>
              <button
                type="button"
                onClick={() => void onComplete()}
                className="btn-sage w-full"
                disabled={busy}
              >
                {t('challengeComplete')}
              </button>
            </div>
          )}
        </section>
      )}

      {status === 'completed' && challenge && !completedResult && (
        <section className="card text-center">
          <Link to="/home" className="btn-primary">
            {t('backHome')}
          </Link>
        </section>
      )}

      <section className="card" aria-labelledby="history-title">
        <h2 id="history-title" className="mb-3 text-lg font-bold text-calm-900">
          {t('historyTitle')}
        </h2>
        {history.length === 0 ? (
          <p className="text-sm text-slate-600">{t('historyEmpty')}</p>
        ) : (
          <ul className="space-y-3">
            {history.slice(0, 12).map((item) => (
              <li key={item.id} className="rounded-2xl bg-calm-50 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-calm-700">
                    {t('dayLabel', { day: item.challenge.day })} · {item.assigned_date}
                  </span>
                  <span className={`chip ${statusChipClass(item.status)}`}>{t(statusLabelKey(item.status))}</span>
                </div>
                <p className="mt-1 text-sm font-semibold text-slate-800">{item.challenge.title}</p>
                {(item.fear_before !== null || item.fear_after !== null) && (
                  <p className="mt-1 text-xs text-slate-600">
                    {item.fear_before !== null && t('fearBeforeShort', { value: item.fear_before })}
                    {item.fear_before !== null && item.fear_after !== null && ' · '}
                    {item.fear_after !== null && t('fearAfterShort', { value: item.fear_after })}
                  </p>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
