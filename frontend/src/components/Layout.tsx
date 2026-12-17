import { useState } from 'react';
import type { ReactNode } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { useI18n } from '../i18n';
import type { TranslationKey } from '../i18n';
import type { Language } from '../api/types';

const PRIMARY_NAV: { to: string; key: TranslationKey; icon: string }[] = [
  { to: '/home', key: 'navHome', icon: '🏠' },
  { to: '/challenge', key: 'navChallenge', icon: '🎯' },
  { to: '/journal', key: 'navJournal', icon: '📔' },
  { to: '/roleplay', key: 'navRoleplay', icon: '🎭' },
  { to: '/calm', key: 'navCalm', icon: '🌿' },
];

const SECONDARY_NAV: { to: string; key: TranslationKey; icon: string }[] = [
  { to: '/reframe', key: 'navReframe', icon: '💭' },
  { to: '/family', key: 'navFamily', icon: '👨‍👩‍👧' },
  { to: '/lift', key: 'navLift', icon: '☀️' },
  { to: '/games', key: 'navGames', icon: '🎮' },
  { to: '/progress', key: 'navProgress', icon: '📈' },
  { to: '/safety', key: 'navSafety', icon: '🆘' },
  { to: '/settings', key: 'navSettings', icon: '⚙️' },
];

export function Brand() {
  const { t } = useI18n();
  return (
    <span className="inline-flex items-center gap-2">
      <span aria-hidden="true" className="grid h-9 w-9 place-items-center rounded-2xl bg-gradient-to-br from-calm-500 to-lavender-600 text-lg text-white">
        ♥
      </span>
      <span className="text-lg font-bold tracking-tight text-calm-900">{t('appName')}</span>
    </span>
  );
}

export function LanguageSelect({ compact = false }: { compact?: boolean }) {
  const { lang, setLang, t } = useI18n();
  const { user, updateUser } = useAuth();

  const onChange = (next: Language) => {
    setLang(next);
    if (user) {
      updateUser({ language: next }).catch(() => {
        // Keep the chosen UI language for this session even if the server call fails.
      });
    }
  };

  return (
    <label className={compact ? 'inline-flex items-center gap-1 text-sm' : 'block'}>
      <span className={compact ? 'sr-only' : 'label'}>{t('language')}</span>
      <select
        aria-label={t('switchLanguage')}
        className="min-h-[44px] rounded-xl border border-calm-200 bg-white px-3 py-2 text-sm font-medium text-calm-800"
        value={lang}
        onChange={(event) => onChange(event.target.value as Language)}
      >
        <option value="en">{t('langEn')}</option>
        <option value="hi">{t('langHi')}</option>
        <option value="hinglish">{t('langHinglish')}</option>
      </select>
    </label>
  );
}

export function Disclaimer() {
  const { t } = useI18n();
  return (
    <p className="mx-auto max-w-3xl px-4 pb-4 text-center text-xs leading-relaxed text-slate-500">
      {t('disclaimer')}
    </p>
  );
}

export function PublicShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col">
      <header className="mx-auto flex w-full max-w-5xl items-center justify-between px-4 py-5">
        <Brand />
        <LanguageSelect compact />
      </header>
      <main className="mx-auto w-full max-w-5xl flex-1 px-4 pb-10">{children}</main>
      <footer className="mt-auto border-t border-calm-100 bg-white/60 py-4">
        <Disclaimer />
      </footer>
    </div>
  );
}

