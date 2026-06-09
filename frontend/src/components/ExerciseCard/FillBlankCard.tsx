import { useState } from 'react'
import { Check, X } from 'lucide-react'
import type { Exercise, AnswerResult } from '../../types'

interface Props {
  exercise: Exercise
  onAnswer: (answer: string) => Promise<AnswerResult>
}

export default function FillBlankCard({ exercise, onAnswer }: Props) {
  const [value,   setValue]   = useState('')
  const [result,  setResult]  = useState<AnswerResult | null>(null)
  const [loading, setLoading] = useState(false)

  const parts = exercise.question.split('[BLANK]')

  async function handleSubmit() {
    if (!value.trim() || result || loading) return
    setLoading(true)
    const res = await onAnswer(value.trim())
    setResult(res)
    setLoading(false)
  }

  const inputClass = [
    'fill-blank-input',
    result ? (result.is_correct ? 'answered-correct' : 'answered-wrong') : '',
  ].join(' ')

  return (
    <div>
      <div className="fill-blank-sentence">
        {parts[0]}
        <input
          className={inputClass}
          value={value}
          onChange={e => setValue(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleSubmit()}
          disabled={!!result || loading}
          placeholder="відповідь"
        />
        {parts[1]}
      </div>

      {!result && (
        <button
          className="btn-primary btn-sm"
          onClick={handleSubmit}
          disabled={!value.trim() || loading}
        >
          {loading ? <div className="spinner spinner-sm" style={{ borderTopColor: '#fff' }} /> : 'Перевірити'}
        </button>
      )}

      {result && (
        <div className={`result-box ${result.is_correct ? 'correct' : 'wrong'}`}>
          <div className="result-title">
            {result.is_correct
              ? <><Check size={16} style={{ verticalAlign: '-3px' }} /> Правильно!</>
              : <><X size={16} style={{ verticalAlign: '-3px' }} /> Правильна відповідь: {result.correct_answer}</>}
          </div>
          <div className="result-explanation">{result.explanation}</div>
        </div>
      )}
    </div>
  )
}
