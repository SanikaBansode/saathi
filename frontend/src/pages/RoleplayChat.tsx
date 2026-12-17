import { useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import { ApiError, api } from '../api/client';
import type { ChatMessage, Feedback, RoleplayStartResponse, Safety, SafetyPayload } from '../api/types';
import CrisisScreen from '../components/CrisisScreen';
import { ErrorNotice, PageHeading } from '../components/Feedback';
import SafetyBanner from '../components/SafetyBanner';
import { useI18n } from '../i18n';

interface ChatLocationState {
  start?: RoleplayStartResponse;
}

export default function RoleplayChat() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const location = useLocation();
  const params = useParams();
  const state = (location.state as ChatLocationState | null) ?? null;
  const start = state?.start;

  const [messages, setMessages] = useState<ChatMessage[]>(() =>
    start ? [{ role: 'assistant', content: start.opening_message }] : []
  );
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);
  const [ending, setEnding] = useState(false);
  const [savingFeedback, setSavingFeedback] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [safety, setSafety] = useState<Safety | null>(null);
  const [crisis, setCrisis] = useState<SafetyPayload | null>(null);
  const [ended, setEnded] = useState(false);
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [saved, setSaved] = useState(false);
  const inputRef = useRef<HTMLTextAreaElement | null>(null);

  if (!start) {
    return (
      <div className="mx-auto max-w-2xl space-y-4">
        <PageHeading title={t('roleplayTitle')} />
        <section className="card space-y-4 text-center">
          <p className="text-base text-slate-700">{t('chatSessionMissing')}</p>
          <Link to="/roleplay" className="btn-primary">
            {t('chatBack')}
          </Link>
        </section>
      </div>
    );
  }

  const sessionId = Number(params.sessionId ?? start.session_id);
  const lessonScenario = start.scenario;
  const character = lessonScenario.character;
  const maxUserTurns = Math.max(1, start.max_turns - 1);
  const userTurns = messages.filter((message) => message.role === 'user').length;

  const sendMessage = async (event?: FormEvent) => {
    event?.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || sending || ended || feedback) return;
    setError(null);
    setSending(true);
    try {
      const response = await api.sendRoleplayMessage(sessionId, trimmed);
      if (response.blocked && response.safety.payload) {
        setCrisis(response.safety.payload);
        return;
      }
      setMessages(response.messages);
      setSafety(response.safety.level === 'DISTRESS' ? response.safety : null);
      setEnded(response.ended);
      setInput('');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('chatSendFailed'));
    } finally {
      setSending(false);
    }
  };

  const endPractice = async () => {
    setError(null);
    setEnding(true);
    try {
      const response = await api.endRoleplay(sessionId);
      setFeedback(response.feedback);
      setEnded(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('chatEndFailed'));
    } finally {
      setEnding(false);
    }
  };

  const saveFeedback = async () => {
    setError(null);
    setSavingFeedback(true);
    try {
      await api.saveRoleplay(sessionId);
      setSaved(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t('feedbackSaveFailed'));
    } finally {
      setSavingFeedback(false);
    }
  };

  const onContinueAfterCrisis = () => {
    setCrisis(null);
    navigate('/roleplay', { replace: true });
  };

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      {crisis && <CrisisScreen payload={crisis} onContinue={onContinueAfterCrisis} />}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <PageHeading title={t('chatTitle', { name: character })} subtitle={lessonScenario.title} />
        <Link to="/roleplay" className="btn-ghost">
          ← {t('chatBack')}
        </Link>
      </div>

      <section className="card space-y-2 text-sm">
        <p className="text-slate-700">
          <span className="font-semibold text-calm-900">{t('roleplayGoal')}:</span> {lessonScenario.goal}
        </p>
        <details className="rounded-2xl bg-calm-50 p-3">
          <summary className="cursor-pointer font-semibold text-calm-800">{t('roleplaySample')}</summary>
          <p className="mt-2 italic text-calm-950">“{lessonScenario.sample_sentence}”</p>
        </details>
        <p className="text-xs text-slate-500">{t('chatTurn', { current: Math.min(userTurns, maxUserTurns), total: maxUserTurns })}</p>
      </section>

      <section
        className="card space-y-3"
        aria-label={t('chatTitle', { name: character })}
        aria-live="polite"
      >
        <ul className="space-y-3">
          {messages.map((message, index) => {
            const isUser = message.role === 'user';
            return (
              <li key={index} className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}>
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-base leading-relaxed ${
                    isUser
                      ? 'rounded-br-md bg-calm-600 text-white'
                      : 'rounded-bl-md bg-lavender-100 text-slate-800'
                  }`}
                >
                  <p className={`text-xs font-bold uppercase tracking-wide ${isUser ? 'text-calm-100' : 'text-lavender-800'}`}>
                    {isUser ? t('chatYou') : character}
                  </p>
                  <p className="mt-0.5 whitespace-pre-wrap">{message.content}</p>
                </div>
              </li>
            );
          })}
        </ul>
        {sending && (
          <p className="text-sm font-medium text-lavender-800" role="status">
            {t('chatTyping', { name: character })}
          </p>
        )}
      </section>

      {safety && <SafetyBanner safety={safety} onDismiss={() => setSafety(null)} />}
      {error && <ErrorNotice message={error} />}

      {!feedback && (
        <form className="card space-y-3" onSubmit={(event) => void sendMessage(event)}>
          <label htmlFor="chat-input" className="label">
            {t('chatInputLabel')}
          </label>
          <textarea
            id="chat-input"
            ref={inputRef}
            className="input min-h-[88px]"
            maxLength={2000}
            placeholder={t('chatPlaceholder')}
            value={input}
            disabled={ended || sending}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                void sendMessage();
              }
            }}
          />
          {ended && <p className="text-sm font-medium text-lavender-900">{t('chatEndedNote')}</p>}
          {userTurns === 0 && <p className="text-xs text-slate-500">{t('chatEndHint')}</p>}
          <div className="flex flex-col gap-2 sm:flex-row">
            <button type="submit" className="btn-primary flex-1" disabled={ended || sending || !input.trim()}>
              {t('chatSend')}
            </button>
            {ended ? (
              <button type="button" className="btn-sage" onClick={() => void endPractice()} disabled={ending}>
                {ending ? t('loading') : t('chatGetFeedback')}
              </button>
            ) : (
              <button type="button" className="btn-secondary" onClick={() => void endPractice()} disabled={ending || userTurns === 0}>
                {ending ? t('loading') : t('chatEnd')}
              </button>
            )}
          </div>
        </form>
      )}

      {feedback && (
        <section className="card space-y-4" aria-labelledby="feedback-title" data-testid="roleplay-feedback">
          <h2 id="feedback-title" className="text-xl font-bold text-calm-900">
            {t('feedbackTitle')}
          </h2>
          <div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-slate-500">{t('feedbackSummary')}</h3>
            <p className="mt-1 text-base leading-relaxed text-slate-800">{feedback.summary}</p>
          </div>
          <div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-sage-700">{t('feedbackStrengths')}</h3>
            <ul className="mt-1 list-disc space-y-1 pl-5 text-base text-slate-800">
              {feedback.strengths.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-calm-700">{t('feedbackImprovements')}</h3>
            <ul className="mt-1 list-disc space-y-1 pl-5 text-base text-slate-800">
              {feedback.improvements.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          </div>
          <div>
            <h3 className="text-sm font-bold uppercase tracking-wide text-lavender-700">{t('feedbackTrySaying')}</h3>
            <ul className="mt-1 space-y-2">
              {feedback.try_saying.map((item) => (
                <li key={item} className="rounded-2xl bg-lavender-50 px-4 py-2 text-base italic text-lavender-950">
                  “{item}”
                </li>
              ))}
            </ul>
          </div>

          {saved ? (
            <p role="status" className="rounded-2xl bg-sage-50 px-4 py-3 text-sm font-semibold text-sage-800">
              ✓ {t('feedbackSaved')}
            </p>
          ) : (
            <button type="button" className="btn-primary w-full" onClick={() => void saveFeedback()} disabled={savingFeedback}>
              {savingFeedback ? t('feedbackSaving') : t('feedbackSave')}
            </button>
          )}

          <div className="flex flex-col gap-2 sm:flex-row">
            <Link to="/roleplay" className="btn-secondary flex-1">
              {t('feedbackAnother')}
            </Link>
            <Link to="/home" className="btn-secondary flex-1">
              {t('backHome')}
            </Link>
          </div>
        </section>
      )}
    </div>
  );
}
