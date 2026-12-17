export type Language = 'en' | 'hi' | 'hinglish';
export type Mood = 'happy' | 'calm' | 'neutral' | 'low' | 'stressed';
export type Difficulty = 'easy' | 'medium' | 'hard';
export type SafetyLevel = 'SAFE' | 'DISTRESS' | 'CRISIS';
export type SafetySource = 'check' | 'journal' | 'roleplay' | 'reframe' | 'gratitude';

export interface Helpline {
  name: string;
  number: string;
  tel: string;
}

export interface SafetyPayload {
  level: 'DISTRESS' | 'CRISIS';
  title: string;
  message: string;
  steps: string[];
  trusted: string;
  helpline_note: string;
  helplines: Helpline[];
  emergency_number: string;
  emergency?: string;
  continue_label?: string;
}

export interface Safety {
  level: SafetyLevel;
  matched: boolean;
  payload: SafetyPayload | null;
}

export interface User {
  id: number;
  nickname: string;
  language: Language;
  goals: string[];
  created_at: string;
  onboarding_complete: boolean;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface QuizQuestion {
  id: string;
  category: string;
  text: string;
}

export interface Assessment {
  id: number;
  date: string;
  speaking: number;
  family: number;
  social: number;
  saying_no: number;
  exam_pressure: number;
  total: number;
}

export interface Challenge {
  id: number;
  day: number;
  level: number;
  category: string;
  title: string;
  description: string;
  points: number;
  easier_id: number | null;
}

export interface UserChallenge {
  id: number;
  challenge_id: number;
  challenge: Challenge;
  assigned_date: string;
  status: 'assigned' | 'active' | 'completed' | 'skipped';
  fear_before: number | null;
  fear_after: number | null;
  note: string | null;
  completed_at: string | null;
}

export interface TodayResponse {
  challenge: UserChallenge | null;
  easier_suggestion: Challenge | null;
  skip_offer: boolean;
  skip_suggestion: Challenge | null;
  message: string | null;
}

export interface StartResponse {
  challenge: UserChallenge;
  easier_suggestion: Challenge | null;
  message: string | null;
}

export interface StreakInfo {
  current: number;
  longest: number;
  total_points: number;
  last_active_date: string | null;
  freeze_available: boolean;
}

export interface CompleteResponse {
  challenge: UserChallenge;
  points_awarded: number;
  total_points: number;
  streak: StreakInfo;
  message: string | null;
}

export interface JournalEntry {
  id: number;
  created_at: string;
  mood: Mood;
  text: string;
}

export interface JournalCreateResponse {
  entry: JournalEntry | null;
  blocked: boolean;
  safety: Safety;
  emotion_hint: string | null;
}

export interface MoodResponse {
  date: string;
  mood: Mood;
}

export interface ScenarioDifficulty {
  behaviour: string;
}

export interface RoleplayScenario {
  id: string;
  title: string;
  category: string;
  character: string;
  character_description: string;
  goal: string;
  sample_sentence: string;
  difficulties: Record<Difficulty, ScenarioDifficulty>;
}

export interface RoleplayStartResponse {
  session_id: number;
  scenario: RoleplayScenario;
  difficulty: Difficulty;
  opening_message: string;
  max_turns: number;
}

export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

export interface RoleplayMessageResponse {
  blocked: boolean;
  reply: string | null;
  ended: boolean;
  safety: Safety;
  messages: ChatMessage[];
}

export interface Feedback {
  summary: string;
  strengths: string[];
  improvements: string[];
  try_saying: string[];
}

export interface RoleplayEndResponse {
  session_id: number;
  feedback: Feedback;
  saved: boolean;
}

export interface RoleplaySaveResponse {
  id: number;
  scenario_id: string;
  difficulty: Difficulty;
  started_at: string;
  feedback: Feedback;
}

export interface Reframe {
  id: number;
  created_at: string;
  negative_thought: string;
  evidence: string;
  balanced: string;
}

export interface ReframeExample {
  id: number;
  negative_thought: string;
  evidence: string;
  balanced: string;
}

export interface ReframeSuggestResponse {
  suggested_thought: string;
  blocked: boolean;
  safety: Safety;
}

export interface ReframeCreateResponse {
  reframe: Reframe | null;
  blocked: boolean;
  safety: Safety;
}

export interface ReframeListResponse {
  items: Reframe[];
  examples: ReframeExample[];
}

export interface GratitudeNote {
  date: string;
  items: string[];
}

export interface GratitudeCreateResponse {
  note: GratitudeNote | null;
  blocked: boolean;
  safety: Safety;
}

export interface ProgressSummary {
  nickname: string;
  language: Language;
  streak: StreakInfo;
  total_points: number;
  challenges_completed: number;
  total_challenges: number;
  current_level: number;
  mood_today: Mood | null;
  average_fear_drop: number | null;
  latest_assessment: Assessment | null;
  baseline_assessment: Assessment | null;
  confidence_gain: number | null;
  quiz_due: boolean;
  next_challenge: Challenge | null;
}

export interface MoodPoint {
  date: string;
  mood: Mood;
  value: number;
}

export interface ConfidencePoint {
  date: string;
  total: number;
  speaking: number;
  family: number;
  social: number;
  saying_no: number;
  exam_pressure: number;
}

export interface ActivityPoint {
  date: string;
  completed: number;
}

export interface FearPoint {
  date: string;
  title: string;
  before: number;
  after: number;
}

export interface ProgressCharts {
  mood: MoodPoint[];
  confidence: ConfidencePoint[];
  activity: ActivityPoint[];
  fear: FearPoint[];
  completed_total: number;
}

export interface FamilyStatement {
  id: string;
  text: string;
}

export interface FamilyScript {
  id: string;
  title: string;
  situation: string;
  opening: string;
  say: string;
  ask: string;
  avoid: string;
}

export type FamilyBand = 'low' | 'medium' | 'high';

export interface FamilyCheckin {
  date: string;
  score: number;
  band: FamilyBand;
  band_title: string;
  top_area: string;
}

export interface FamilyOverview {
  statements: FamilyStatement[];
  scripts: FamilyScript[];
  today: FamilyCheckin | null;
  history: FamilyCheckin[];
}

export interface FamilyResult {
  checkin: FamilyCheckin;
  tips: string[];
}

export interface LiftAction {
  id: string;
  icon: string;
  title: string;
  text: string;
}

export interface LiftToday {
  date: string;
  suggested: LiftAction[];
  all_actions: LiftAction[];
  done: string[];
  low_mood_days: number;
  gentle_note: boolean;
}

export interface LiftSaveResponse {
  date: string;
  done: string[];
}
