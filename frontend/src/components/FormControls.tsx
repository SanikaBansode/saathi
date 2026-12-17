import type { Mood } from '../api/types';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

export const MOODS: { value: Mood; key: TranslationKey; emoji: string }[] = [
  { value: 'happy', key: 'mood_happy', emoji: '🙂' },
  { value: 'calm', key: 'mood_calm', emoji: '😌' },
  { value: 'neutral', key: 'mood_neutral', emoji: '😐' },
  { value: 'low', key: 'mood_low', emoji: '😔' },
  { value: 'stressed', key: 'mood_stressed', emoji: '😣' },
];

export function MoodPicker({
  value,
  onChange,
  disabled = false,
  legend,
}: {
  value: Mood | null;
  onChange: (mood: Mood) => void;
  disabled?: boolean;
  legend?: string;
}) {
  const { t } = useI18n();
  return (
    <fieldset>
      <legend className="mb-2 text-base font-semibold text-slate-800">{legend ?? t('journalMoodLabel')}</legend>
      <div className="flex flex-wrap gap-2">
        {MOODS.map((mood) => {
          const active = value === mood.value;
          return (
            <button
              key={mood.value}
              type="button"
              disabled={disabled}
              aria-pressed={active}
              onClick={() => onChange(mood.value)}
              className={`inline-flex min-h-[48px] items-center gap-2 rounded-2xl px-4 py-2 text-sm font-semibold transition ${
                active
                  ? 'bg-lavender-600 text-white ring-2 ring-lavender-300'
                  : 'bg-white text-slate-700 ring-1 ring-calm-200 hover:bg-lavender-50'
              } disabled:opacity-50`}
            >
              <span aria-hidden="true" className="text-xl">
                {mood.emoji}
              </span>
              <span>{t(mood.key)}</span>
              {active && <span aria-hidden="true">✓</span>}
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}

export function FearSlider({
  id,
  label,
  value,
  onChange,
  lowLabel,
  highLabel,
}: {
  id: string;
  label: string;
  value: number;
  onChange: (value: number) => void;
  lowLabel: string;
  highLabel: string;
}) {
  const { t } = useI18n();
  return (
    <div>
      <label htmlFor={id} className="label text-base">
        {label}
      </label>
      <input
        id={id}
        type="range"
        min={1}
        max={10}
        step={1}
        value={value}
        aria-valuetext={t('fearValue', { value })}
        onChange={(event) => onChange(Number(event.target.value))}
        className="h-3 w-full cursor-pointer accent-calm-600"
      />
      <div className="mt-1 flex justify-between text-xs font-medium text-slate-500" aria-hidden="true">
        <span>{lowLabel}</span>
        <span>{highLabel}</span>
      </div>
      <p className="mt-2 text-center text-2xl font-bold text-calm-800" aria-live="polite">
        {value}
        <span className="text-base font-medium text-slate-500"> / 10</span>
      </p>
    </div>
  );
}
