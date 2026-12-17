import type {
  Assessment,
  AuthResponse,
  CompleteResponse,
  Difficulty,
  FamilyOverview,
  FamilyResult,
  Feedback,
  GratitudeCreateResponse,
  GratitudeNote,
  JournalCreateResponse,
  JournalEntry,
  Language,
  LiftSaveResponse,
  LiftToday,
  Mood,
  MoodResponse,
  ProgressCharts,
  ProgressSummary,
  QuizQuestion,
  ReframeCreateResponse,
  ReframeListResponse,
  ReframeSuggestResponse,
  RoleplayEndResponse,
  RoleplayMessageResponse,
  RoleplaySaveResponse,
  RoleplayScenario,
  RoleplayStartResponse,
  Safety,
  SafetySource,
  StartResponse,
  TodayResponse,
  User,
  UserChallenge,
} from './types';

const API_BASE = '/api';
const TOKEN_KEY = 'mindcare_token';

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // Storage may be blocked in private mode. The app still works for this tab.
  }
}

function detailMessage(detail: unknown, fallback: string): string {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => (item && typeof item === 'object' && 'msg' in item ? String(item.msg) : ''))
      .filter(Boolean);
    if (parts.length) return parts.join('. ');
  }
  return fallback;
}

interface RequestOptions {
  method?: string;
  body?: unknown;
  auth?: boolean;
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, auth = true } = options;
  const headers: Record<string, string> = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const token = getToken();
  if (auth && token) headers.Authorization = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Check that the backend is running and try again.');
  }

  if (response.status === 204) return undefined as T;

  let data: unknown = null;
  const text = await response.text();
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = null;
    }
  }

  if (!response.ok) {
    const detail = data && typeof data === 'object' && 'detail' in data ? (data as { detail: unknown }).detail : null;
    if (response.status === 401 && auth) {
      setToken(null);
      window.dispatchEvent(new Event('mindcare:unauthorized'));
    }
    throw new ApiError(response.status, detailMessage(detail, `Request failed (${response.status}).`));
  }
  return data as T;
}

// ---------- Auth and profile ----------
export const api = {
  register(payload: { nickname: string; pin: string; language: Language; goals?: string[] }): Promise<AuthResponse> {
    return request('/auth/register', { method: 'POST', body: payload, auth: false });
  },
  login(payload: { nickname: string; pin: string }): Promise<AuthResponse> {
    return request('/auth/login', { method: 'POST', body: payload, auth: false });
  },
  me(): Promise<User> {
    return request('/me');
  },
  updateMe(payload: { language?: Language; goals?: string[] }): Promise<User> {
    return request('/me', { method: 'PATCH', body: payload });
  },
  deleteMe(pin: string): Promise<void> {
    return request('/me', { method: 'DELETE', body: { pin } });
  },
  exportData(): Promise<Record<string, unknown>> {
    return request('/me/export');
  },

  // ---------- Quiz ----------
  quizQuestions(lang?: Language): Promise<QuizQuestion[]> {
    return request(`/quiz/questions${lang ? `?lang=${lang}` : ''}`);
  },
  submitAssessment(answers: Record<string, number>): Promise<Assessment> {
    return request('/assessments', { method: 'POST', body: { answers } });
  },
  assessments(): Promise<Assessment[]> {
    return request('/assessments');
  },

  // ---------- Challenges ----------
  todayChallenge(acceptSkip = false): Promise<TodayResponse> {
    return request(`/challenges/today${acceptSkip ? '?accept_skip=true' : ''}`);
  },
  startChallenge(challengeId: number, fearBefore: number, useEasier = false): Promise<StartResponse> {
    return request(`/challenges/${challengeId}/start`, {
      method: 'POST',
      body: { fear_before: fearBefore, use_easier: useEasier },
    });
  },
  completeChallenge(challengeId: number, fearAfter: number, note?: string): Promise<CompleteResponse> {
    return request(`/challenges/${challengeId}/complete`, {
      method: 'POST',
      body: { fear_after: fearAfter, note: note ? note : null },
    });
  },
  challengeHistory(): Promise<UserChallenge[]> {
    return request('/challenges/history');
  },

  // ---------- Journal and mood ----------
  createJournalEntry(payload: { text: string; mood: Mood }): Promise<JournalCreateResponse> {
    return request('/journal', { method: 'POST', body: payload });
  },
  journalEntries(): Promise<JournalEntry[]> {
    return request('/journal');
  },
  deleteJournalEntry(id: number): Promise<void> {
    return request(`/journal/${id}`, { method: 'DELETE' });
  },
  setMood(mood: Mood): Promise<MoodResponse> {
    return request('/mood', { method: 'POST', body: { mood } });
  },

  // ---------- Roleplay ----------
  roleplayScenarios(): Promise<RoleplayScenario[]> {
    return request('/roleplay/scenarios');
  },
  startRoleplay(scenarioId: string, difficulty: Difficulty): Promise<RoleplayStartResponse> {
    return request('/roleplay/start', { method: 'POST', body: { scenario_id: scenarioId, difficulty } });
  },
  sendRoleplayMessage(sessionId: number, message: string): Promise<RoleplayMessageResponse> {
    return request('/roleplay/message', { method: 'POST', body: { session_id: sessionId, message } });
  },
  endRoleplay(sessionId: number): Promise<RoleplayEndResponse> {
    return request('/roleplay/end', { method: 'POST', body: { session_id: sessionId } });
  },
  saveRoleplay(sessionId: number): Promise<RoleplaySaveResponse> {
    return request(`/roleplay/${sessionId}/save`, { method: 'POST' });
  },

  // ---------- Reframe ----------
  suggestReframe(negativeThought: string): Promise<ReframeSuggestResponse> {
    return request('/reframes/suggest', { method: 'POST', body: { negative_thought: negativeThought } });
  },
  createReframe(payload: { negative_thought: string; evidence: string; balanced: string }): Promise<ReframeCreateResponse> {
    return request('/reframes', { method: 'POST', body: payload });
  },
  reframes(): Promise<ReframeListResponse> {
    return request('/reframes');
  },

  // ---------- Calm ----------
  affirmation(lang?: Language): Promise<{ affirmation: string; lang: string }> {
    return request(`/calm/affirmation${lang ? `?lang=${lang}` : ''}`);
  },
  todayGratitude(): Promise<{ note: GratitudeNote | null }> {
    return request('/calm/gratitude');
  },
  saveGratitude(items: string[]): Promise<GratitudeCreateResponse> {
    return request('/calm/gratitude', { method: 'POST', body: { items } });
  },

  // ---------- Family and daily lift ----------
  familyOverview(): Promise<FamilyOverview> {
    return request('/family/overview');
  },
  saveFamilyCheckin(answers: Record<string, number>): Promise<FamilyResult> {
    return request('/family/checkin', { method: 'POST', body: { answers } });
  },
  liftToday(): Promise<LiftToday> {
    return request('/lift/today');
  },
  saveLift(actionIds: string[]): Promise<LiftSaveResponse> {
    return request('/lift/today', { method: 'POST', body: { action_ids: actionIds } });
  },

  // ---------- Safety and progress ----------
  safetyCheck(text: string, source: SafetySource = 'check'): Promise<Safety> {
    return request('/safety/check', { method: 'POST', body: { text, source } });
  },
  progressSummary(): Promise<ProgressSummary> {
    return request('/progress/summary');
  },
  progressCharts(): Promise<ProgressCharts> {
    return request('/progress/charts');
  },
};

export type { Feedback };
