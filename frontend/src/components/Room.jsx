import { useState, useEffect } from 'react'
import { useRoom } from '../hooks/useRoom'
import { api } from '../api'
import { CasualBoard } from '../modes/CasualBoard'
import { PredictBoard } from '../modes/PredictBoard'
import { DeathBoard } from '../modes/DeathBoard'
import { ImposterBoard } from '../modes/ImposterBoard'
import { TurtleSoupBoard } from '../modes/TurtleSoupBoard'
import { ResultCard } from './ResultCard'

const BOARDS = {
  casual:      CasualBoard,
  predict:     PredictBoard,
  death_by_ai: DeathBoard,
  imposter:    ImposterBoard,
  turtle_soup: TurtleSoupBoard,
}

const ACCENT = {
  casual:      '#4a9eff',
  predict:     '#9b59ff',
  death_by_ai: '#ff4a4a',
  imposter:    '#10b981',
  turtle_soup: '#f59e0b',
}

const MODE_NAMES = {
  casual:      '道德积分',
  predict:     '预测对方',
  death_by_ai: 'Death by AI',
  imposter:    '卧底',
  turtle_soup: '海龟汤',
}

// ── 推荐下一个模式 ─────────────────────────────────────────────────────────────

const MODE_EMOJI = { casual: '⚖️', predict: '🔮', death_by_ai: '💀', imposter: '🎭', turtle_soup: '🐢' }

function getRecommendation(gs, room, userId) {
  if (!gs) return null
  const rounds = gs.rounds || []

  if (gs.mode === 'casual') {
    const matches = rounds.filter(r => r.result === 'match').length
    const total = gs.max_rounds
    if (matches >= Math.ceil(total * 0.57)) {
      return { mode: 'predict', color: '#9b59ff',
        reason: `你们 ${matches}/${total} 道想法一致，已经很懂彼此——`,
        pitch: '来验证你的预判力' }
    } else {
      return { mode: 'imposter', color: '#10b981',
        reason: `有 ${total - matches} 道题立场相反，分歧才有趣——`,
        pitch: '试试互相欺骗' }
    }
  }

  if (gs.mode === 'predict') {
    const myRole = room?.p1_id === userId ? 'p1' : 'p2'
    const myRounds = rounds.filter(r => (r.answerer === 'p1' ? 'p2' : 'p1') === myRole)
    const correct = myRounds.filter(r => r.result === 'correct').length
    if (correct >= Math.ceil(myRounds.length * 0.6)) {
      return { mode: 'death_by_ai', color: '#ff4a4a',
        reason: '预判很准，心有灵犀——',
        pitch: '来一起面对极端考验' }
    } else {
      return { mode: 'casual', color: '#4a9eff',
        reason: '还需要更了解对方——',
        pitch: '回到起点重新认识' }
    }
  }

  if (gs.mode === 'death_by_ai') {
    if (gs.scores.p1 + gs.scores.p2 >= gs.max_rounds) {
      return { mode: 'imposter', color: '#10b981',
        reason: '你们都很机智，善于临场应对——',
        pitch: '来互相欺骗试试' }
    } else {
      return { mode: 'predict', color: '#9b59ff',
        reason: '先读懂对方，再共同面对危机——',
        pitch: '练习预判对方' }
    }
  }

  if (gs.mode === 'imposter') {
    return { mode: 'turtle_soup', color: '#f59e0b',
      reason: '已经能互相欺骗了——',
      pitch: '来一起破解真相' }
  }

  if (gs.mode === 'turtle_soup') {
    return { mode: 'casual', color: '#4a9eff',
      reason: '推理完了，回头看看——',
      pitch: '你们价值观有多像？' }
  }

  return null
}

