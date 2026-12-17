import { Link } from 'react-router-dom';
import type { Safety } from '../api/types';
import { useI18n } from '../i18n';

interface SafetyBannerProps {
  safety: Safety;
  onDismiss?: () => void;
}

export default function SafetyBanner({ safety, onDismiss }: SafetyBannerProps) {
  const { t } = useI18n();
  if (safety.level !== 'DISTRESS' || !safety.payload) return null;
  const payload = safety.payload;

  return (
    <section
      role="status"
      aria-live="polite"
      className="rounded-3xl border-2 border-sage-200 bg-sage-50 p-5 text-sage-950"
      data-testid="distress-banner"
    >
      <div className="flex items-start gap-3">
        <span aria-hidden="true" className="text-2xl">
          🌿
        </span>
        <div className="flex-1">
          <h2 className="text-lg font-bold">{payload.title}</h2>
          <p className="mt-1 text-base leading-relaxed">{payload.message}</p>
          {payload.steps?.length > 0 && (
            <ul className="mt-3 list-disc space-y-1 pl-5 text-sm">
              {payload.steps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ul>
          )}
          <p className="mt-3 text-sm">{payload.trusted}</p>
          <div className="mt-4 flex flex-wrap gap-2">
            <Link to="/calm" className="btn-sage text-sm">
              {t('safetyCalmLink')}
            </Link>
            <Link to="/safety" className="btn-secondary text-sm">
              {t('navSafety')}
            </Link>
            {onDismiss && (
              <button type="button" onClick={onDismiss} className="btn-ghost text-sm">
                {t('close')}
              </button>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
