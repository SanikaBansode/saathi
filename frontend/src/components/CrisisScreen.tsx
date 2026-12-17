import { useEffect, useRef } from 'react';
import type { SafetyPayload } from '../api/types';
import { useI18n } from '../i18n';

const FALLBACK_HELPLINES = [
  { name: 'Tele-MANAS (24x7, free)', number: '14416', tel: 'tel:14416' },
  { name: 'Tele-MANAS alternate', number: '1-800-891-4416', tel: 'tel:18008914416' },
];

interface CrisisScreenProps {
  payload: SafetyPayload | null;
  onContinue: () => void;
}

export default function CrisisScreen({ payload, onContinue }: CrisisScreenProps) {
  const { t } = useI18n();
  const primaryRef = useRef<HTMLAnchorElement | null>(null);
  const headingRef = useRef<HTMLHeadingElement | null>(null);

  const helplines = payload?.helplines?.length ? payload.helplines : FALLBACK_HELPLINES;
  const title = payload?.title || t('safetyResultCrisis');
  const message = payload?.message || t('safetyResultCrisis');
  const steps = payload?.steps || [t('safetyStep1'), t('safetyStep2'), t('safetyStep3')];
  const trusted = payload?.trusted || t('crisisTrustedFallback');
  const emergency = payload?.emergency || t('crisisEmergencyFallback');
  const continueLabel = payload?.continue_label || t('crisisContinue');

  useEffect(() => {
    headingRef.current?.focus();
    primaryRef.current?.focus();
  }, []);

  return (
    <div
      className="fixed inset-0 z-50 overflow-y-auto bg-gradient-to-b from-calm-50 via-white to-sage-50"
      role="alertdialog"
      aria-modal="true"
      aria-labelledby="crisis-title"
      aria-describedby="crisis-message"
      data-testid="crisis-screen"
    >
      <div className="mx-auto flex min-h-full w-full max-w-2xl flex-col gap-5 px-4 py-8 sm:py-10">
        <div className="text-center">
          <div aria-hidden="true" className="mx-auto mb-4 flex h-28 w-28 items-center justify-center">
            <span className="breathing-circle grid h-24 w-24 place-items-center rounded-full bg-calm-200 text-calm-800">
              <span className="text-sm font-semibold">{t('breatheIn')}</span>
            </span>
          </div>
          <h1
            id="crisis-title"
            ref={headingRef}
            tabIndex={-1}
            className="text-2xl font-bold leading-snug text-calm-900 sm:text-3xl"
          >
            {title}
          </h1>
          <p id="crisis-message" className="mt-3 text-base leading-relaxed text-slate-700">
            {message}
          </p>
        </div>

        <section className="card border-2 border-calm-200" aria-labelledby="crisis-helplines">
          <h2 id="crisis-helplines" className="mb-3 text-lg font-bold text-calm-900">
            {t('crisisHelplinesTitle')}
          </h2>
          <ul className="space-y-3">
            {helplines.map((line, index) => (
              <li key={line.number}>
                <a
                  ref={index === 0 ? primaryRef : undefined}
                  href={line.tel}
                  className="flex min-h-[64px] w-full flex-col items-center justify-center rounded-2xl bg-calm-600 px-4 py-3 text-center text-white transition hover:bg-calm-700"
                >
                  <span className="text-2xl font-extrabold tracking-wide">{line.number}</span>
                  <span className="text-sm text-calm-50">{line.name}</span>
                </a>
              </li>
            ))}
          </ul>
          {payload?.helpline_note && <p className="mt-3 text-sm text-slate-600">{payload.helpline_note}</p>}
          <a
            href="tel:112"
            className="mt-3 inline-flex min-h-[48px] w-full items-center justify-center rounded-2xl bg-rose-600 px-4 py-3 font-semibold text-white hover:bg-rose-700"
          >
            {t('crisisEmergencyLabel')}
          </a>
        </section>

        <section className="card" aria-labelledby="crisis-steps">
          <h2 id="crisis-steps" className="mb-2 text-lg font-bold text-calm-900">
            {t('safetyStepsTitle')}
          </h2>
          <ol className="list-decimal space-y-2 pl-5 text-base text-slate-700">
            {steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
          <p className="mt-4 rounded-2xl bg-sage-50 p-4 text-base text-sage-900">{trusted}</p>
          <p className="mt-3 rounded-2xl bg-rose-50 p-4 text-sm text-rose-900">{emergency}</p>
        </section>

        <section className="card text-center" aria-labelledby="crisis-breathe">
          <h2 id="crisis-breathe" className="text-lg font-bold text-calm-900">
            {t('crisisBreatheTitle')}
          </h2>
          <p className="mt-1 text-sm text-slate-600">{t('crisisBreatheText')}</p>
          <div aria-hidden="true" className="mx-auto mt-4 flex h-28 w-28 items-center justify-center">
            <span className="breathing-circle grid h-24 w-24 place-items-center rounded-full bg-lavender-200 text-sm font-semibold text-lavender-900">
              {t('breatheIn')}
            </span>
          </div>
        </section>

        <button type="button" onClick={onContinue} className="btn-secondary w-full">
          {continueLabel}
        </button>
      </div>
    </div>
  );
}
