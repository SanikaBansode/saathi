import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { ApiError, api } from '../api/client';
import type { ReframeCreateResponse, ReframeListResponse, SafetyPayload } from '../api/types';
import CrisisScreen from '../components/CrisisScreen';
import { ErrorNotice, LoadingBlock, PageHeading } from '../components/Feedback';
import SafetyBanner from '../components/SafetyBanner';
import { useI18n } from '../i18n';

export default function Reframe() {
  const { t } = useI18n();
  const [negative, setNegative] = useState('');
  const [evidence, setEvidence] = useState('');
  const [balanced, setBalanced] = useState('');
  const [suggestion, setSuggestion] = useState<string | null>(null);
  const [suggesting, setSuggesting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ReframeCreateResponse | null>(null);
  const [crisis, setCrisis] = useState<SafetyPayload | null>(null);
  const [list, setList] = useState<ReframeListResponse | null>(null);
  const [listLoading, setListLoading] = useState(true);
  const [listError, setListError] = useState<string | null>(null);

  const loadList = useCallback(async () => {
    setListLoading(true);
    setListError(null);
    try {
      setList(await api.reframes());
    } catch (err) {
      setListError(err instanceof ApiError ? err.message : t('reframeLoadFailed'));
    } finally {
      setListLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void loadList();
  }, [loadList]);

  const onSuggest = async () => {
    setError(null);
    if (!negative.trim()) {
      setError(t('reframeStep1'));
      return;
    }
    setSuggesting(true);
    try {
      const response = await api.suggestReframe(negative.trim());
      if (response.blocked && response.safety.payload) {
        setCrisis(response.safety.payload);
        return;
      }
      setSuggestion(response.suggested_thought);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('reframeSuggestFailed'));
    } finally {
      setSuggesting(false);
    }
  };

  const onSave = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!negative.trim() || !evidence.trim() || !balanced.trim()) {
      setError(t('reframeMissing'));
      return;
    }
    setSaving(true);
    try {
      const response = await api.createReframe({
        negative_thought: negative.trim(),
        evidence: evidence.trim(),
        balanced: balanced.trim(),
      });
      if (response.blocked && response.safety.payload) {
        setCrisis(response.safety.payload);
        return;
      }
      setResult(response);
      setNegative('');
      setEvidence('');
      setBalanced('');
      setSuggestion(null);
      void loadList();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('errorGeneric'));
    } finally {
      setSaving(false);
    }
  };

  const onCrisisContinue = () => {
    setCrisis(null);
    setNegative('');
    setEvidence('');
    setBalanced('');
    setSuggestion(null);
  };

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <PageHeading title={t('reframeTitle')} subtitle={t('reframeSubtitle')} />

      {crisis && <CrisisScreen payload={crisis} onContinue={onCrisisContinue} />}

      {result && result.reframe && (
        <section className="card space-y-4" aria-live="polite">
          <p className="text-base font-semibold text-sage-800">
            {result.safety.level === 'DISTRESS' ? t('reframeSavedSupport') : t('reframeSaved')}
          </p>
          {result.safety.level === 'DISTRESS' && <SafetyBanner safety={result.safety} />}
        </section>
      )}

      <form className="card space-y-5" onSubmit={onSave}>
        {error && <ErrorNotice message={error} />}

        <div>
          <label htmlFor="reframe-negative" className="label text-base">
            {t('reframeStep1')}
          </label>
          <textarea
            id="reframe-negative"
            className="input min-h-[80px]"
            maxLength={1000}
            placeholder={t('reframeStep1Placeholder')}
            value={negative}
            onChange={(event) => setNegative(event.target.value)}
          />
          <button
            type="button"
            className="btn-lavender mt-2 text-sm"
            onClick={() => void onSuggest()}
            disabled={suggesting}
          >
            {suggesting ? t('reframeSuggesting') : t('reframeSuggest')}
          </button>
          {suggestion && (
            <div className="mt-3 rounded-2xl border border-lavender-200 bg-lavender-50 p-4">
              <p className="text-xs font-bold uppercase tracking-wide text-lavender-800">{t('reframeSuggestionTitle')}</p>
              <p className="mt-1 text-base text-lavender-950">{suggestion}</p>
              <button type="button" className="btn-secondary mt-3 text-sm" onClick={() => setBalanced(suggestion)}>
                {t('reframeUseSuggestion')}
              </button>
            </div>
          )}
        </div>

        <div>
          <label htmlFor="reframe-evidence" className="label text-base">
            {t('reframeStep2')}
          </label>
          <textarea
            id="reframe-evidence"
            className="input min-h-[96px]"
            maxLength={1000}
            placeholder={t('reframeStep2Placeholder')}
            value={evidence}
            onChange={(event) => setEvidence(event.target.value)}
          />
        </div>

        <div>
          <label htmlFor="reframe-balanced" className="label text-base">
            {t('reframeStep3')}
          </label>
          <textarea
            id="reframe-balanced"
            className="input min-h-[96px]"
            maxLength={1000}
            placeholder={t('reframeStep3Placeholder')}
            value={balanced}
            onChange={(event) => setBalanced(event.target.value)}
          />
        </div>

        <button type="submit" className="btn-primary w-full" disabled={saving}>
          {saving ? t('saving') : t('reframeSave')}
        </button>
      </form>

      {listLoading && <LoadingBlock label={t('loading')} />}
      {listError && <ErrorNotice message={listError} onRetry={() => void loadList()} retryLabel={t('tryAgain')} />}

      {list && list.examples.length > 0 && (
        <section className="space-y-3" aria-labelledby="examples-title">
          <div>
            <h2 id="examples-title" className="text-xl font-bold text-calm-900">
              {t('reframeExamplesTitle')}
            </h2>
            <p className="mt-1 text-sm text-slate-600">{t('reframeExamplesHint')}</p>
          </div>
          <div className="grid gap-3">
            {list.examples.map((example) => (
              <article key={example.id} className="card space-y-2 text-sm">
                <p>
                  <span className="font-bold text-slate-700">{t('reframeStep1')} </span>
                  <span className="text-slate-700">{example.negative_thought}</span>
                </p>
                <p>
                  <span className="font-bold text-slate-700">{t('reframeStep2')} </span>
                  <span className="text-slate-700">{example.evidence}</span>
                </p>
                <p className="rounded-2xl bg-sage-50 p-3">
                  <span className="font-bold text-sage-800">{t('reframeStep3')} </span>
                  <span className="text-sage-950">{example.balanced}</span>
                </p>
              </article>
            ))}
          </div>
        </section>
      )}

      <section className="space-y-3" aria-labelledby="reframe-history-title">
        <h2 id="reframe-history-title" className="text-xl font-bold text-calm-900">
          {t('reframeHistoryTitle')}
        </h2>
        {list && list.items.length === 0 && <p className="text-sm text-slate-600">{t('reframeHistoryEmpty')}</p>}
        <ul className="space-y-3">
          {list?.items.map((item) => (
            <li key={item.id} className="card space-y-1 text-sm">
              <p className="text-xs text-slate-500">{new Date(item.created_at).toLocaleDateString()}</p>
              <p className="text-slate-600">“{item.negative_thought}”</p>
              <p className="font-semibold text-sage-900">{item.balanced}</p>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
