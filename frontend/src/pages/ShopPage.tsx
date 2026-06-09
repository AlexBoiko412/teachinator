import { useEffect, useState } from 'react'
import { ShoppingCart, Star, Check, Lock } from 'lucide-react'
import { useSessionStore } from '../store/sessionStore'
import { api } from '../services/api'
import type { ShopItem } from '../types'

const TYPE_LABELS: Record<string, string> = {
  narrative_theme:      'Теми пригоди',
  narrator_personality: 'Особистість наратора',
  consumable:           'Предмети',
}

export default function ShopPage() {
  const { userId, sparkBalance, setSparkBalance } = useSessionStore()
  const [items,   setItems]   = useState<ShopItem[]>([])
  const [loading, setLoading] = useState(true)
  const [buying,  setBuying]  = useState<string | null>(null)
  const [msg,     setMsg]     = useState<{ text: string; ok: boolean } | null>(null)

  useEffect(() => {
    api.getShopItems().then(setItems).finally(() => setLoading(false))
  }, [])

  async function handleBuy(item: ShopItem) {
    if (item.owned || sparkBalance < item.price_sparks) return
    if (!confirm(`Купити «${item.name}» за ${item.price_sparks} іскор?`)) return
    setBuying(item.id)
    try {
      const res: any = await api.buyItem(item.id)
      setSparkBalance(res.new_balance)
      setItems(prev => prev.map(i => i.id === item.id ? { ...i, owned: true } : i))
      setMsg({ text: `«${item.name}» придбано!`, ok: true })
    } catch (e: any) {
      setMsg({ text: `${e.message}`, ok: false })
    } finally {
      setBuying(null)
      setTimeout(() => setMsg(null), 3000)
    }
  }

  const byType = items.reduce((acc: Record<string, ShopItem[]>, item) => {
    ;(acc[item.item_type] = acc[item.item_type] || []).push(item)
    return acc
  }, {})

  return (
    <div className="page">
      <div className="page-header">
        <h1 style={{ fontSize: '1.35rem', fontWeight: 800 }}>
          <ShoppingCart size={20} style={{ verticalAlign: '-3px' }} /> Магазин
        </h1>
        <div className="page-actions">
          <span className="spark-badge" style={{ fontSize: '1rem' }}><Star size={15} style={{ verticalAlign: '-2px' }} /> {sparkBalance}</span>
          <button className="btn-secondary btn-sm" onClick={() => { window.location.hash = 'home' }}>
            Назад
          </button>
        </div>
      </div>

      {msg && (
        <div className={msg.ok ? 'success-msg' : 'error-msg'} style={{ marginBottom: '1.25rem' }}>
          {msg.text}
        </div>
      )}

      {loading ? (
        <div className="loading"><div className="spinner" /></div>
      ) : (
        Object.entries(byType).map(([type, typeItems]) => (
          <div key={type} className="shop-category">
            <div className="shop-category-title">{TYPE_LABELS[type] || type}</div>
            <div className="shop-grid">
              {typeItems.map(item => (
                <div key={item.id} className={`shop-card${item.owned ? ' owned' : ''}`}>
                  <div className="shop-card-name">{item.name}</div>
                  <div className="shop-card-desc">{item.description}</div>
                  <div className="shop-card-footer">
                    <span className="shop-price"><Star size={13} style={{ verticalAlign: '-2px' }} /> {item.price_sparks}</span>
                    <button
                      className={item.owned ? 'btn-secondary btn-sm' : 'btn-primary btn-sm'}
                      disabled={item.owned || buying === item.id || sparkBalance < item.price_sparks}
                      onClick={() => handleBuy(item)}
                    >
                      {item.owned
                        ? <><Check size={14} style={{ verticalAlign: '-2px' }} /> Куплено</>
                        : buying === item.id
                          ? <div className="spinner spinner-sm" style={{ borderTopColor: '#fff' }} />
                          : sparkBalance < item.price_sparks
                            ? <><Lock size={14} style={{ verticalAlign: '-2px' }} /> Мало іскор</>
                            : 'Купити'}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))
      )}
    </div>
  )
}
