import { Sun, Moon } from 'lucide-react'
import type { Theme } from '../hooks/useTheme'

interface Props {
  theme: Theme
  toggle: () => void
}

export default function ThemeToggle({ theme, toggle }: Props) {
  const isDark = theme === 'dark'

  return (
    <button
      onClick={toggle}
      title={isDark ? 'Переключити на світлу тему' : 'Переключити на темну тему'}
      style={{
        position: 'fixed',
        bottom: '1.25rem',
        right: '1.25rem',
        zIndex: 1000,
        width: 44,
        height: 44,
        borderRadius: '50%',
        border: '1px solid var(--border-light)',
        background: 'var(--bg2)',
        color: 'var(--text)',
        boxShadow: 'var(--shadow)',
        cursor: 'pointer',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        transition: 'all .2s',
        padding: 0,
      }}
      onMouseEnter={e => {
        const el = e.currentTarget
        el.style.transform = 'scale(1.12) rotate(15deg)'
        el.style.borderColor = 'var(--primary)'
        el.style.boxShadow = '0 0 0 3px var(--primary-glow), var(--shadow)'
      }}
      onMouseLeave={e => {
        const el = e.currentTarget
        el.style.transform = ''
        el.style.borderColor = 'var(--border-light)'
        el.style.boxShadow = 'var(--shadow)'
      }}
    >
      {isDark ? <Sun size={20} /> : <Moon size={20} />}
    </button>
  )
}
