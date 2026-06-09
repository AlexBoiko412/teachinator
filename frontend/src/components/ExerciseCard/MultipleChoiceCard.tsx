import { useState } from 'react'
import { Lightbulb, Check, X } from 'lucide-react'
import type { Exercise, AnswerResult } from '../../types'

function stripPrefix(option: string): string {
  return option.replace(/^[A-Da-d]\s*[—\-–\.:\)]\s*/u, '').trim()
}

interface Props {
  exercise: Exercise
  onAnswer: (answer: string) => Promise<AnswerResult>
  hintsLeft: number
  onUseHint: () => void
}

export default function MultipleChoiceCard({ exercise, onAnswer, hintsLeft, onUseHint }: Props) {
  const [selected,   setSelected]   = useState<string | null>(null)
  const [result,     setResult]     = useState<AnswerResult | null>(null)
  const [eliminated, setEliminated] = useState<string | null>(null)
  const [loading,    setLoading]    = useState(false)

  const options = exercise.options ?? []

  async function handleSelect(option: string) {
    if (selected || loading) return
    setSelected(option)
    setLoading(true)
    const res = await onAnswer(option)
    setResult(res)
    setLoading(false)
  }

  function handleHint() {
    if (result || eliminated) return
    const correct = exercise.correct_answer
    let toEliminate: string
    if (correct) {
      const wrong = options.filter(o => o !== correct)
      toEliminate = wrong[Math.floor(Math.random() * wrong.length)]
    } else {
      const candidates = options.filter(o => o !== selected)
      toEliminate = candidates[Math.floor(Math.random() * candidates.length)]
    }
    setEliminated(toEliminate)
    onUseHint()
  }

  function optionClass(option: string) {
    const classes = ['option-btn']
    if (option === eliminated) classes.push('eliminated')
    else if (result) {
      if (option === result.correct_answer) classes.push('correct')
      else if (option === selected)         classes.push('wrong')
    }
    return classes.join(' ')
  }

  return (
    <div>
      <div className="option-grid">
        {options.map((option, idx) => (
          <button
            key={option}
            className={optionClass(option)}
            onClick={() => handleSelect(option)}
            disabled={!!selected || loading || option === eliminated}
          >
            <span className="option-letter">{String.fromCharCode(65 + idx)}.</span>
            <span className="option-text">{stripPrefix(option)}</span>
          </button>
        ))}
      </div>

      {!result && !eliminated && hintsLeft > 0 && (
        <button
          className="btn-secondary btn-sm"
          style={{ marginBottom: '.75rem' }}
          onClick={handleHint}
        >
          <Lightbulb size={15} style={{ verticalAlign: '-2px' }} /> Підказка ({hintsLeft} залишилось)
        </button>
      )}

      {result && (
        <div className={`result-box ${result.is_correct ? 'correct' : 'wrong'}`}>
          <div className="result-title">
            {result.is_correct
              ? <><Check size={16} style={{ verticalAlign: '-3px' }} /> Правильно!</>
              : <><X size={16} style={{ verticalAlign: '-3px' }} /> Неправильно</>}
          </div>
          <div className="result-explanation">{result.explanation}</div>
        </div>
      )}
    </div>
  )
}
