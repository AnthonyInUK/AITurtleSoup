// 卧底 — each player has a secret word (one is slightly different)
// 3 clue rounds → 1 final guess round

import { useState } from 'react'

export function ImposterBoard({ gs, room, isP1, alreadyMoved, onMove, accent, judging }) {
  const ri = gs.current_round ?? 0
  const round = gs.rounds?.[ri]
  const [text, setText] = useState('')

  if (!round) return <LoadingRound accent={accent} />

  const myWord = isP1 ? gs.p1_word : gs.p2_word
  const theirName = isP1 ? room?.p2_nickname : room?.p1_nickname

  const isGuessRound = round.type === 'imposter_guess'
  const isClueRound = round.type === 'imposter_clue'

  // Current round fields
  const myValue = isClueRound
    ? (isP1 ? round.p1_clue : round.p2_clue)
    : (isP1 ? round.p1_guess : round.p2_guess)
  const theirValue = isClueRound
    ? (isP1 ? round.p2_clue : round.p1_clue)
    : (isP1 ? round.p2_guess : round.p1_guess)

  const bothAnswered = round.p1_clue != null && round.p2_clue != null ||
    round.p1_guess != null && round.p2_guess != null

  const handleSubmit = () => {
    if (!text.trim() || alreadyMoved) return
    const type = isGuessRound ? 'guess' : 'clue'
    onMove({ type, value: text.trim() })
    setText('')
  }

  return (
    <div className="max-w-lg mx-auto space-y-6">
      {/* Header */}
      <div className="text-center space-y-1">
        <span className="text-xs px-3 py-1 rounded-full" style={{ background: `${accent}22`, color: accent }}>
          {isGuessRound ? '最终猜词轮' : `线索 ${ri + 1} / ${gs.max_rounds - 1}`}
        </span>
        <div className="text-xs text-gray-600">卧底</div>
      </div>

      {/* My word card */}
      <div
        className="rounded-2xl border p-5 text-center relative overflow-hidden"
        style={{ borderColor: `${accent}44`, background: `${accent}0a` }}
      >
        <div className="text-xs text-gray-500 mb-2 uppercase tracking-wider">你的词</div>
        <div className="text-2xl font-bold" style={{ color: accent }}>{myWord || '???'}</div>
        <div className="text-xs text-gray-600 mt-2">
          {isGuessRound
            ? '根据对方给的线索，猜出「真正的词」是什么'
            : '根据这个词给出一个线索，既要让对方明白，又不能太直接'}
        </div>
      </div>

      {/* Clue history */}
      {ri > 0 && (
        <PastClues gs={gs} room={room} isP1={isP1} accent={accent} currentRound={ri} />
      )}

      {/* Input */}
      {!alreadyMoved ? (
        <div className="space-y-3">
          <label className="text-xs text-gray-500">
            {isGuessRound ? '你认为真正的词是：' : `第 ${ri + 1} 条线索词：`}
          </label>
          <div className="flex gap-2">
            <input
              type="text"
              value={text}
              onChange={e => setText(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleSubmit()}
              placeholder={isGuessRound ? '输入你猜的词…' : '一个词…'}
              className="flex-1 rounded-xl border border-white/10 bg-white/[0.03] text-sm text-gray-200 px-4 py-3 focus:outline-none focus:border-white/20 placeholder-gray-700"
              style={{ caretColor: accent }}
            />
            <button
              onClick={handleSubmit}
              disabled={!text.trim()}
              className="px-5 py-3 rounded-xl text-sm font-semibold disabled:opacity-30 transition-all"
              style={{ background: accent, color: '#08080f' }}
            >
              提交
            </button>
          </div>
        </div>
      ) : (
        <div
          className="rounded-xl border p-4"
          style={{ borderColor: `${accent}33`, background: `${accent}08` }}
        >
          <div className="text-xs mb-1" style={{ color: accent }}>
            {isGuessRound ? '你的猜词' : '你的线索'}
          </div>
          <div className="text-sm text-gray-300">{myValue || '已提交…'}</div>
        </div>
      )}

      {/* Both clues reveal */}
      {bothAnswered && isClueRound && !judging && (
        <div className="grid grid-cols-2 gap-4">
          <ClueReveal label="你的线索" value={isP1 ? round.p1_clue : round.p2_clue} accent={accent} isYou />
          <ClueReveal label={`${theirName} 的线索`} value={isP1 ? round.p2_clue : round.p1_clue} accent={accent} isYou={false} />
        </div>
      )}

      {/* Waiting state */}
      {alreadyMoved && !bothAnswered && !judging && (
        <div className="flex items-center justify-center gap-2 text-xs text-gray-600">
          <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
          等待 {theirName}…
        </div>
      )}

      {judging && (
        <div className="flex items-center justify-center gap-2 text-xs" style={{ color: accent }}>
          <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
          {isGuessRound ? 'AI 揭晓真相…' : 'AI 生成下一轮…'}
        </div>
      )}
    </div>
  )
}

function PastClues({ gs, room, isP1, accent, currentRound }) {
  const pastClueRounds = gs.rounds.slice(0, currentRound).filter(r => r.type === 'imposter_clue')
  if (pastClueRounds.length === 0) return null

  const myName = isP1 ? room?.p1_nickname : room?.p2_nickname
  const theirName = isP1 ? room?.p2_nickname : room?.p1_nickname

  return (
    <div className="rounded-xl border border-white/5 p-4 bg-white/[0.02]">
      <div className="text-xs text-gray-600 mb-3 uppercase tracking-wider">已给出的线索</div>
      <div className="space-y-2">
        {pastClueRounds.map((r, i) => (
          <div key={i} className="flex items-center gap-3 text-xs">
            <span className="text-gray-700 w-10">线索{i + 1}</span>
            <span style={{ color: accent }} className="flex-1">
              {myName}: 「{isP1 ? r.p1_clue : r.p2_clue}」
            </span>
            <span className="text-gray-600">
              {theirName}: 「{isP1 ? r.p2_clue : r.p1_clue}」
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

function ClueReveal({ label, value, accent, isYou }) {
  return (
    <div
      className="rounded-xl border p-4 text-center"
      style={{
        borderColor: isYou ? `${accent}44` : '#2a2a3a',
        background: isYou ? `${accent}0a` : '#111118'
      }}
    >
      <div className="text-xs mb-2" style={{ color: isYou ? accent : '#666' }}>{label}</div>
      <div className="text-lg font-bold" style={{ color: isYou ? accent : '#888' }}>
        「{value}」
      </div>
    </div>
  )
}

function LoadingRound({ accent }) {
  return (
    <div className="flex flex-col items-center justify-center h-40 gap-3">
      <div className="w-6 h-6 rounded-full border-2 border-t-transparent animate-spin" style={{ borderColor: accent }} />
      <div className="text-xs text-gray-600">准备中…</div>
    </div>
  )
}
