import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { Difficulty, RoleplayScenario } from '../api/types';
import { ErrorNotice, LoadingBlock, PageHeading } from '../components/Feedback';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

const DIFFICULTIES: { value: Difficulty; key: TranslationKey }[] = [
  { value: 'easy', key: 'difficultyEasy' },
  { value: 'medium', key: 'difficultyMedium' },
  { value: 'hard', key: 'difficultyHard' },
];

export default function Roleplay() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [scenarios, setScenarios] = useState<RoleplayScenario[]>([]);
  const [difficultyByScenario, setDifficultyByScenario] = useState<Record<string, Difficulty>>({});
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [startError, setStartError] = useState<string | null>(null);
  const [startingId, setStartingId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setLoadError(null);
    try {
      const data = await api.roleplayScenarios();
      setScenarios(data);
      setDifficultyByScenario((prev) => {
        const next = { ...prev };
        for (const scenario of data) {
          if (!next[scenario.id]) next[scenario.id] = 'easy';
        }
        return next;
      });
    } catch (err) {
      setLoadError(err instanceof ApiError ? err.message : t('roleplayLoadFailed'));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  const onStart = async (scenarioId: string) => {
    setStartError(null);
    setStartingId(scenarioId);
    const difficulty = difficultyByScenario[scenarioId] ?? 'easy';
    try {
      const result = await api.startRoleplay(scenarioId, difficulty);
      navigate(`/roleplay/chat/${result.session_id}`, { state: { start: result } });
    } catch (err) {
      setStartError(err instanceof ApiError ? err.message : t('roleplayStartFailed'));
    } finally {
      setStartingId(null);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeading title={t('roleplayTitle')} subtitle={t('roleplaySubtitle')} />
      <p className="rounded-2xl border border-lavender-200 bg-lavender-50 px-4 py-3 text-sm font-medium text-lavender-900">
        ℹ️ {t('roleplayDisclaimer')}
      </p>
      {startError && <ErrorNotice message={startError} />}
      {loading && <LoadingBlock label={t('loading')} />}
      {loadError && <ErrorNotice message={loadError} onRetry={() => void load()} retryLabel={t('tryAgain')} />}

      <div className="grid gap-4 lg:grid-cols-2">
        {scenarios.map((scenario) => {
          const difficulty = difficultyByScenario[scenario.id] ?? 'easy';
          const behaviour = scenario.difficulties[difficulty]?.behaviour ?? '';
          return (
            <article key={scenario.id} className="card flex flex-col" aria-labelledby={`scenario-${scenario.id}`}>
              <h2 id={`scenario-${scenario.id}`} className="text-xl font-bold text-calm-900">
                {scenario.title}
              </h2>
              <p className="mt-1 text-sm font-semibold text-lavender-800">
                {t('roleplayCharacter', { name: scenario.character })}
              </p>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{scenario.character_description}</p>

              <div className="mt-3 rounded-2xl bg-sage-50 p-3">
                <p className="text-xs font-bold uppercase tracking-wide text-sage-800">{t('roleplayGoal')}</p>
                <p className="mt-0.5 text-sm text-sage-950">{scenario.goal}</p>
              </div>
              <div className="mt-3 rounded-2xl bg-calm-50 p-3">
                <p className="text-xs font-bold uppercase tracking-wide text-calm-800">{t('roleplaySample')}</p>
                <p className="mt-0.5 text-sm italic text-calm-950">“{scenario.sample_sentence}”</p>
              </div>

              <fieldset className="mt-4">
                <legend className="mb-2 text-sm font-semibold text-slate-700">{t('roleplayDifficulty')}</legend>
                <div className="grid grid-cols-3 gap-2">
                  {DIFFICULTIES.map((item) => {
                    const active = difficulty === item.value;
                    return (
                      <label
                        key={item.value}
                        className={`flex min-h-[48px] cursor-pointer items-center justify-center rounded-2xl px-2 py-2 text-sm font-semibold ring-1 transition ${
                          active
                            ? 'bg-calm-600 text-white ring-calm-600'
                            : 'bg-white text-calm-800 ring-calm-200 hover:bg-calm-50'
                        }`}
                      >
                        <input
                          type="radio"
                          name={`difficulty-${scenario.id}`}
                          value={item.value}
                          checked={active}
                          onChange={() =>
                            setDifficultyByScenario((prev) => ({ ...prev, [scenario.id]: item.value }))
                          }
                          className="sr-only"
                        />
                        {t(item.key)}
                      </label>
                    );
                  })}
                </div>
                <p className="mt-2 min-h-[40px] text-sm text-slate-600" aria-live="polite">
                  {behaviour}
                </p>
              </fieldset>

              <button
                type="button"
                onClick={() => void onStart(scenario.id)}
                className="btn-primary mt-auto w-full"
                disabled={startingId === scenario.id}
              >
                {startingId === scenario.id ? t('loading') : t('roleplayStart')}
              </button>
            </article>
          );
        })}
      </div>
    </div>
  );
}
