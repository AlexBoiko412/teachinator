import { create } from 'zustand'
import type { Exercise, SessionConfig, AnswerResult, UserProfile } from '../types'

interface SessionState {
  
  user: UserProfile | null
  isAuthChecked: boolean   

  get userId(): string | null

  sparkBalance: number

  sessionId: string | null
  config: SessionConfig | null
  exercises: Exercise[]
  currentIndex: number
  introNarrative: string
  finalScene: string

  score: number
  streak: number
  maxStreak: number
  correctCount: number
  weightMap: Record<string, number>

  bossBattleAvailable: boolean
  bossBattleWon: boolean

  isLoading: boolean
  error: string | null

  setUser: (user: UserProfile | null) => void
  setAuthChecked: () => void
  setSparkBalance: (balance: number) => void
  startSession: (sessionId: string, config: SessionConfig, intro: string, finalScene: string, exercises: Exercise[]) => void
  recordAnswer: (result: AnswerResult, exerciseId: string) => void
  nextExercise: () => void
  updateWeightMap: (subtopic: string, isCorrect: boolean) => void
  setBossBattleWon: (won: boolean) => void
  setLoading: (loading: boolean) => void
  setError: (error: string | null) => void
  reset: () => void
}

const WEIGHT_INCREMENT = 0.3
const WEIGHT_DECREMENT = 0.1

export const useSessionStore = create<SessionState>((set, get) => ({
  
  user: null,
  isAuthChecked: false,
  get userId() { return get().user?.id ?? null },

  sparkBalance: 0,

  sessionId: null,
  config: null,
  exercises: [],
  currentIndex: 0,
  introNarrative: '',
  finalScene: '',

  score: 0,
  streak: 0,
  maxStreak: 0,
  correctCount: 0,
  weightMap: {},

  bossBattleAvailable: false,
  bossBattleWon: false,

  isLoading: false,
  error: null,

  setUser: (user) => set({ user, sparkBalance: user?.spark_balance ?? 0 }),
  setAuthChecked: () => set({ isAuthChecked: true }),

  setSparkBalance: (balance) => set({ sparkBalance: balance }),

  startSession: (sessionId, config, intro, finalScene, exercises) =>
    set({
      sessionId,
      config,
      exercises,
      introNarrative: intro,
      finalScene,
      currentIndex: 0,
      score: 0,
      streak: 0,
      maxStreak: 0,
      correctCount: 0,
      weightMap: {},
      bossBattleAvailable: false,
      bossBattleWon: false,
      error: null,
    }),

  recordAnswer: (result, _exerciseId) => {
    const { streak, maxStreak, correctCount, exercises, currentIndex } = get()
    const subtopic = exercises[currentIndex]?.subtopic

    const newStreak = result.is_correct ? streak + 1 : 0
    const newMax = Math.max(maxStreak, newStreak)

    set({
      score: result.current_score,
      streak: newStreak,
      maxStreak: newMax,
      correctCount: result.is_correct ? correctCount + 1 : correctCount,
    })

    if (subtopic) {
      get().updateWeightMap(subtopic, result.is_correct)
    }
  },

  nextExercise: () => {
    const { currentIndex, exercises } = get()
    const next = currentIndex + 1
    set({
      currentIndex: next,
      bossBattleAvailable: next >= exercises.length,
    })
  },

  updateWeightMap: (subtopic, isCorrect) => {
    const { weightMap } = get()
    const current = weightMap[subtopic] ?? 0
    const updated = isCorrect
      ? Math.max(0, current - WEIGHT_DECREMENT)
      : Math.min(3, current + WEIGHT_INCREMENT)
    set({ weightMap: { ...weightMap, [subtopic]: Math.round(updated * 1000) / 1000 } })
  },

  setBossBattleWon: (won) => set({ bossBattleWon: won }),
  setLoading: (loading) => set({ isLoading: loading }),
  setError: (error) => set({ error }),

  reset: () =>
    set({
      sessionId: null,
      config: null,
      exercises: [],
      currentIndex: 0,
      score: 0,
      streak: 0,
      maxStreak: 0,
      correctCount: 0,
      weightMap: {},
      introNarrative: '',
      finalScene: '',
      bossBattleAvailable: false,
      bossBattleWon: false,
      isLoading: false,
      error: null,
    }),
}))
