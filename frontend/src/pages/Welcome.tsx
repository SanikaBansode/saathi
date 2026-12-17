import { Link, Navigate } from 'react-router-dom';
import { PublicShell } from '../components/Layout';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';

const FEATURES: { icon: string; title: TranslationKey; text: TranslationKey }[] = [
  { icon: '📔', title: 'featureJournalTitle', text: 'featureJournalText' },
  { icon: '🎯', title: 'featureChallengeTitle', text: 'featureChallengeText' },
  { icon: '🎭', title: 'featureRoleplayTitle', text: 'featureRoleplayText' },
  { icon: '💭', title: 'featureReframeTitle', text: 'featureReframeText' },
  { icon: '🌿', title: 'featureCalmTitle', text: 'featureCalmText' },
  { icon: '📈', title: 'featureProgressTitle', text: 'featureProgressText' },
];

export default function Welcome() {
  const { t } = useI18n();
  const { user, loading } = useAuth();
  if (!loading && user) return <Navigate to="/home" replace />;

  return (
    <PublicShell>
      <section className="card animate-fade-up bg-gradient-to-br from-white via-calm-50 to-lavender-50 text-center sm:p-10">
        <p className="mx-auto inline-flex rounded-full bg-sage-100 px-4 py-1.5 text-sm font-semibold text-sage-800">
          {t('welcomeBadge')}
        </p>
        <h1 className="mx-auto mt-4 max-w-2xl text-3xl font-extrabold leading-tight tracking-tight text-calm-900 sm:text-4xl">
          {t('welcomeTitle')}
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
          {t('welcomeSubtitle')}
        </p>
        <div className="mt-7 flex flex-col items-center justify-center gap-3 sm:flex-row">
          <Link to="/register" className="btn-primary w-full sm:w-auto">
            {t('ctaRegister')}
          </Link>
          <Link to="/login" className="btn-secondary w-full sm:w-auto">
            {t('ctaLogin')}
          </Link>
        </div>
        <p className="mt-4 text-sm text-slate-500">{t('welcomePrivateNote')}</p>
        <p className="mt-2 rounded-2xl bg-white/70 px-4 py-2 text-sm text-calm-800">{t('demoHint')}</p>
      </section>

      <section aria-labelledby="features-title" className="mt-8">
        <h2 id="features-title" className="sr-only">
          {t('tagline')}
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feature) => (
            <article key={feature.title} className="card">
              <span aria-hidden="true" className="text-3xl">
                {feature.icon}
              </span>
              <h3 className="mt-2 text-lg font-bold text-calm-900">{t(feature.title)}</h3>
              <p className="mt-1 text-sm leading-relaxed text-slate-600">{t(feature.text)}</p>
            </article>
          ))}
        </div>
      </section>
    </PublicShell>
  );
}