export function Room({ roomId, userId, nickname, onBack, onEnterRoom }) {
  const { room, loading } = useRoom(roomId, userId)
  const [moved, setMoved] = useState(false)

  // Join room on mount
  useEffect(() => {
    if (roomId && userId) {
      api.joinRoom(roomId, userId, nickname).catch(() => {})
    }
  }, [roomId])

  const gs = room?.game_state
  const mode = gs?.mode || room?.game_mode || 'casual'
  const ri = gs?.current_round ?? 0

  // Reset moved state when round advances — must be before any early return
  useEffect(() => { setMoved(false) }, [ri])

  if (loading) return (
    <div className="flex items-center justify-center h-full text-gray-500 text-sm">
      加载中…
    </div>
  )

  const accent = ACCENT[mode] || '#4a9eff'
  const isP1 = userId === room?.p1_id
  const p2Ready = !!room?.p2_id
  const vsAi = room?.p2_id === '__ai__'
  const isDone = gs?.status === 'done'

  const handleMove = async (move) => {
    if (moved) return
    setMoved(true)
    await api.submitMove(roomId, userId, move)
  }

  // Check if current player already moved this round
  const currentRound = gs?.rounds?.[ri]
  const alreadyMoved = currentRound && (
    mode === 'casual' || mode === 'predict'
      ? (isP1 ? currentRound.p1_choice != null : currentRound.p2_choice != null)
      : mode === 'death_by_ai'
        ? (isP1 ? currentRound.p1_answer != null : currentRound.p2_answer != null)
        : mode === 'imposter'
          ? currentRound.type === 'imposter_clue'
            ? (isP1 ? currentRound.p1_clue != null : currentRound.p2_clue != null)
            : (isP1 ? currentRound.p1_guess != null : currentRound.p2_guess != null)
          : mode === 'turtle_soup'
            ? currentRound.type === 'turtle_question'
              ? (isP1 ? currentRound.p1_q != null : currentRound.p2_q != null)
              : (isP1 ? currentRound.p1_guess != null : currentRound.p2_guess != null)
            : false
  )

  const Board = BOARDS[mode]
  const inviteLink = `${window.location.origin}/?room=${roomId}`

  return (
    <div className="flex flex-col h-full">

      {/* Header */}
      <div className="flex items-center gap-4 px-6 py-3 border-b border-white/5">
        <button onClick={onBack} className="text-gray-600 hover:text-gray-400 text-sm transition-colors">
          ← 返回
        </button>
        <div className="flex items-center gap-2">
          <span className="text-xs px-2 py-0.5 rounded" style={{ background: `${accent}22`, color: accent }}>
            {MODE_NAMES[mode]}
          </span>
          {gs && (
            <span className="text-xs text-gray-600">
              第 {ri + 1} / {gs.max_rounds} 轮
            </span>
          )}
        </div>
        <div className="flex-1" />
        {/* Players */}
        <div className="flex items-center gap-2">
          <PlayerChip name={room?.p1_nickname} isYou={isP1} accent={accent} />
          <span className="text-gray-700 text-xs">vs</span>
          {p2Ready
            ? <PlayerChip name={room?.p2_nickname} isYou={!isP1} accent={accent} isAi={vsAi} />
            : <WaitingChip />}
        </div>
        {/* Scores */}
        {gs && p2Ready && (
          <div className="flex items-center gap-3 ml-2">
            <Score name={isP1 ? 'You' : room?.p1_nickname} val={gs.scores.p1} accent={accent} isYou={isP1} />
            <Score name={!isP1 ? 'You' : room?.p2_nickname} val={gs.scores.p2} accent={accent} isYou={!isP1} />
          </div>
        )}
      </div>

      {/* Main */}
      <div className="flex-1 overflow-auto p-6">
        {!p2Ready && !vsAi ? (
          <WaitingForPlayer inviteLink={inviteLink} accent={accent} />
        ) : isDone ? (
          <GameOver gs={gs} room={room} isP1={isP1} accent={accent} onBack={onBack}
            userId={userId} nickname={nickname} onEnterRoom={onEnterRoom} roomId={roomId} />
        ) : !gs ? (
          <div className="text-gray-500 text-sm text-center mt-20">准备中…</div>
        ) : (
          <Board
            gs={gs}
            room={room}
            isP1={isP1}
            alreadyMoved={alreadyMoved || moved}
            onMove={handleMove}
            accent={accent}
            judging={room.status === 'judging'}
          />
        )}
      </div>
    </div>
  )
}

function PlayerChip({ name, isYou, accent, isAi }) {
  if (isAi) {
    return (
      <span className="text-xs px-2 py-1 rounded-lg font-medium" style={{ background: '#2a1a3e', color: '#a855f7' }}>
        🤖 AI
      </span>
    )
  }
  return (
    <span
      className="text-xs px-2 py-1 rounded-lg font-medium"
      style={isYou ? { background: `${accent}22`, color: accent } : { background: '#1a1a2e', color: '#666' }}
    >
      {name}{isYou ? ' (你)' : ''}
    </span>
  )
}

function WaitingChip() {
  return (
    <span className="text-xs px-2 py-1 rounded-lg border border-dashed border-gray-700 text-gray-600 animate-pulse">
      等待中…
    </span>
  )
}

function Score({ name, val, accent, isYou }) {
  return (
    <div className="text-center">
      <div className="text-lg font-bold" style={{ color: isYou ? accent : '#555' }}>{val}</div>
      <div className="text-[10px] text-gray-600">{isYou ? '你' : name}</div>
    </div>
  )
}

