import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { ApiError, api } from '../api/client';
import type { GratitudeCreateResponse, GratitudeNote, SafetyPayload } from '../api/types';
import CrisisScreen from '../components/CrisisScreen';
import { ErrorNotice, PageHeading } from '../components/Feedback';
import SafetyBanner from '../components/SafetyBanner';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

const PHASE_KEYS: TranslationKey[] = ['breatheIn', 'breatheHold', 'breatheOut', 'breatheRest'];
const TIMER_SECONDS = 120;

function formatTime(totalSeconds: number): string {
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${String(seconds).padStart(2, '0')}`;
}

export default function Calm() {
  const { t } = useI18n();

  // Affirmation
  const [affirmation, setAffirmation] = useState('');
  const [affError, setAffError] = useState<string | null>(null);
  const loadAffirmation = useCallback(async () => {
    setAffError(null);
    try {
      const data = await api.affirmation();
      setAffirmation(data.affirmation);
    } catch (err) {
      setAffError(err instanceof ApiError ? err.message : t('calmAffirmationFailed'));
    }
  }, [t]);
  useEffect(() => {
    void loadAffirmation();
  }, [loadAffirmation]);

  // Box breathing: 4 seconds in, hold, out, rest -> 16 second cycle
  const [breathing, setBreathing] = useState(false);
  const [breathTick, setBreathTick] = useState(0);
  useEffect(() => {
    if (!breathing) return;
    const id = window.setInterval(() => setBreathTick((value) => value + 1), 1000);
    return () => window.clearInterval(id);
  }, [breathing]);
  const phaseIndex = Math.floor((breathTick % 16) / 4);
  const phaseSecondsLeft = 4 - (breathTick % 4);
  const roundsDone = Math.floor(breathTick / 16);

  // Relaxation timer
  const [timerRunning, setTimerRunning] = useState(false);
  const [remaining, setRemaining] = useState(TIMER_SECONDS);
  const [timerDone, setTimerDone] = useState(false);
  useEffect(() => {
    if (!timerRunning) return;
    const id = window.setInterval(() => {
      setRemaining((value) => Math.max(0, value - 1));
    }, 1000);
    return () => window.clearInterval(id);
  }, [timerRunning]);
  useEffect(() => {
    if (remaining === 0 && timerRunning) {
      setTimerRunning(false);
      setTimerDone(true);
    }
  }, [remaining, timerRunning]);

  // Gratitude
  const [gratitudeItems, setGratitudeItems] = useState<string[]>(['', '', '']);
  const [savedNote, setSavedNote] = useState<GratitudeNote | null>(null);
  const [gratitudeResult, setGratitudeResult] = useState<GratitudeCreateResponse | null>(null);
  const [gratitudeBusy, setGratitudeBusy] = useState(false);
  const [gratitudeError, setGratitudeError] = useState<string | null>(null);
  const [gratitudeLoadError, setGratitudeLoadError] = useState<string | null>(null);
  const [crisis, setCrisis] = useState<SafetyPayload | null>(null);

  const loadGratitude = useCallback(async () => {
    setGratitudeLoadError(null);
    try {
      const data = await api.todayGratitude();
      setSavedNote(data.note);
    } catch (err) {
      setGratitudeLoadError(err instanceof ApiError ? err.message : t('calmTodayFailed'));
    }
  }, [t]);
  useEffect(() => {
    void loadGratitude();
  }, [loadGratitude]);

  const onSaveGratitude = async (event: FormEvent) => {
    event.preventDefault();
    setGratitudeError(null);
    const cleaned = gratitudeItems.map((item) => item.trim()).filter(Boolean);
    if (cleaned.length === 0) {
      setGratitudeError(t('gratitudeAtLeastOne'));
      return;
    }
    setGratitudeBusy(true);
    try {
      const response = await api.saveGratitude(cleaned);
      if (response.blocked && response.safety.payload) {
        setCrisis(response.safety.payload);
        return;
      }
      setGratitudeResult(response);
      setSavedNote(response.note);
      setGratitudeItems(['', '', '']);
    } catch (err) {
      setGratitudeError(err instanceof ApiError ? err.message : t('gratitudeSaveFailed'));
    } finally {
      setGratitudeBusy(false);
    }
  };

  const onCrisisContinue = () => {
    setCrisis(null);
    setGratitudeItems(['', '', '']);
  };

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('calmTitle')} subtitle={t('calmSubtitle')} />

      {crisis && <CrisisScreen payload={crisis} onContinue={onCrisisContinue} />}

      <section className="card animate-fade-up text-center" aria-labelledby="affirmation-title">
        <h2 id="affirmation-title" className="text-sm font-bold uppercase tracking-wide text-lavender-700">
          {t('calmAffirmationTitle')}
        </h2>
        {affError && <div className="mt-3"><ErrorNotice message={affError} /></div>}
        <p className="mt-3 text-xl font-semibold leading-relaxed text-calm-900" aria-live="polite">
          “{affirmation || '...'}”
        </p>
        <button type="button" className="btn-lavender mt-4 text-sm" onClick={() => void loadAffirmation()}>
          {t('calmNewAffirmation')}
        </button>
      </section>

      <section className="card" aria-labelledby="breathing-title">
        <h2 id="breathing-title" className="text-xl font-bold text-calm-900">
          {t('calmBreathingTitle')}
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">{t('calmBreathingText')}</p>
        <div className="mt-5 flex flex-col items-center gap-3">
          <div
            aria-hidden="true"
            className={`grid h-40 w-40 place-items-center rounded-full bg-gradient-to-br from-calm-200 to-lavender-200 ${
              breathing ? 'breathing-circle' : ''
            }`}
          >
            <span className="text-center text-base font-bold text-calm-900" aria-live="polite">
              {breathing ? t(PHASE_KEYS[phaseIndex]) : t('calmBreathingTitle')}
            </span>
          </div>
          <p className="text-sm font-medium text-calm-800" aria-live="polite">
            {breathing ? `${t(PHASE_KEYS[phaseIndex])} · ${phaseSecondsLeft}` : `${t('breathingRounds', { count: roundsDone })}`}
          </p>
          <p className="text-xs text-slate-500">{t('breathingRounds', { count: roundsDone })}</p>
          <div className="flex flex-wrap justify-center gap-2">
            <button
              type="button"
              className={breathing ? 'btn-secondary' : 'btn-primary'}
              onClick={() => setBreathing((value) => !value)}
            >
              {breathing ? t('breathingPause') : t('breathingStart')}
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => {
                setBreathing(false);
                setBreathTick(0);
              }}
            >
              {t('breathingReset')}
            </button>
          </div>
        </div>
      </section>

      <section className="card" aria-labelledby="relaxation-title">
        <h2 id="relaxation-title" className="text-xl font-bold text-calm-900">
          {t('calmRelaxationTitle')}
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">{t('calmRelaxationText')}</p>
        <div className="mt-4 flex flex-col items-center gap-3">
          <p className="text-5xl font-extrabold tabular-nums text-calm-800" aria-live="polite">
            <span className="sr-only">{t('timerSecondsLabel', { time: formatTime(remaining) })}</span>
            <span aria-hidden="true">{formatTime(remaining)}</span>
          </p>
          {timerDone && (
            <p role="status" className="rounded-2xl bg-sage-50 px-4 py-2 text-center text-sm font-semibold text-sage-800">
              {t('timerDone')}
            </p>
          )}
          <div className="flex flex-wrap justify-center gap-2">
            <button
              type="button"
              className={timerRunning ? 'btn-secondary' : 'btn-sage'}
              disabled={remaining === 0}
              onClick={() => {
                setTimerDone(false);
                setTimerRunning((value) => !value);
              }}
            >
              {timerRunning ? t('timerPause') : t('timerStart')}
            </button>
            <button
              type="button"
              className="btn-secondary"
              onClick={() => {
                setTimerRunning(false);
                setRemaining(TIMER_SECONDS);
                setTimerDone(false);
              }}
            >
              {t('timerReset')}
            </button>
          </div>
        </div>
      </section>

      <section className="card" aria-labelledby="gratitude-title">
        <h2 id="gratitude-title" className="text-xl font-bold text-calm-900">
          {t('calmGratitudeTitle')}
        </h2>
        <p className="mt-1 text-sm leading-relaxed text-slate-600">{t('calmGratitudeText')}</p>

        {savedNote && savedNote.items.length > 0 && (
          <div className="mt-4 rounded-2xl bg-sage-50 p-4">
            <p className="text-xs font-bold uppercase tracking-wide text-sage-800">{t('gratitudeToday')}</p>
            <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-sage-950">
              {savedNote.items.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
        )}

        {gratitudeResult && gratitudeResult.note && (
          <div className="mt-4 space-y-3" aria-live="polite">
            <p className="text-sm font-semibold text-sage-800">
              {gratitudeResult.safety.level === 'DISTRESS' ? t('gratitudeSavedSupport') : t('gratitudeSaved')}
            </p>
            {gratitudeResult.safety.level === 'DISTRESS' && <SafetyBanner safety={gratitudeResult.safety} />}
          </div>
        )}

        <form className="mt-4 space-y-3" onSubmit={onSaveGratitude}>
          {gratitudeLoadError && <ErrorNotice message={gratitudeLoadError} />}
          {gratitudeError && <ErrorNotice message={gratitudeError} />}
          {[0, 1, 2].map((index) => (
            <div key={index}>
              <label htmlFor={`gratitude-${index}`} className="label">
                {t(index === 0 ? 'gratitude1' : index === 1 ? 'gratitude2' : 'gratitude3')}
              </label>
              <input
                id={`gratitude-${index}`}
                className="input"
                maxLength={200}
                value={gratitudeItems[index]}
                onChange={(event) =>
                  setGratitudeItems((prev) => prev.map((item, i) => (i === index ? event.target.value : item)))
                }
              />
            </div>
          ))}
          <button type="submit" className="btn-primary w-full" disabled={gratitudeBusy}>
            {gratitudeBusy ? t('saving') : t('gratitudeSave')}
          </button>
        </form>
      </section>
    </div>
  );
}
