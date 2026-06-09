import { useEffect, useRef, useState } from 'react'
import { Trophy, Flame, Zap, Star, Timer, X } from 'lucide-react'
import { useSessionStore } from '../store/sessionStore'

interface Props {
  timeLeft?: number
  onExit?: () => void
}

export default function GameHUD({ timeLeft, onExit }: Props) {
  const { score, streak, exercises, currentIndex, sparkBalance, correctCount } = useSessionStore()
  const total    = exercises.length
  const progress = total > 0 ? (currentIndex / total) * 100 : 0

  const prevScore = useRef(score)
  const [scorePop, setScorePop] = useState(false)
  useEffect(() => {
    if (score !== prevScore.current) {
      prevScore.current = score
      setScorePop(true)
      const t = setTimeout(() => setScorePop(false), 320)
      return () => clearTimeout(t)
    }
  }, [score])

  const timerClass =
    timeLeft === undefined ? '' :
    timeLeft <= 3 ? 'danger' :
    timeLeft <= 5 ? 'warn' : 'ok'

  return (
    <div className="hud">
      <div className="hud-inner">
        <div className="hud-row">
          <div className="hud-left">
            <span className={`hud-stat${scorePop ? ' score-pop' : ''}`}>
              <Trophy size={15} style={{ verticalAlign: '-2px' }} /> {score}
            </span>
            <span className={`hud-stat${streak >= 3 ? ' hud-stat-fire' : ''}`}
                  style={{ opacity: streak === 0 ? .35 : 1 }}>
              <span className={streak >= 5 ? 'streak-on-fire' : ''}>
                {streak >= 5 ? <Flame size={15} style={{ verticalAlign: '-2px' }} /> : <Zap size={15} style={{ verticalAlign: '-2px' }} />}
              </span>
              &nbsp;{streak}
            </span>
            <span className="spark-badge"><Star size={14} style={{ verticalAlign: '-2px' }} /> {sparkBalance}</span>
          </div>
          <div className="hud-right">
            {timeLeft !== undefined && (
              <span className={`hud-timer ${timerClass}`}><Timer size={14} style={{ verticalAlign: '-2px' }} /> {timeLeft}s</span>
            )}
            <span className="hud-count">{currentIndex} / {total}</span>
            {onExit && (
              <button className="hud-exit" onClick={onExit}><X size={14} style={{ verticalAlign: '-2px' }} /> Вийти</button>
            )}
          </div>
        </div>

        <div className="progress-track">
          <div className="progress-fill" style={{ width: `${progress}%` }} />
        </div>

        {total > 0 && currentIndex > 0 && (
          <div className="hud-bottom">
            <span className="hud-correct-label">
              Правильно: <span className="hud-correct-value">{correctCount}</span> / {currentIndex}
            </span>
            <span className="hud-correct-label">
              {Math.round((correctCount / currentIndex) * 100)}% точність
            </span>
          </div>
        )}
      </div>
    </div>
  )
}
