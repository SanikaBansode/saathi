import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { QuizQuestion } from '../api/types';
import { ErrorNotice, LoadingBlock, PageHeading } from '../components/Feedback';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

const SCALE: TranslationKey[] = ['scale1', 'scale2', 'scale3', 'scale4', 'scale5'];

export default function Quiz() {
  const { t, lang } = useI18n();
  const navigate = useNavigate();
  const location = useLocation();
  const retake = new URLSearchParams(location.search).get('retake') === '1';

  const [questions, setQuestions] = useState<QuizQuestion[]>([]);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError(null);
    api
      .quizQuestions(lang)
      .then((data) => {
        if (active) setQuestions(data);
      })
      .catch((err) => {
        if (active) setLoadError(err instanceof ApiError ? err.message : t('quizLoadFailed'));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [lang, t]);

  const onSubmit = async () => {
    setSubmitError(null);
    if (questions.some((question) => !answers[question.id])) {
      setSubmitError(t('quizMissing'));
      return;
    }
    setBusy(true);
    try {
      await api.submitAssessment(answers);
      navigate(retake ? '/home' : '/goals', { replace: true });
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : t('errorGeneric'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl">
      <PageHeading
        title={retake ? t('quizRetakeTitle') : t('quizTitle')}
        subtitle={retake ? t('quizRetakeSubtitle') : t('quizSubtitle')}
      />
      {loading && <LoadingBlock label={t('loading')} />}
      {loadError && (
        <ErrorNotice
          message={loadError}
          onRetry={() => {
            setLoading(true);
            setLoadError(null);
            api
              .quizQuestions(lang)
              .then(setQuestions)
              .catch((err) => setLoadError(err instanceof ApiError ? err.message : t('quizLoadFailed')))
              .finally(() => setLoading(false));
          }}
          retryLabel={t('tryAgain')}
        />
      )}
      {!loading && !loadError && (
        <form
          className="space-y-4"
          onSubmit={(event) => {
            event.preventDefault();
            void onSubmit();
          }}
        >
          <p className="rounded-2xl bg-calm-100 px-4 py-3 text-sm font-medium text-calm-900">{t('quizScaleHint')}</p>
          {submitError && <ErrorNotice message={submitError} />}
          {questions.map((question, index) => (
            <fieldset key={question.id} className="card">
              <legend className="text-base font-semibold leading-snug text-slate-800">
                <span className="mr-2 inline-flex h-7 w-7 items-center justify-center rounded-full bg-calm-100 text-sm font-bold text-calm-800">
                  {index + 1}
                </span>
                {question.text}
              </legend>
              <div className="mt-4 grid grid-cols-5 gap-1.5 sm:gap-2" role="radiogroup" aria-label={question.text}>
                {[1, 2, 3, 4, 5].map((score) => {
                  const selected = answers[question.id] === score;
                  return (
                    <label
                      key={score}
                      className={`flex min-h-[64px] cursor-pointer flex-col items-center justify-center rounded-2xl px-1 py-2 text-center text-[11px] font-semibold leading-tight ring-1 transition sm:text-xs ${
                        selected
                          ? 'bg-calm-600 text-white ring-calm-600'
                          : 'bg-white text-slate-700 ring-calm-200 hover:bg-calm-50'
                      }`}
                    >
                      <input
                        type="radio"
                        name={question.id}
                        value={score}
                        checked={selected}
                        onChange={() => setAnswers((prev) => ({ ...prev, [question.id]: score }))}
                        className="sr-only"
                      />
                      <span className="text-lg font-bold">{score}</span>
                      <span>{t(SCALE[score - 1])}</span>
                      {selected && <span className="sr-only">(selected)</span>}
                    </label>
                  );
                })}
              </div>
            </fieldset>
          ))}
          <button type="submit" className="btn-primary w-full" disabled={busy}>
            {busy ? t('saving') : retake ? t('quizSubmitRetake') : t('quizSubmit')}
          </button>
        </form>
      )}
    </div>
  );
}
