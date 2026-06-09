import { useState, useEffect } from 'react'
import {
  Drama, BookOpen, Zap, Flame, Circle, Search, Rocket, Swords, Cpu, Skull,
  Lock, Check, Star, History, ShoppingCart, LogOut, Play,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { useSessionStore } from '../store/sessionStore'
import { api } from '../services/api'
import type { SessionConfig, SessionMode, Difficulty } from '../types'

const MODES: { key: SessionMode; icon: LucideIcon; title: string; desc: string }[] = [
  { key: 'story',   icon: Drama,    title: 'Story Mode',       desc: 'Навчання через наратив і пригоди' },
  { key: 'classic', icon: BookOpen, title: 'Класичний',         desc: 'Стандартні вправи без таймера' },
  { key: 'flash',   icon: Zap,      title: 'Flash',            desc: 'Швидкі відповіді під тиском' },
  { key: 'streak',  icon: Flame,    title: 'Streak Challenge', desc: 'Тримай серію правильних відповідей' },
]

const DIFFICULTIES: { key: Difficulty; label: string; color: string }[] = [
  { key: 'beginner',     label: 'Базовий',    color: '#22c55e' },
  { key: 'intermediate', label: 'Середній',   color: '#f59e0b' },
  { key: 'advanced',     label: 'Просунутий', color: '#ef4444' },
]

const NARRATIVE_THEMES: { key: string; label: string; icon: LucideIcon; free: boolean }[] = [
  { key: 'detective', label: 'Детектив 1940-х',  icon: Search, free: true },
  { key: 'space',     label: 'Космічна місія',    icon: Rocket, free: true },
  { key: 'medieval',  label: 'Середньовіччя',     icon: Swords, free: false },
  { key: 'cyberpunk', label: 'Кіберпанк 2087',    icon: Cpu,    free: false },
  { key: 'zombie',    label: 'Зомбі-апокаліпсис', icon: Skull,  free: false },
]

type GenStep = 'idle' | 'session' | 'exercises' | 'done'

export default function HomePage() {
  const { user, sparkBalance, setSparkBalance, setUser, startSession, setLoading, setError, isLoading, error } =
    useSessionStore()

  async function handleLogout() {
    try { await api.logout() } catch {  }
    setUser(null)
    window.location.hash = ''
  }

  const [topic,      setTopic]      = useState('')
  const [mode,       setMode]       = useState<SessionMode>('story')
  const [theme,      setTheme]      = useState('detective')
  const [difficulty, setDifficulty] = useState<Difficulty>('intermediate')
  const [count,      setCount]      = useState(10)
  const [genStep,    setGenStep]    = useState<GenStep>('idle')

  useEffect(() => { if (!isLoading) setGenStep('idle') }, [isLoading])

  async function handleStart() {
    if (!topic.trim() || topic.length < 3 || !user) return
    setLoading(true)
    setError(null)
    try {
      const config: SessionConfig = {
        topic: topic.trim(),
        mode,
        narrative_theme: theme,
        narrator_personality: null,
        difficulty,
        exercise_count: count,
      }
      setGenStep('session')
      const { session_id } = await api.createSession(config)

      setGenStep('exercises')
      const { intro_narrative, final_scene, exercises } = await api.generateExercises(session_id, config)

      setGenStep('done')
      startSession(session_id, config, intro_narrative, final_scene, exercises)
      const profile = await api.getMe()
      if (profile) setSparkBalance(profile.spark_balance)
      window.location.hash = 'exercise'
    } catch (e: any) {
      setError(e.message || 'Помилка генерації. Спробуй ще раз.')
    } finally {
      setLoading(false)
    }
  }

  const steps = [
    { key: 'session',   label: 'Створюю сесію' },
    { key: 'exercises', label: 'Генерую вправи' },
    { key: 'done',      label: 'Готую сесію' },
  ]
  const stepOrder = ['session', 'exercises', 'done']

  return (
    <div className="page">
      {}
      {isLoading && (
        <div className="gen-overlay">
          <div className="gen-overlay-spinner" />
          <div className="gen-overlay-text">
            <div className="gen-overlay-title">Готуємо твою сесію…</div>
            <div className="gen-overlay-topic">«{topic}»</div>
            <div className="gen-steps">
              {steps.map(s => {
                const sIdx = stepOrder.indexOf(s.key)
                const cIdx = stepOrder.indexOf(genStep)
                const isDone   = cIdx > sIdx
                const isActive = cIdx === sIdx
                return (
                  <div key={s.key} className={`gen-step${isDone ? ' done' : isActive ? ' active' : ''}`}>
                    <span className="gen-step-icon">
                      {isDone
                        ? <Check size={13} />
                        : isActive
                          ? <span style={{ display:'inline-block', width:12, height:12, border:'2px solid currentColor', borderTopColor:'transparent', borderRadius:'50%', animation:'spin .6s linear infinite' }} />
                          : <Circle size={11} style={{ opacity: .4 }} />}
                    </span>
                    {s.label}
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      )}

      {}
      <div className="page-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '.75rem' }}>
          <div style={{
            width: 40, height: 40, borderRadius: 'var(--r)',
            background: 'linear-gradient(135deg, var(--primary), var(--primary-d))',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            color: '#fff', boxShadow: '0 4px 16px var(--primary-glow)',
          }}><Zap size={20} /></div>
          <div>
            <div style={{ fontWeight: 800, fontSize: '1.25rem', letterSpacing: '-.01em' }}>Teachinator</div>
            <div style={{ fontSize: '.72rem', color: 'var(--text3)', fontWeight: 500 }}>AI-powered learning</div>
          </div>
        </div>
        <div className="page-actions">
          <span className="spark-badge"><Star size={14} style={{ verticalAlign: '-2px' }} /> {sparkBalance}</span>
          <button className="btn-secondary btn-sm" onClick={() => { window.location.hash = 'history' }}>
            <History size={15} style={{ verticalAlign: '-2px' }} /> Історія
          </button>
          <button className="btn-secondary btn-sm" onClick={() => { window.location.hash = 'shop' }}>
            <ShoppingCart size={15} style={{ verticalAlign: '-2px' }} /> Магазин
          </button>
          <button className="btn-secondary btn-sm" onClick={handleLogout} title={`Вийти (${user?.email || user?.username || ''})`}>
            <LogOut size={16} style={{ verticalAlign: '-3px' }} />
          </button>
        </div>
      </div>

      {}
      <div className="card animate-in" style={{ marginBottom: '1.25rem' }}>

        <div className="form-group">
          <label className="form-label">Тема навчання</label>
          <input
            value={topic}
            onChange={e => setTopic(e.target.value)}
            placeholder="Наприклад: Друга світова війна, Квадратні рівняння, TCP/IP..."
            maxLength={200}
            onKeyDown={e => e.key === 'Enter' && handleStart()}
          />
        </div>

        <div className="divider" />

        <div className="form-group">
          <div className="form-label">Режим</div>
          <div className="mode-grid">
            {MODES.map(m => (
              <button
                key={m.key}
                className={`mode-card${mode === m.key ? ' active' : ''}`}
                onClick={() => setMode(m.key)}
              >
                <span className="mode-card-icon"><m.icon size={22} /></span>
                <span className="mode-card-title">{m.title}</span>
                <span className="mode-card-desc">{m.desc}</span>
              </button>
            ))}
          </div>
        </div>

        <div className="form-group">
          <div className="form-label">Складність</div>
          <div className="diff-row">
            {DIFFICULTIES.map(d => (
              <button
                key={d.key}
                className={`diff-btn ${d.key}${difficulty === d.key ? ' active' : ''}`}
                onClick={() => setDifficulty(d.key)}
              >
                <Circle size={11} fill={d.color} color={d.color} style={{ verticalAlign: '-1px', marginRight: 6 }} />
                {d.label}
              </button>
            ))}
          </div>
        </div>

        <div className="form-group">
          <div className="form-label">Кількість вправ</div>
          <div className="count-display">
            <span className="count-number">{count}</span>
            <span className="count-label">вправ</span>
          </div>
          <input
            type="range" min={5} max={15} step={5}
            value={count}
            onChange={e => setCount(Number(e.target.value))}
          />
          <div className="count-ticks"><span>5</span><span>10</span><span>15</span></div>
        </div>

        {mode === 'story' && (
          <div className="form-group animate-in">
            <div className="form-label">Тема пригоди</div>
            <div className="theme-grid">
              {NARRATIVE_THEMES.map(t => (
                <button
                  key={t.key}
                  className={`theme-card${theme === t.key ? ' active' : ''}${!t.free ? ' locked' : ''}`}
                  onClick={() => t.free && setTheme(t.key)}
                  disabled={!t.free}
                >
                  <span><t.icon size={18} style={{ verticalAlign: '-3px' }} /></span>
                  <span>{t.label}</span>
                  {!t.free && <span style={{ marginLeft: 'auto', opacity: .7 }}><Lock size={14} /></span>}
                </button>
              ))}
            </div>
          </div>
        )}

        {error && <div className="error-msg" style={{ marginBottom: '1rem' }}>{error}</div>}

        <button
          className="btn-primary btn-full btn-xl"
          onClick={handleStart}
          disabled={isLoading || topic.trim().length < 3}
          style={{ marginTop: '.25rem' }}
        >
          <Play size={18} style={{ verticalAlign: '-3px' }} /> Почати навчання
        </button>
      </div>

      <p style={{ textAlign: 'center', fontSize: '.75rem', color: 'var(--text3)' }}>
        Введи будь-яку тему — і отримай інтерактивну навчальну сесію
      </p>
    </div>
  )
}