function WaitingForPlayer({ inviteLink, accent }) {
  const [copied, setCopied] = useState(false)
  const copy = () => {
    navigator.clipboard.writeText(inviteLink).catch(() => {})
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }
  return (
    <div className="flex flex-col items-center justify-center h-full gap-6">
      <div className="w-8 h-8 rounded-full border-2 border-t-transparent animate-spin" style={{ borderColor: accent }} />
      <div className="text-center">
        <div className="text-sm text-gray-400 mb-1">等待对方加入</div>
        <div className="text-xs text-gray-600">把链接发给对方，游戏自动开始</div>
      </div>
      <div className="w-full max-w-sm">
        <div
          onClick={copy}
          className="text-xs px-4 py-3 rounded-xl border border-white/10 cursor-pointer hover:border-white/20 transition-colors text-center break-all"
          style={{ color: copied ? accent : '#666', background: '#111118' }}
        >
          {copied ? '已复制 ✓' : inviteLink}
        </div>
        <button
          onClick={copy}
          className="w-full mt-3 py-2.5 rounded-xl text-sm font-semibold transition-all"
          style={{ background: accent, color: '#08080f' }}
        >
          {copied ? '已复制' : '复制邀请链接'}
        </button>
      </div>
    </div>
  )
}

function GameOver({ gs, room, isP1, accent, onBack, userId, nickname, onEnterRoom, roomId }) {
  const myScore = isP1 ? gs.scores.p1 : gs.scores.p2
  const theirScore = isP1 ? gs.scores.p2 : gs.scores.p1
  const theirName = isP1 ? room?.p2_nickname : room?.p1_nickname
  const [starting, setStarting] = useState(false)

  const rec = getRecommendation(gs, room, userId)

  let verdict = ''
  if (gs.mode === 'casual') {
    const matches = gs.rounds.filter(r => r.result === 'match').length
    verdict = matches === gs.max_rounds ? '完全同频！你们是同一种人。'
      : matches === 0 ? '截然不同。但这才有意思。'
      : `${matches} / ${gs.max_rounds} 道题想法一致。`
  } else if (gs.mode === 'predict') {
    verdict = myScore > theirScore ? '你更懂对方。' : myScore < theirScore ? '对方更懂你。' : '势均力敌。'
  } else if (gs.mode === 'death_by_ai') {
    verdict = `你存活 ${myScore} 次，${theirName} 存活 ${theirScore} 次。`
  } else if (gs.mode === 'turtle_soup') {
    const guessRound = gs.rounds?.find(r => r.type === 'turtle_guess')
    if (guessRound) {
      const p1s = isP1 ? guessRound.p1_score : guessRound.p2_score
      const p2s = isP1 ? guessRound.p2_score : guessRound.p1_score
      verdict = p1s > p2s ? `你猜中了 ${p1s} 分，比对方更接近真相。`
              : p1s < p2s ? `对方猜中了 ${p2s} 分，比你更接近真相。`
              : `双方都猜了 ${p1s} 分，势均力敌。`
    }
  } else if (gs.mode === 'imposter' && gs.final_verdict) {
    const v = gs.final_verdict
    verdict = v.imposter_wins
      ? `卧底 ${v.imposter_name} 成功猜出真词「${v.real_word}」，逆天翻盘！`
      : `${v.normal_name} 成功识破卧底！真词是「${v.real_word}」，卧底的词是「${v.fake_word}」。`
  }

  const handleStartRec = async () => {
    if (!rec || starting) return
    setStarting(true)
    try {
      const vsAi = room?.p2_id === '__ai__'
      const newRoom = await api.createRoom(userId, nickname, room?.topic || '生活', rec.mode, vsAi)
      if (newRoom?.room_id && onEnterRoom) onEnterRoom(newRoom.room_id)
    } catch (e) {
      setStarting(false)
    }
  }

  return (
    <div className="max-w-lg mx-auto">
      {/* Final score */}
      <div className="rounded-2xl border border-white/10 p-8 mb-6 text-center" style={{ background: `${accent}08` }}>
        <div className="text-xs text-gray-500 mb-4 uppercase tracking-wider">对局结束</div>
        {gs.mode !== 'imposter' && (
          <div className="flex items-center justify-center gap-8 mb-4">
            <div>
              <div className="text-4xl font-bold mb-1" style={{ color: accent }}>{myScore}</div>
              <div className="text-xs text-gray-500">你</div>
            </div>
            <div className="text-2xl text-gray-700">:</div>
            <div>
              <div className="text-4xl font-bold mb-1 text-gray-500">{theirScore}</div>
              <div className="text-xs text-gray-500">{theirName}</div>
            </div>
          </div>
        )}
        <div className="text-sm text-gray-300">{verdict}</div>
      </div>

      {/* 结果卡 — 关系类型 + 分享 */}
      <ResultCard roomId={roomId} room={room} gs={gs} />

      {/* AI comment for imposter */}
      {gs.final_verdict?.ai_comment && (
        <div className="rounded-xl border border-white/10 p-5 mb-6" style={{ borderLeftColor: accent, borderLeftWidth: 3 }}>
          <div className="text-xs mb-2" style={{ color: accent }}>AI 点评</div>
          <div className="text-sm text-gray-300 leading-relaxed">{gs.final_verdict.ai_comment}</div>
        </div>
      )}

      {/* Round summary */}
      <div className="space-y-3 mb-6">
        {gs.rounds.map((r, i) => (
          <RoundSummary key={i} round={r} idx={i} gs={gs} room={room} isP1={isP1} accent={accent} />
        ))}
      </div>

      {/* 推荐下一个模式 */}
      {rec && onEnterRoom && (
        <div
          className="rounded-2xl border p-5 mb-3 cursor-pointer transition-all hover:border-opacity-60"
          style={{ borderColor: `${rec.color}40`, background: `${rec.color}08` }}
          onClick={handleStartRec}
        >
          <div className="flex items-center justify-between">
            <div>
              <div className="text-xs mb-1" style={{ color: rec.color }}>
                {MODE_EMOJI[rec.mode]} 推荐下一局 · {MODE_NAMES[rec.mode]}
              </div>
              <div className="text-sm text-gray-400">{rec.reason}</div>
              <div className="text-sm font-semibold text-gray-200 mt-0.5">{rec.pitch}</div>
            </div>
            <div
              className="shrink-0 ml-4 w-8 h-8 rounded-full flex items-center justify-center text-sm"
              style={{ background: `${rec.color}22`, color: rec.color }}
            >
              {starting ? '…' : '→'}
            </div>
          </div>
        </div>
      )}

      <button
        onClick={onBack}
        className="w-full py-3 rounded-xl text-sm font-semibold transition-all"
        style={{ background: rec ? 'transparent' : accent, color: rec ? '#555' : '#08080f',
          border: rec ? '1px solid #ffffff10' : 'none' }}
      >
        {rec ? '返回大厅' : '再来一局'}
      </button>
    </div>
  )
}