export default function Layout({ children }: { children: ReactNode }) {
  const { t } = useI18n();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [moreOpen, setMoreOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="flex min-h-screen flex-col">
      <a
        href="#main-content"
        className="sr-only-focusable fixed left-3 top-3 z-[60] rounded-xl bg-calm-700 px-4 py-2 font-semibold text-white"
      >
        Skip to main content
      </a>
      <header className="sticky top-0 z-30 border-b border-calm-100 bg-calm-50/90 backdrop-blur">
        <div className="mx-auto flex w-full max-w-5xl items-center justify-between gap-3 px-4 py-3">
          <NavLink to="/home" aria-label={t('navHome')} className="rounded-xl">
            <Brand />
          </NavLink>
          <nav aria-label="Main" className="hidden items-center gap-1 md:flex">
            {PRIMARY_NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `inline-flex min-h-[44px] items-center gap-1.5 rounded-xl px-3 py-2 text-sm font-semibold transition ${
                    isActive ? 'bg-calm-600 text-white' : 'text-calm-800 hover:bg-calm-100'
                  }`
                }
              >
                <span aria-hidden="true">{item.icon}</span>
                {t(item.key)}
              </NavLink>
            ))}
            <details className="relative">
              <summary className="inline-flex min-h-[44px] cursor-pointer list-none items-center gap-1.5 rounded-xl px-3 py-2 text-sm font-semibold text-calm-800 hover:bg-calm-100">
                <span aria-hidden="true">⋯</span>
                {t('navMore')}
              </summary>
              <div className="absolute right-0 z-40 mt-2 w-56 rounded-2xl bg-white p-2 shadow-lg ring-1 ring-calm-100">
                {SECONDARY_NAV.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    onClick={(event) => {
                      const details = event.currentTarget.closest('details');
                      if (details) details.open = false;
                    }}
                    className={({ isActive }) =>
                      `flex min-h-[44px] items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold ${
                        isActive ? 'bg-calm-600 text-white' : 'text-calm-800 hover:bg-calm-100'
                      }`
                    }
                  >
                    <span aria-hidden="true">{item.icon}</span>
                    {t(item.key)}
                  </NavLink>
                ))}
              </div>
            </details>
          </nav>
          <div className="flex items-center gap-2">
            <LanguageSelect compact />
            {user && (
              <button type="button" onClick={handleLogout} className="btn-ghost hidden sm:inline-flex">
                {t('logout')}
              </button>
            )}
          </div>
        </div>
      </header>

      <main id="main-content" className="mx-auto w-full max-w-5xl flex-1 px-4 pb-28 pt-5 md:pb-12">
        {children}
      </main>

      <footer className="mt-auto border-t border-calm-100 bg-white/60 py-4 pb-24 md:pb-4">
        <Disclaimer />
      </footer>

      {moreOpen && (
        <div className="fixed inset-x-0 bottom-[60px] z-30 border-t border-calm-100 bg-white/95 p-3 backdrop-blur md:hidden">
          <div className="mx-auto grid max-w-lg grid-cols-2 gap-2">
            {SECONDARY_NAV.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMoreOpen(false)}
                className={({ isActive }) =>
                  `flex min-h-[48px] items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold ${
                    isActive ? 'bg-calm-600 text-white' : 'bg-calm-50 text-calm-800'
                  }`
                }
              >
                <span aria-hidden="true">{item.icon}</span>
                {t(item.key)}
              </NavLink>
            ))}
          </div>
        </div>
      )}

      <nav
        aria-label="Quick navigation"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-calm-100 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur md:hidden"
      >
        <div className="mx-auto flex max-w-lg items-stretch justify-between px-2">
          {PRIMARY_NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `flex min-h-[60px] flex-1 flex-col items-center justify-center gap-0.5 rounded-xl px-1 py-2 text-[11px] font-semibold ${
                  isActive ? 'text-calm-700' : 'text-slate-500'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <span
                    aria-hidden="true"
                    className={`grid h-8 w-12 place-items-center rounded-full text-lg ${
                      isActive ? 'bg-calm-100' : ''
                    }`}
                  >
                    {item.icon}
                  </span>
                  <span>{t(item.key)}</span>
                  {isActive && <span className="sr-only">(current)</span>}
                </>
              )}
            </NavLink>
          ))}
          <button
            type="button"
            aria-expanded={moreOpen}
            onClick={() => setMoreOpen((value) => !value)}
            className={`flex min-h-[60px] flex-1 flex-col items-center justify-center gap-0.5 rounded-xl px-1 py-2 text-[11px] font-semibold ${
              moreOpen ? 'text-calm-700' : 'text-slate-500'
            }`}
          >
            <span aria-hidden="true" className={`grid h-8 w-12 place-items-center rounded-full text-lg ${moreOpen ? 'bg-calm-100' : ''}`}>
              ⋯
            </span>
            <span>{t('navMore')}</span>
          </button>
        </div>
      </nav>
    </div>
  );
}
