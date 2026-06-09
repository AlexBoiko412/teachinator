import { useEffect, useState } from 'react'
import { History, Star, ArrowLeft, Gamepad2, Play, Target, Trophy } from 'lucide-react'
import { useSessionStore } from '../store/sessionStore'
import { api } from '../services/api'

interface SessionItem {
  session_id: string
  topic: string
  mode: string
  score: number
  accuracy: number
  sparks_earned: number
  is_completed: boolean
  created_at: string
}

const MODE_LABELS: Record<string, string> = {
  story: 'Story', classic: 'Класичний', flash: 'Flash', streak: 'Streak',
}
const MODE_BADGE: Record<string, string> = {
  story: 'badge-purple', classic: 'badge-gray', flash: 'badge-yellow', streak: 'badge-red',
}

export default function HistoryPage() {
  const { userId, sparkBalance } = useSessionStore()
  const [sessions, setSessions] = useState<SessionItem[]>([])
  const [loading,  setLoading]  = useState(true)

  useEffect(() => {
    api.listSessions()
      .then((data: any) => setSessions(data))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="page">
      <div className="page-header">
        <h1 style={{ fontSize: '1.35rem', fontWeight: 800 }}>
          <History size={18} style={{ verticalAlign: '-3px' }} /> Історія сесій
        </h1>
        <div className="page-actions">
          <span className="spark-badge"><Star size={14} style={{ verticalAlign: '-2px' }} /> {sparkBalance}</span>
          <button className="btn-secondary btn-sm" onClick={() => { window.location.hash = 'home' }}>
            <ArrowLeft size={15} style={{ verticalAlign: '-2px' }} /> Назад
          </button>
        </div>
      </div>

      {loading ? (
        <div className="loading"><div className="spinner" /></div>
      ) : sessions.length === 0 ? (
        <div className="card">
          <div className="empty-state">
            <div className="empty-state-icon"><Gamepad2 size={40} /></div>
            <p style={{ fontWeight: 600, marginBottom: '.4rem' }}>Ще немає сесій</p>
            <p style={{ fontSize: '.85rem', color: 'var(--text3)' }}>Почни першу навчальну сесію!</p>
            <button
              className="btn-primary btn-sm"
              style={{ marginTop: '1.25rem' }}
              onClick={() => { window.location.hash = 'home' }}
            >
              <Play size={15} style={{ verticalAlign: '-2px' }} /> Почати
            </button>
          </div>
        </div>
      ) : (
        <div className="history-list">
          {sessions.map(s => (
            <div key={s.session_id} className="history-card">
              <div style={{ minWidth: 0 }}>
                <div className="history-topic" style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {s.topic}
                </div>
                <div className="history-meta" style={{ display: 'flex', alignItems: 'center', gap: '.5rem', marginTop: '.25rem' }}>
                  <span className={`badge ${MODE_BADGE[s.mode] ?? 'badge-gray'}`}>
                    {MODE_LABELS[s.mode] ?? s.mode}
                  </span>
                  <span>{new Date(s.created_at).toLocaleDateString('uk-UA')}</span>
                  {!s.is_completed && <span className="badge badge-yellow">незавершено</span>}
                </div>
              </div>
              <div className="history-stats">
                <span><Target size={13} style={{ verticalAlign: '-2px' }} /> {Math.round(s.accuracy * 100)}%</span>
                <span><Star size={13} style={{ verticalAlign: '-2px' }} /> +{s.sparks_earned}</span>
                <span style={{ fontWeight: 700 }}><Trophy size={13} style={{ verticalAlign: '-2px' }} /> {s.score}</span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
