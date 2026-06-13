// 海龟汤 — 横向思维推理模式
import { useState } from 'react'

const QUESTION_ROUNDS = 5

export function TurtleSoupBoard({ gs, room, isP1, alreadyMoved, onMove, accent, judging }) {
  const ri = gs.current_round ?? 0
  const round = gs.rounds?.[ri]
  const [text, setText] = useState('')

  if (!round) return <Loading accent={accent} />

  const myRole   = isP1 ? 'p1' : 'p2'
  const theirRole = isP1 ? 'p2' : 'p1'
  const theirName = isP1 ? room?.p2_nickname : room?.p1_nickname
  const isQuestion = round.type === 'turtle_question'
  const isGuess    = round.type === 'turtle_guess'

  const myQ       = round[`${myRole}_q`]
  const theirQ    = round[`${theirRole}_q`]
  const myA       = round[`${myRole}_a`]
  const theirA    = round[`${theirRole}_a`]
  const myGuess   = round[`${myRole}_guess`]
  const myScore   = round[`${myRole}_score`]
  const myFb      = round[`${myRole}_feedback`]
  const theirScore = round[`${theirRole}_score`]
  const theirFb   = round[`${theirRole}_feedback`]
  const revealed  = round.reveal

  const bothAnswered = isQuestion
    ? round.p1_q != null && round.p2_q != null
    : round.p1_guess != null && round.p2_guess != null

  const handleSubmit = () => {
    if (!text.trim() || alreadyMoved) return
    onMove(text.trim())
    setText('')
  }

  const qaLog = round.qa_log || []

  return (
    <div className="max-w-lg mx-auto space-y-4">

      {/* 轮次标记 */}
      <div className="text-center">
        <span className="text-xs px-3 py-1 rounded-full"
          style={{ background: `${accent}22`, color: accent }}>
          {isQuestion
            ? `第 ${(round.round_num ?? ri) + 1} 次提问 / 共 ${QUESTION_ROUNDS} 次`
            : '最终猜题'}
        </span>
      </div>

      {/* 场景卡 */}
      <div className="rounded-2xl border p-5" style={{ borderColor: `${accent}44`, background: '#0c0c18' }}>
        <div className="text-xs uppercase tracking-widest mb-2" style={{ color: accent }}>🐢 表面故事</div>
        <div className="text-sm leading-relaxed text-gray-200">{round.scenario}</div>
      </div>

      {/* 问答历史 */}
      {qaLog.length > 0 && (
        <div className="space-y-2">
          {qaLog.map((qa, i) => (
            <div key={i} className="rounded-xl border border-white/5 bg-white/[0.02] p-3 space-y-1.5 text-xs">
              <div className="text-gray-500">第 {i + 1} 轮问答</div>
              <QARow name="你" q={isP1 ? qa.p1_q : qa.p2_q} a={isP1 ? qa.p1_a : qa.p2_a} accent={accent} />
              <QARow name={theirName} q={isP1 ? qa.p2_q : qa.p1_q} a={isP1 ? qa.p2_a : qa.p1_a} />
            </div>
          ))}
        </div>
      )}

      {/* ── 当前轮：未提交 ── */}
      {!alreadyMoved && (
        <div className="space-y-3">
          <label className="text-xs text-gray-500">
            {isQuestion ? '你的问题（只能用「是/否」回答的封闭式问题）' : '你对完整真相的猜测'}
          </label>
          <textarea
            value={text}
            onChange={e => setText(e.target.value)}
            placeholder={isQuestion ? '例：他是不是独自一人？' : '我认为真相是……'}
            rows={isGuess ? 4 : 2}
            className="w-full rounded-xl border border-white/10 bg-white/[0.03] text-sm text-gray-200 p-4 resize-none focus:outline-none focus:border-white/20 placeholder-gray-700"
            style={{ caretColor: accent }}
          />
          <button
            onClick={handleSubmit}
            disabled={!text.trim()}
            className="w-full py-3 rounded-xl text-sm font-semibold transition-all disabled:opacity-30"
            style={{ background: accent, color: '#08080f' }}
          >
            {isQuestion ? '提交问题' : '提交猜测'}
          </button>
        </div>
      )}

      {/* ── 已提交，等对方 ── */}
      {alreadyMoved && !bothAnswered && (
        <div className="space-y-3">
          <div className="rounded-xl border border-white/8 bg-white/[0.02] p-4 text-sm text-gray-400">
            {isQuestion ? `你的问题：${myQ}` : `你的猜测：${myGuess}`}
          </div>
          <div className="flex items-center justify-center gap-2 text-xs text-gray-600">
            <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
            等待 {theirName}…
          </div>
        </div>
      )}

      {/* ── 双方都提交了，等 AI ── */}
      {bothAnswered && !myA && !revealed && isQuestion && (
        <>
          <div className="rounded-xl border border-white/8 bg-white/[0.02] p-3 text-xs space-y-1">
            <div className="text-gray-500">你：{myQ}</div>
            <div className="text-gray-600">{theirName}：{theirQ}</div>
          </div>
          {judging && (
            <div className="flex items-center justify-center gap-2 text-xs" style={{ color: accent }}>
              <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
              AI 正在回答…
            </div>
          )}
        </>
      )}

      {/* ── AI 回答出来了（问答轮） ── */}
      {myA && isQuestion && (
        <div className="rounded-xl border p-4 space-y-2 text-sm" style={{ borderColor: `${accent}30`, background: `${accent}08` }}>
          <QARow name="你" q={myQ} a={myA} accent={accent} />
          <QARow name={theirName} q={theirQ} a={theirA} />
        </div>
      )}

      {/* ── 猜题轮揭晓 ── */}
      {isGuess && revealed && (
        <div className="space-y-3">
          {/* 真相揭晓 */}
          <div className="rounded-xl border p-4" style={{ borderColor: `${accent}44`, background: `${accent}08` }}>
            <div className="text-xs mb-2" style={{ color: accent }}>✦ 完整真相</div>
            <div className="text-sm text-gray-300 leading-relaxed">{round.full_story}</div>
          </div>
          {/* 双方评分 */}
          <div className="grid grid-cols-2 gap-3">
            <ScoreCard name="你" score={myScore} feedback={myFb} accent={accent} isYou />
            <ScoreCard name={theirName} score={theirScore} feedback={theirFb} accent={accent} />
          </div>
        </div>
      )}

      {/* 等待猜题轮 AI 评分 */}
      {isGuess && !revealed && bothAnswered && judging && (
        <div className="flex items-center justify-center gap-2 text-xs" style={{ color: accent }}>
          <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
          AI 正在评分…
        </div>
      )}

      {/* 分数条 */}
      <ScoreBar gs={gs} isP1={isP1} accent={accent} />
    </div>
  )
}

