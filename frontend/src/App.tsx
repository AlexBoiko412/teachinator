import { useEffect, useState } from 'react'
import { Zap } from 'lucide-react'
import { useSessionStore } from './store/sessionStore'
import { api } from './services/api'
import AuthPage from './pages/AuthPage'
import HomePage from './pages/HomePage'
import ExercisePage from './pages/ExercisePage'
import SummaryPage from './pages/SummaryPage'
import HistoryPage from './pages/HistoryPage'
import ShopPage from './pages/ShopPage'
import ThemeToggle from './components/ThemeToggle'
import { useTheme } from './hooks/useTheme'
import './App.css'

type Page = 'home' | 'exercise' | 'summary' | 'history' | 'shop'

function getPage(): Page {
  const hash = window.location.hash.replace('#', '')
  return (['home', 'exercise', 'summary', 'history', 'shop'].includes(hash) ? hash : 'home') as Page
}

export default function App() {
  const { user, isAuthChecked, setUser, setAuthChecked, setSparkBalance } = useSessionStore()
  const { theme, toggle } = useTheme()
  const [page, setPage] = useState<Page>(getPage())

  useEffect(() => {
    async function checkAuth() {
      const me = await api.getMe()
      if (me) {
        setUser(me)
        setSparkBalance(me.spark_balance)
        try { await api.claimDailyBonus() } catch {  }
      }
      setAuthChecked()
    }
    checkAuth()
  }, []) 

  useEffect(() => {
    const handler = () => setPage(getPage())
    window.addEventListener('hashchange', handler)
    return () => window.removeEventListener('hashchange', handler)
  }, [])

  if (!isAuthChecked) {
    return (
      <div className="app" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '100vh' }}>
        <div style={{ textAlign: 'center' }}>
          <div style={{
            width: 48, height: 48, borderRadius: 'var(--r)',
            background: 'linear-gradient(135deg, var(--primary), var(--primary-d))',
            display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
            color: '#fff', boxShadow: '0 4px 24px var(--primary-glow)',
            marginBottom: '1rem',
          }}><Zap size={24} /></div>
          <div className="spinner" style={{ margin: '0 auto' }} />
        </div>
      </div>
    )
  }

  if (!user) {
    return (
      <div className="app">
        <AuthPage />
        <ThemeToggle theme={theme} toggle={toggle} />
      </div>
    )
  }

  return (
    <div className="app">
      {page === 'home' && <HomePage />}
      {page === 'exercise' && <ExercisePage />}
      {page === 'summary' && <SummaryPage />}
      {page === 'history' && <HistoryPage />}
      {page === 'shop' && <ShopPage />}
      <ThemeToggle theme={theme} toggle={toggle} />
    </div>
  )
}
