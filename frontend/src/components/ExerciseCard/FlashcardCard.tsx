import { useState } from 'react'
import { Check } from 'lucide-react'
import type { Exercise, AnswerResult } from '../../types'

interface Props {
  exercise: Exercise
  onAnswer: (answer: string) => Promise<AnswerResult>
}

export default function FlashcardCard({ exercise, onAnswer }: Props) {
  const [flipped,  setFlipped]  = useState(false)
  const [answered, setAnswered] = useState(false)
  const [loading,  setLoading]  = useState(false)

  async function handleKnow(knows: boolean) {
    if (answered || loading) return
    setLoading(true)
    await onAnswer(knows ? 'know' : 'dont_know')
    setAnswered(true)
    setLoading(false)
  }

  const backText = exercise.correct_answer ?? '—'

  return (
    <div>
      <div
        className="flashcard-scene"
        onClick={() => !answered && setFlipped(f => !f)}
      >
        <div className={`flashcard-inner${flipped ? ' flipped' : ''}`}>
          <div className="flashcard-face flashcard-front">
            {exercise.question}
          </div>
          <div className="flashcard-face flashcard-back">
            {backText}
          </div>
        </div>
      </div>

      {!flipped && !answered && (
        <p className="flashcard-hint">Натисни картку, щоб побачити відповідь</p>
      )}

      {flipped && !answered && (
        <div style={{ display: 'flex', gap: '.75rem' }}>
          <button
            className="btn-secondary btn-full"
            style={{ padding: '.75rem' }}
            onClick={() => handleKnow(false)}
            disabled={loading}
          >
            Не знаю
          </button>
          <button
            className="btn-primary btn-full"
            style={{ padding: '.75rem' }}
            onClick={() => handleKnow(true)}
            disabled={loading}
          >
            <Check size={16} style={{ verticalAlign: '-3px' }} /> Знаю!
          </button>
        </div>
      )}

      {answered && (
        <p style={{ textAlign: 'center', color: 'var(--text3)', fontSize: '.875rem' }}>
          Відповідь записано <Check size={13} style={{ verticalAlign: '-2px' }} />
        </p>
      )}
    </div>
  )
}