// ── 子组件 ────────────────────────────────────────────────────────────────────

function QARow({ name, q, a, accent }) {
  const answerColor = a === '是' ? '#6bcf6b' : a === '否' ? '#ff6b6b' : '#888'
  return (
    <div className="flex items-start gap-2">
      <span className="text-gray-600 shrink-0 w-14 truncate">{name}：</span>
      <span className="text-gray-400 flex-1">{q}</span>
      {a && <span className="shrink-0 font-medium" style={{ color: answerColor }}>→ {a}</span>}
    </div>
  )
}

function ScoreCard({ name, score, feedback, accent, isYou }) {
  const pct = score ?? 0
  const color = pct >= 60 ? '#6bcf6b' : pct >= 40 ? '#f59e0b' : '#ff6b6b'
  return (
    <div className="rounded-xl border p-4 space-y-2 text-center"
      style={{ borderColor: `${color}44`, background: `${color}08` }}>
      <div className="text-xs" style={{ color: isYou ? accent : '#888' }}>{name}</div>
      <div className="text-3xl font-bold" style={{ color }}>{pct}</div>
      <div className="text-xs text-gray-500">/ 100</div>
      {feedback && <div className="text-xs text-gray-500 leading-relaxed">{feedback}</div>}
    </div>
  )
}

function ScoreBar({ gs, isP1, accent }) {
  const myScore    = isP1 ? gs.scores.p1 : gs.scores.p2
  const theirScore = isP1 ? gs.scores.p2 : gs.scores.p1
  return (
    <div className="space-y-1 pt-2">
      <div className="flex justify-between text-xs text-gray-600">
        <span>你 {myScore} 分</span>
        <span>对方 {theirScore} 分</span>
      </div>
      <div className="h-1.5 rounded-full bg-white/5">
        <div className="h-full rounded-full transition-all duration-500"
          style={{ width: `${(myScore / gs.max_rounds) * 100}%`, background: accent }} />
      </div>
    </div>
  )
}

function Loading({ accent }) {
  return (
    <div className="flex flex-col items-center justify-center h-40 gap-3">
      <div className="w-6 h-6 rounded-full border-2 border-t-transparent animate-spin" style={{ borderColor: accent }} />
      <div className="text-xs text-gray-600">生成题目中…</div>
    </div>
  )
}
