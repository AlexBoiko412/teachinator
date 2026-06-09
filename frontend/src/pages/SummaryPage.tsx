import { useEffect, useState } from 'react'
import { Trophy, Star, BookOpen, Dumbbell, Target, CheckCircle, TrendingDown, RefreshCw, Home, History } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useSessionStore } from '../store/sessionStore'
import { api } from '../services/api'
import type { SessionSummary } from '../types'

const MODE_LABELS: Record<string, string> = {
  story: 'Story Mode', classic: 'Класичний', flash: 'Flash', streak: 'Streak',
}

function useCountUp(target: number, duration = 700) {
  const [value, setValue] = useState(0)
  useEffect(() => {
    let start: number | null = null
    const step = (ts: number) => {
      if (!start) start = ts
      const pct = Math.min((ts - start) / duration, 1)
      setValue(Math.round(pct * target))
      if (pct < 1) requestAnimationFrame(step)
    }
    requestAnimationFrame(step)
  }, [target, duration])
  return value
}

function AnimatedStat({ target, suffix = '' }: { target: number; suffix?: string }) {
  const v = useCountUp(target)
  return <>{v}{suffix}</>
}

export default function SummaryPage() {
  const { sessionId, config, finalScene, reset } = useSessionStore()
  const [summary, setSummary] = useState<SessionSummary | null>(null)

  useEffect(() => {
    if (sessionId) {
      api.getSessionSummary(sessionId).then(setSummary).catch(console.error)
    }
  }, [sessionId])

  if (!summary) return <div className="loading"><div className="spinner" /></div>

  const pct      = Math.round(summary.accuracy * 100)
  const TopIcon: LucideIcon = pct === 100 ? Trophy : pct >= 80 ? Star : pct >= 50 ? BookOpen : Dumbbell
  const topColor = pct === 100 ? 'var(--gold)' : pct >= 80 ? 'var(--primary-l)' : 'var(--text)'

  const stats: { icon: LucideIcon; value: number; suffix: string; label: string; noAnim?: boolean }[] = [
    { icon: Trophy,      value: summary.score,         suffix: '',  label: 'Рахунок' },
    { icon: Target,      value: pct,                    suffix: '%', label: 'Точність' },
    { icon: CheckCircle, value: summary.correct_count,  suffix: `/${summary.total_exercises}`, label: 'Правильно', noAnim: true },
    { icon: Star,        value: summary.sparks_earned,  suffix: '',  label: 'Іскри' },
  ]

  return (
    <div className="page animate-in">
      <div className="card" style={{ marginBottom: '1.25rem' }}>

        {finalScene && (
          <div className="narrative-block" style={{ marginBottom: '1.5rem' }}>{finalScene}</div>
        )}

        <div style={{ textAlign: 'center', marginBottom: '1.75rem' }}>
          <div style={{ marginBottom: '.5rem', lineHeight: 1, color: topColor }}><TopIcon size={52} /></div>
          <h2 style={{ fontSize: '1.75rem', fontWeight: 800, marginBottom: '.3rem', color: topColor }}>
            Результати
          </h2>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '.5rem', flexWrap: 'wrap' }}>
            <span style={{ color: 'var(--text2)', fontSize: '.9rem' }}>{config?.topic}</span>
            {config?.mode && (
              <span className="badge badge-purple">{MODE_LABELS[config.mode] ?? config.mode}</span>
            )}
          </div>
        </div>

        <div className="stats-grid">
          {stats.map(s => (
            <div key={s.label} className="stat-card">
              <div className="stat-icon"><s.icon size={20} /></div>
              <div className="stat-value">
                {s.noAnim
                  ? `${s.value}${s.suffix}`
                  : <><AnimatedStat target={s.value} />{s.suffix}</>
                }
              </div>
              <div className="stat-label">{s.label}</div>
            </div>
          ))}
        </div>

        {summary.weak_subtopics.length > 0 && (
          <div>
            <div className="divider" />
            <p style={{ fontWeight: 700, marginBottom: '.75rem', fontSize: '.9rem' }}>
              <TrendingDown size={16} style={{ verticalAlign: '-3px' }} /> Слабкі місця
            </p>
            {summary.weak_subtopics.slice(0, 5).map(item => (
              <div key={item.subtopic} className="weak-item">
                <span style={{ flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {item.subtopic}
                </span>
                <div className="weak-dots">
                  {Array.from({ length: Math.min(Math.ceil(item.weight * 3), 9) }, (_, i) => (
                    <div key={i} className="weak-dot" />
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}

        <div className="summary-actions">
          {summary.weak_subtopics.length > 0 && (
            <button className="btn-primary" style={{ padding: '.8rem' }}
              onClick={() => { reset(); window.location.hash = 'home' }}>
              <RefreshCw size={16} style={{ verticalAlign: '-3px' }} /> Повторити слабкі місця
            </button>
          )}
          <button className="btn-secondary" style={{ padding: '.8rem' }}
            onClick={() => { reset(); window.location.hash = 'home' }}>
            <Home size={16} style={{ verticalAlign: '-3px' }} /> Нова сесія
          </button>
          <button className="btn-ghost btn-sm"
            onClick={() => { window.location.hash = 'history' }}>
            <History size={15} style={{ verticalAlign: '-2px' }} /> Переглянути історію
          </button>
        </div>
      </div>
    </div>
  )
}
