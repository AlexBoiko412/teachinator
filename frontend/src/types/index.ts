export type SessionMode = 'story' | 'classic' | 'flash' | 'streak'
export type Difficulty = 'beginner' | 'intermediate' | 'advanced'
export type ExerciseType = 'quiz' | 'fill_blank' | 'flashcard'

export interface Exercise {
  id: string
  type: ExerciseType
  position: number
  subtopic: string
  context_sentence: string
  question: string
  options?: string[]
  
  correct_answer?: string
}

export interface AnswerResult {
  is_correct: boolean
  correct_answer: string
  explanation: string
  current_score: number
}

export interface SessionSummary {
  session_id: string
  topic: string
  mode: string
  score: number
  accuracy: number
  sparks_earned: number
  total_exercises: number
  correct_count: number
  weak_subtopics: Array<{ subtopic: string; weight: number }>
  final_scene?: string
}

export interface BossBattle {
  scenario: string
  question: string
  options: string[]
  correct_answer: string
  explanation: string
  subtopics_tested: string[]
}

export interface ShopItem {
  id: string
  name: string
  description: string
  price_sparks: number
  item_type: string
  owned: boolean
}

export interface UserProfile {
  id: string
  email: string | null
  username: string | null
  spark_balance: number
  streak_days: number
  owned_items: string[]
}

export interface SessionConfig {
  topic: string
  mode: SessionMode
  narrative_theme: string
  narrator_personality: string | null
  difficulty: Difficulty
  exercise_count: number
}

export interface ExerciseDetail extends Exercise {
  explanation?: string | null
  user_answer?: string | null
  is_correct?: boolean | null
}

export interface SessionDetail {
  session_id: string
  user_id: string
  topic: string
  mode: SessionMode
  narrative_theme: string | null
  narrator_personality: string | null
  difficulty: Difficulty
  exercise_count: number
  intro_narrative: string | null
  final_scene: string | null
  score: number
  accuracy: number
  sparks_earned: number
  is_completed: boolean
  weight_map: Record<string, number>
  exercises: ExerciseDetail[]
}
