import { useState } from 'react'
import { Zap, Eye, EyeOff } from 'lucide-react'
import { useSessionStore } from '../store/sessionStore'
import { api } from '../services/api'

type Tab = 'login' | 'register'

const GOOGLE_AUTH_URL = '/api/auth/google'

export default function AuthPage() {
  const { setUser } = useSessionStore()

  const [tab, setTab] = useState<Tab>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [username, setUsername] = useState('')
  const [showPass, setShowPass] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!email || !password) return
    setLoading(true)
    setError(null)
    try {
      const user = tab === 'login'
        ? await api.login(email, password)
        : await api.register(email, password, username || undefined)
      setUser(user)
      window.location.hash = 'home'
    } catch (err: any) {
      setError(err.message || 'Щось пішло не так')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page" style={{ justifyContent: 'center', minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      
      <div style={{ textAlign: 'center', marginBottom: '2rem' }}>
        <div style={{
          width: 56, height: 56, borderRadius: 'var(--r)',
          background: 'linear-gradient(135deg, var(--primary), var(--primary-d))',
          display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
          color: '#fff', boxShadow: '0 4px 24px var(--primary-glow)',
          marginBottom: '.75rem',
        }}><Zap size={28} /></div>
        <div style={{ fontWeight: 800, fontSize: '1.6rem', letterSpacing: '-.02em' }}>Teachinator</div>
        <div style={{ color: 'var(--text3)', fontSize: '.85rem', marginTop: '.2rem' }}>AI-powered learning</div>
      </div>

      <div className="card animate-in" style={{ maxWidth: 420, margin: '0 auto', width: '100%' }}>

        <div style={{
          display: 'flex', gap: 4, background: 'var(--surface2)',
          borderRadius: 'calc(var(--r) - 4px)', padding: 4, marginBottom: '1.5rem',
        }}>
          {(['login', 'register'] as Tab[]).map(t => (
            <button
              key={t}
              onClick={() => { setTab(t); setError(null) }}
              style={{
                flex: 1, padding: '.55rem .75rem', border: 'none', cursor: 'pointer',
                borderRadius: 'calc(var(--r) - 6px)', fontWeight: 600, fontSize: '.9rem',
                transition: 'all .15s',
                background: tab === t ? 'var(--surface)' : 'transparent',
                color: tab === t ? 'var(--text)' : 'var(--text3)',
                boxShadow: tab === t ? '0 1px 6px rgba(0,0,0,.12)' : 'none',
              }}
            >
              {t === 'login' ? 'Вхід' : 'Реєстрація'}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit}>

          {tab === 'register' && (
            <div className="form-group animate-in">
              <label className="form-label">Ім'я користувача (необов'язково)</label>
              <input
                type="text"
                placeholder="alex_learner"
                value={username}
                onChange={e => setUsername(e.target.value)}
                maxLength={50}
                autoComplete="username"
              />
            </div>
          )}

          <div className="form-group">
            <label className="form-label">Email</label>
            <input
              type="email"
              placeholder="your@email.com"
              value={email}
              onChange={e => setEmail(e.target.value)}
              required
              autoComplete="email"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Пароль{tab === 'register' && ' (мін. 8 символів)'}</label>
            <div style={{ position: 'relative' }}>
              <input
                type={showPass ? 'text' : 'password'}
                placeholder="••••••••"
                value={password}
                onChange={e => setPassword(e.target.value)}
                required
                minLength={tab === 'register' ? 8 : 1}
                autoComplete={tab === 'login' ? 'current-password' : 'new-password'}
                style={{ paddingRight: '2.8rem' }}
              />
              <button
                type="button"
                onClick={() => setShowPass(v => !v)}
                style={{
                  position: 'absolute', right: '0.75rem', top: '50%', transform: 'translateY(-50%)',
                  background: 'none', border: 'none', cursor: 'pointer',
                  color: 'var(--text3)', padding: '0.2rem', display: 'inline-flex',
                }}
              >
                {showPass ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          {error && (
            <div className="error-msg" style={{ marginBottom: '1rem' }}>{error}</div>
          )}

          <button
            type="submit"
            className="btn-primary btn-full btn-xl"
            disabled={loading || !email || !password}
            style={{ marginBottom: '1rem' }}
          >
            {loading
              ? <span style={{ display: 'inline-flex', alignItems: 'center', gap: '.5rem' }}>
                  <span style={{ width: 16, height: 16, border: '2px solid currentColor', borderTopColor: 'transparent', borderRadius: '50%', display: 'inline-block', animation: 'spin .6s linear infinite' }} />
                  {tab === 'login' ? 'Входимо…' : 'Реєструємось…'}
                </span>
              : tab === 'login' ? 'Увійти' : 'Зареєструватись'
            }
          </button>
        </form>

        <div style={{ display: 'flex', alignItems: 'center', gap: '.75rem', margin: '1rem 0' }}>
          <div style={{ flex: 1, height: 1, background: 'var(--border)' }} />
          <span style={{ color: 'var(--text3)', fontSize: '.8rem', fontWeight: 500 }}>або</span>
          <div style={{ flex: 1, height: 1, background: 'var(--border)' }} />
        </div>

        <a
          href={GOOGLE_AUTH_URL}
          style={{
            display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '.75rem',
            width: '100%', padding: '.75rem 1rem', borderRadius: 'var(--r)',
            border: '1.5px solid var(--border)', background: 'var(--surface)',
            color: 'var(--text)', fontWeight: 600, fontSize: '.95rem',
            textDecoration: 'none', transition: 'all .15s',
            cursor: 'pointer',
          }}
          onMouseEnter={e => (e.currentTarget.style.borderColor = 'var(--primary)')}
          onMouseLeave={e => (e.currentTarget.style.borderColor = 'var(--border)')}
        >
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
            <path d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z" fill="#4285F4"/>
            <path d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z" fill="#34A853"/>
            <path d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z" fill="#FBBC05"/>
            <path d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z" fill="#EA4335"/>
          </svg>
          Продовжити через Google
        </a>

        <p style={{ textAlign: 'center', fontSize: '.78rem', color: 'var(--text3)', marginTop: '1.25rem' }}>
          {tab === 'login'
            ? 'Ще немає акаунту? '
            : 'Вже є акаунт? '}
          <button
            onClick={() => { setTab(tab === 'login' ? 'register' : 'login'); setError(null) }}
            style={{ background: 'none', border: 'none', color: 'var(--primary)', cursor: 'pointer', fontWeight: 600, fontSize: 'inherit', padding: 0 }}
          >
            {tab === 'login' ? 'Зареєструватись' : 'Увійти'}
          </button>
        </p>
      </div>
    </div>
  )
}
