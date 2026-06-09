import { useState, useEffect, useRef } from 'react'
import { Drama, ArrowRight, X, Swords, Trophy, Skull } from 'lucide-react'
import { useSessionStore } from '../store/sessionStore'
import { api } from '../services/api'
import GameHUD from '../components/GameHUD'
import NarrativeBlock from '../components/NarrativeBlock'
import MultipleChoiceCard from '../components/ExerciseCard/MultipleChoiceCard'
import FillBlankCard from '../components/ExerciseCard/FillBlankCard'
import FlashcardCard from '../components/ExerciseCard/FlashcardCard'
import type { AnswerResult, BossBattle } from '../types'

const HINTS_PER_SESSION = 3
const FLASH_SECONDS     = 8

const TYPE_LABEL: Record<string, string> = {
  quiz:       'Quiz',
  fill_blank: 'Fill-in',
  flashcard:  'Flashcard',
}

export default function ExercisePage() {
  const {
    exercises, currentIndex, introNarrative, sessionId, config,
    userId, nextExercise, recordAnswer, setBossBattleWon,
    bossBattleAvailable, bossBattleWon, maxStreak, setSparkBalance, reset,
  } = useSessionStore()

  const [showIntro,    setShowIntro]    = useState(true)
  const [answered,     setAnswered]     = useState(false)
  const [hintsLeft,    setHintsLeft]    = useState(HINTS_PER_SESSION)
  const [timeLeft,     setTimeLeft]     = useState<number | undefined>(undefined)
  const [boss,         setBoss]         = useState<BossBattle | null>(null)
  const [bossLoading,  setBossLoading]  = useState(false)
  const [bossSelected, setBossSelected] = useState<string | null>(null)
  const [bossResult,   setBossResult]   = useState<{ correct: boolean; explanation: string } | null>(null)
  const [cardKey,      setCardKey]      = useState(0)
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null)

  const isFlash  = config?.mode === 'flash'
  const exercise = exercises[currentIndex]

  useEffect(() => {
    if (!exercises.length && !showIntro) {
      window.location.hash = 'home'
    }
  }, [exercises.length, showIntro])

  useEffect(() => {
    if (!isFlash || showIntro || answered || bossBattleAvailable || !exercise) return
    setTimeLeft(FLASH_SECONDS)
    timerRef.current = setInterval(() => {
      setTimeLeft(t => {
        if (t === undefined || t <= 1) {
          if (timerRef.current) clearInterval(timerRef.current)
          handleTimeout()
          return 0
        }
        return t - 1
      })
    }, 1000)
    return () => { if (timerRef.current) clearInterval(timerRef.current) }
  }, [currentIndex, showIntro, isFlash, bossBattleAvailable]) 

  function handleTimeout() {
    if (answered) return
    const fakeResult: AnswerResult = {
      is_correct: false,
      correct_answer: exercise?.correct_answer ?? '',
      explanation: 'Час вийшов!',
      current_score: useSessionStore.getState().score,
    }
    recordAnswer(fakeResult, exercise?.id ?? '')
    setAnswered(true)
  }

  async function handleAnswer(answer: string): Promise<AnswerResult> {
    if (timerRef.current) clearInterval(timerRef.current)
    const start  = Date.now()
    const result = await api.submitAnswer(exercise.id, answer, Date.now() - start)
    recordAnswer(result, exercise.id)
    setAnswered(true)
    return result
  }

  function handleNext() {
    setAnswered(false)
    setCardKey(k => k + 1)
    nextExercise()
  }

  async function handleFinish() {
    if (!sessionId || !userId) return
    await api.completeSession(sessionId, maxStreak, bossBattleWon)
    const profile = await api.getMe()
    if (profile) setSparkBalance(profile.spark_balance)
    window.location.hash = 'summary'
  }

  function handleExit() {
    if (confirm('Вийти з сесії? Прогрес поточної сесії буде втрачено.')) {
      reset()
      window.location.hash = 'home'
    }
  }

  async function loadBossBattle() {
    if (!sessionId) return
    setBossLoading(true)
    try {
      const b = await api.generateBossBattle(sessionId)
      setBoss(b)
    } catch (e) { console.error(e) }
    setBossLoading(false)
  }

  function handleBossAnswer(option: string) {
    if (bossResult || !boss) return
    const correct = option === boss.correct_answer
    setBossSelected(option)
    setBossResult({ correct, explanation: boss.explanation })
    setBossBattleWon(correct)
  }

    if (showIntro && introNarrative) {
    return (
      <div className="page animate-in" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', minHeight: '80vh' }}>
        <div className="card" style={{ maxWidth: 580, width: '100%', textAlign: 'center' }}>
          <div style={{ marginBottom: '1rem', color: 'var(--primary-l)' }}><Drama size={40} /></div>
          <h2 style={{ marginBottom: '1.25rem', color: 'var(--primary-l)', fontSize: '1.4rem' }}>Початок пригоди</h2>
          <p style={{ lineHeight: 1.85, color: 'var(--text2)', marginBottom: '2rem', fontStyle: 'italic' }}>
            {introNarrative}
          </p>
          <div style={{ display: 'flex', gap: '.75rem', justifyContent: 'center', flexWrap: 'wrap' }}>
            <button className="btn-primary btn-lg" onClick={() => setShowIntro(false)}>
              Розпочати <ArrowRight size={16} style={{ verticalAlign: '-3px' }} />
            </button>
            <button className="btn-ghost btn-sm" onClick={handleExit}><X size={14} style={{ verticalAlign: '-2px' }} /> Вийти</button>
          </div>
        </div>
      </div>
    )
  }

    if (bossBattleAvailable && !boss && !bossLoading) {
    return (
      <div>
        <GameHUD onExit={handleExit} />
        <div className="page animate-in" style={{ textAlign: 'center', paddingTop: '3rem' }}>
          <div style={{ marginBottom: '1rem', color: '#f87171' }}><Swords size={56} /></div>
          <h2 style={{ fontSize: '2rem', color: '#f87171', marginBottom: '.75rem', fontWeight: 800 }}>
            BOSS BATTLE!
          </h2>
          <p style={{ color: 'var(--text2)', marginBottom: '2.5rem' }}>
            Фінальне випробування. Ти готовий?
          </p>
          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', flexWrap: 'wrap' }}>
            <button
              className="btn-primary btn-lg"
              style={{ background: 'linear-gradient(135deg,#ef4444,#b91c1c)', boxShadow: '0 4px 18px rgba(239,68,68,.35)' }}
              onClick={loadBossBattle}
            >
              <Swords size={18} style={{ verticalAlign: '-3px' }} /> Прийняти виклик
            </button>
            <button className="btn-secondary btn-lg" onClick={handleFinish}>
              Пропустити до підсумків
            </button>
          </div>
        </div>
      </div>
    )
  }

  if (bossLoading) {
    return (
      <div className="loading">
        <div className="spinner" />
        <span className="loading-text">Генерую фінального боса…</span>
      </div>
    )
  }

    if (boss) {
    return (
      <div>
        <GameHUD onExit={handleExit} />
        <div className="page animate-in">
          <div className="boss-card">
            <div className="boss-header">
              <span style={{ color: '#f87171' }}><Swords size={26} style={{ verticalAlign: '-4px' }} /></span>
              <span className="boss-title">BOSS BATTLE</span>
            </div>
            <div className="boss-scenario">{boss.scenario}</div>
            <p className="boss-question">{boss.question}</p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, minmax(0, 1fr))', gap: '.75rem' }}>
              {boss.options.map(opt => {
                let cls = 'boss-option'
                if (bossResult) {
                  if (opt === boss.correct_answer) cls += ' boss-correct'
                  else if (opt === bossSelected)   cls += ' boss-wrong'
                }
                return (
                  <button key={opt} className={cls} onClick={() => handleBossAnswer(opt)} disabled={!!bossResult}>
                    {opt}
                  </button>
                )
              })}
            </div>
            {bossResult && (
              <div className={`result-box ${bossResult.correct ? 'correct' : 'wrong'}`} style={{ marginTop: '1.25rem' }}>
                <div className="result-title">
                  {bossResult.correct
                    ? <><Trophy size={16} style={{ verticalAlign: '-3px' }} /> Боса переможено!</>
                    : <><Skull size={16} style={{ verticalAlign: '-3px' }} /> Боса не переможено</>}
                </div>
                <div className="result-explanation">{bossResult.explanation}</div>
                <button className="btn-primary btn-sm" style={{ marginTop: '1rem' }} onClick={handleFinish}>
                  Переглянути підсумки <ArrowRight size={14} style={{ verticalAlign: '-2px' }} />
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    )
  }

  if (!exercise) {
    return <div className="loading"><div className="spinner" /></div>
  }

    return (
    <div>
      <GameHUD timeLeft={isFlash ? timeLeft : undefined} onExit={handleExit} />
      <div className="page">
        <div key={cardKey} className="card exercise-card-enter">
          <div className="exercise-meta">
            <span className="badge badge-purple">#{currentIndex + 1} · {exercise.subtopic}</span>
            <span className="badge badge-gray">{TYPE_LABEL[exercise.type] ?? exercise.type}</span>
          </div>

          <NarrativeBlock text={exercise.context_sentence} />
          <p className="exercise-question">{exercise.question}</p>

          {exercise.type === 'quiz' && (
            <MultipleChoiceCard
              exercise={exercise}
              onAnswer={handleAnswer}
              hintsLeft={hintsLeft}
              onUseHint={() => setHintsLeft(h => h - 1)}
            />
          )}
          {exercise.type === 'fill_blank' && (
            <FillBlankCard exercise={exercise} onAnswer={handleAnswer} />
          )}
          {exercise.type === 'flashcard' && (
            <FlashcardCard exercise={exercise} onAnswer={handleAnswer} />
          )}

          {answered && (
            <button
              className="btn-primary btn-full"
              style={{ marginTop: '1.25rem', padding: '.8rem' }}
              onClick={handleNext}
            >
              {currentIndex + 1 >= exercises.length
                ? <><Swords size={15} style={{ verticalAlign: '-3px' }} /> До Boss Battle <ArrowRight size={15} style={{ verticalAlign: '-3px' }} /></>
                : <>Наступна <ArrowRight size={15} style={{ verticalAlign: '-3px' }} /></>}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