function RoundSummary({ round, idx, gs, room, isP1, accent }) {
  const p1n = room?.p1_nickname
  const p2n = room?.p2_nickname

  if (round.type === 'casual') {
    const same = round.result === 'match'
    return (
      <div className="flex items-center gap-3 text-xs py-2 border-b border-white/5">
        <span className="text-gray-600 w-8">第{idx + 1}轮</span>
        <span className="flex-1 text-gray-400 truncate">{round.question}</span>
        <span style={{ color: same ? '#6bcf6b' : '#ff6b6b' }}>{same ? '💫 同' : '⚡ 异'}</span>
      </div>
    )
  }
  if (round.type === 'predict') {
    return (
      <div className="flex items-center gap-3 text-xs py-2 border-b border-white/5">
        <span className="text-gray-600 w-8">第{idx + 1}轮</span>
        <span className="flex-1 text-gray-400 truncate">{round.question}</span>
        <span style={{ color: round.result === 'correct' ? '#6bcf6b' : '#ff6b6b' }}>
          {round.result === 'correct' ? '✓ 猜对' : '✗ 猜错'}
        </span>
      </div>
    )
  }
  if (round.type === 'death_by_ai') {
    return (
      <div className="text-xs py-2 border-b border-white/5 space-y-1">
        <div className="flex items-center gap-2">
          <span className="text-gray-600">第{idx + 1}轮</span>
          <span className="text-gray-400 truncate">{round.scenario}</span>
        </div>
        <div className="flex gap-4 pl-10">
          <span style={{ color: round.p1_verdict?.startsWith('存活') ? '#6bcf6b' : '#ff6b6b' }}>
            {p1n}: {round.p1_verdict?.slice(0, 8)}
          </span>
          <span style={{ color: round.p2_verdict?.startsWith('存活') ? '#6bcf6b' : '#ff6b6b' }}>
            {p2n}: {round.p2_verdict?.slice(0, 8)}
          </span>
        </div>
      </div>
    )
  }
  if (round.type === 'imposter_clue') {
    return (
      <div className="flex items-center gap-3 text-xs py-2 border-b border-white/5">
        <span className="text-gray-600 w-8">线索{idx + 1}</span>
        <span style={{ color: accent }}>{p1n}: 「{round.p1_clue}」</span>
        <span className="text-gray-600">{p2n}: 「{round.p2_clue}」</span>
      </div>
    )
  }
  return null
}
