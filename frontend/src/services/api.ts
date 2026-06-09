import type {
  SessionConfig, Exercise, AnswerResult, SessionSummary,
  BossBattle, ShopItem, UserProfile, SessionDetail
} from '../types'

const BASE = '/api'

async function request<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',   
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `Request failed: ${res.status}`)
  }
  return res.json()
}

export const api = {

  async register(email: string, password: string, username?: string): Promise<UserProfile> {
    return request('/auth/register', {
      method: 'POST',
      body: JSON.stringify({ email, password, username }),
    })
  },

  async login(email: string, password: string): Promise<UserProfile> {
    return request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  },

  async logout(): Promise<void> {
    await request('/auth/logout', { method: 'POST' })
  },

  async getMe(): Promise<UserProfile | null> {
    try {
      return await request<UserProfile>('/auth/me')
    } catch {
      return null
    }
  },

  async claimDailyBonus() {
    return request('/users/me/daily-bonus', { method: 'POST' })
  },

  async createSession(config: SessionConfig): Promise<{ session_id: string }> {
    return request('/sessions', {
      method: 'POST',
      body: JSON.stringify({
        topic: config.topic,
        mode: config.mode,
        narrative_theme: config.narrative_theme,
        narrator_personality: config.narrator_personality,
        difficulty: config.difficulty,
        exercise_count: config.exercise_count,
      }),
    })
  },

  async generateExercises(
    sessionId: string,
    config: SessionConfig,
    weightMap: Record<string, number> = {}
  ): Promise<{ session_id: string; intro_narrative: string; final_scene: string; exercises: Exercise[] }> {
    return request('/exercises/generate', {
      method: 'POST',
      body: JSON.stringify({
        session_id: sessionId,
        topic: config.topic,
        mode: config.mode,
        narrative_theme: config.narrative_theme,
        narrator_personality: config.narrator_personality,
        difficulty: config.difficulty,
        exercise_count: config.exercise_count,
        weight_map: weightMap,
      }),
    })
  },

  async submitAnswer(exerciseId: string, userAnswer: string, timeSpentMs?: number): Promise<AnswerResult> {
    return request('/exercises/answer', {
      method: 'POST',
      body: JSON.stringify({ exercise_id: exerciseId, user_answer: userAnswer, time_spent_ms: timeSpentMs }),
    })
  },

  async generateBossBattle(sessionId: string): Promise<BossBattle> {
    return request(`/exercises/boss-battle?session_id=${sessionId}`, { method: 'POST' })
  },

  async completeSession(
    sessionId: string,
    maxStreak: number,
    bossBattleWon?: boolean,
    flashRecord?: boolean,
    flashSpeedBonus?: number
  ) {
    const params = new URLSearchParams({
      max_streak: String(maxStreak),
      boss_battle_won: String(bossBattleWon ?? false),
      flash_record: String(flashRecord ?? false),
      flash_speed_bonus: String(flashSpeedBonus ?? 0),
    })
    return request(`/sessions/${sessionId}/complete?${params}`, { method: 'POST' })
  },

  async getSessionDetail(sessionId: string): Promise<SessionDetail> {
    return request(`/sessions/${sessionId}`)
  },

  async generateExercisePack(
    sessionId: string,
    subtopic?: string,
    count = 5
  ): Promise<{ session_id: string; subtopic: string; exercises: Exercise[] }> {
    return request('/exercises/pack', {
      method: 'POST',
      body: JSON.stringify({ session_id: sessionId, subtopic: subtopic ?? null, count }),
    })
  },

  async getSessionSummary(sessionId: string): Promise<SessionSummary> {
    return request(`/sessions/${sessionId}/summary`)
  },

  async listSessions() {
    return request('/sessions')
  },

  async getShopItems(): Promise<ShopItem[]> {
    return request('/shop/items')
  },

  async buyItem(itemId: string) {
    return request('/shop/buy', {
      method: 'POST',
      body: JSON.stringify({ item_id: itemId }),
    })
  },
}
