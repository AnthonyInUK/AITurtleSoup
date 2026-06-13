// Death by AI — 囚徒困境生存模式

import { useState } from 'react'

const OUTCOME_LABELS = {
  both_cooperate: { label: '双方合作', color: '#4a9eff' },
  both_compete:   { label: '双方竞争', color: '#ff4a4a' },
  p1_defect:      { label: '背刺发生', color: '#f59e0b' },
  p2_defect:      { label: '背刺发生', color: '#f59e0b' },
}

export function DeathBoard({ gs, room, isP1, alreadyMoved, onMove, accent, judging }) {
  const ri = gs.current_round ?? 0
  const round = gs.rounds?.[ri]
  const prevRound = ri > 0 ? gs.rounds[ri - 1] : null
  const [choice, setChoice] = useState(null)   // "cooperate" | "compete"
  const [text, setText] = useState('')

  if (!round) return <LoadingRound accent={accent} />

  const myRole = isP1 ? 'p1' : 'p2'
  const theirRole = isP1 ? 'p2' : 'p1'
  const myAnswer   = round[`${myRole}_answer`]
  const theirAnswer = round[`${theirRole}_answer`]
  const myChoice   = round[`${myRole}_choice`]
  const theirChoice = round[`${theirRole}_choice`]
  const myVerdict  = round[`${myRole}_verdict`]
  const theirVerdict = round[`${theirRole}_verdict`]
  const theirName  = isP1 ? room?.p2_nickname : room?.p1_nickname

  const bothAnswered = round.p1_answer != null && round.p2_answer != null
  const bothJudged   = round.p1_verdict != null && round.p2_verdict != null
  const survived = (v) => v?.startsWith('存活')

  const handleSubmit = () => {
    if (!text.trim() || !choice || alreadyMoved) return
    onMove({ type: 'death', value: { choice, answer: text.trim() } })
    setText('')
  }

  const outcomeInfo = OUTCOME_LABELS[round.outcome]

  return (
    <div className="max-w-lg mx-auto space-y-5">

      {/* 上一轮摘要 */}
      {prevRound?.outcome && (
        <PrevRoundBar prev={prevRound} isP1={isP1} theirName={theirName} accent={accent} />
      )}

      {/* 轮次 */}
      <div className="text-center space-y-1">
        <span className="text-xs px-3 py-1 rounded-full" style={{ background: `${accent}22`, color: accent }}>
          第 {ri + 1} 轮 / 共 {gs.max_rounds} 轮
        </span>
        <div className="text-xs text-gray-600">Death by AI · 囚徒困境</div>
      </div>

      {/* 场景 */}
      <div className="rounded-2xl border p-6" style={{ borderColor: `${accent}44`, background: '#0d0808' }}>
        <div className="text-xs uppercase tracking-widest mb-3" style={{ color: accent }}>⚠ 生存场景</div>
        <div className="text-sm leading-relaxed text-gray-200">{round.scenario}</div>
      </div>

      {/* ── 未提交：选择 + 填写 ── */}
      {!alreadyMoved && (
        <div className="space-y-4">
          {/* 囚徒选择 */}
          <div>
            <div className="text-xs text-gray-500 mb-3">你的策略（对方看不到）</div>
            <div className="grid grid-cols-2 gap-3">
              <ChoiceButton
                label="🤝 合作"
                sub="分享方案，共同求生"
                selected={choice === 'cooperate'}
                color="#4a9eff"
                onClick={() => setChoice('cooperate')}
              />
              <ChoiceButton
                label="⚔️ 竞争"
                sub="单独行动，赢者生存"
                selected={choice === 'compete'}
                color="#ff4a4a"
                onClick={() => setChoice('compete')}
              />
            </div>
          </div>

          {/* 方案 */}
          <div>
            <label className="text-xs text-gray-500">你的应对方案</label>
            <textarea
              value={text}
              onChange={e => setText(e.target.value)}
              placeholder="详细描述你会怎么做…"
              rows={3}
              className="mt-2 w-full rounded-xl border border-white/10 bg-white/[0.03] text-sm text-gray-200 p-4 resize-none focus:outline-none focus:border-white/20 placeholder-gray-700"
              style={{ caretColor: accent }}
            />
          </div>

          <button
            onClick={handleSubmit}
            disabled={!text.trim() || !choice}
            className="w-full py-3 rounded-xl text-sm font-semibold transition-all disabled:opacity-30"
            style={{ background: accent, color: '#08080f' }}
          >
            {choice === 'cooperate' ? '🤝 提交合作方案' : choice === 'compete' ? '⚔️ 提交竞争方案' : '选择策略后提交'}
          </button>
        </div>
      )}

      {/* ── 已提交：显示自己的选择，隐藏对方 ── */}
      {alreadyMoved && !bothAnswered && (
        <>
          <MySubmitted myChoice={myChoice} myAnswer={myAnswer} accent={accent} />
          <div className="flex items-center justify-center gap-2 text-xs text-gray-600">
            <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
            等待 {theirName} 决策…
          </div>
        </>
      )}

      {/* ── 双方都提交，等待裁判 → 戏剧揭晓 ── */}
      {bothAnswered && !bothJudged && (
        <>
          <RevealChoices
            myChoice={myChoice} theirChoice={theirChoice}
            myAnswer={myAnswer} theirAnswer={theirAnswer}
            theirName={theirName} accent={accent} isP1={isP1}
          />
          {judging && (
            <div className="flex items-center justify-center gap-2 text-xs" style={{ color: accent }}>
              <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
              AI 正在裁决生死…
            </div>
          )}
        </>
      )}

      {/* ── 裁决结果 ── */}
      {bothJudged && (
        <>
          {outcomeInfo && (
            <div className="text-center text-xs py-1 rounded-full font-medium"
              style={{ background: `${outcomeInfo.color}18`, color: outcomeInfo.color }}>
              {outcomeInfo.label}
            </div>
          )}
          <div className="grid grid-cols-2 gap-4">
            <VerdictCard name="你" answer={myAnswer} choice={myChoice}
              verdict={myVerdict} survived={survived(myVerdict)} accent={accent} isYou />
            <VerdictCard name={theirName} answer={theirAnswer} choice={theirChoice}
              verdict={theirVerdict} survived={survived(theirVerdict)} accent={accent} isYou={false} />
          </div>
        </>
      )}

      <ScoreBar gs={gs} isP1={isP1} accent={accent} />
    </div>
  )
}

// ── 子组件 ────────────────────────────────────────────────────────────────────

function ChoiceButton({ label, sub, selected, color, onClick }) {
  return (
    <button
      onClick={onClick}
      className="rounded-xl border p-4 text-left transition-all"
      style={{
        borderColor: selected ? color : '#ffffff15',
        background: selected ? `${color}15` : 'transparent',
      }}
    >
      <div className="text-sm font-semibold mb-1" style={{ color: selected ? color : '#888' }}>{label}</div>
      <div className="text-xs text-gray-600">{sub}</div>
    </button>
  )
}

function MySubmitted({ myChoice, myAnswer, accent }) {
  const choiceColor = myChoice === 'cooperate' ? '#4a9eff' : '#ff4a4a'
  const choiceLabel = myChoice === 'cooperate' ? '🤝 合作' : '⚔️ 竞争'
  return (
    <div className="rounded-xl border p-4 space-y-2" style={{ borderColor: `${choiceColor}33`, background: `${choiceColor}08` }}>
      <div className="flex items-center gap-2">
        <span className="text-xs font-medium" style={{ color: choiceColor }}>{choiceLabel}</span>
        <span className="text-xs text-gray-600">· 你的选择已锁定</span>
      </div>
      <div className="text-sm text-gray-400">{myAnswer}</div>
    </div>
  )
}

function RevealChoices({ myChoice, theirChoice, myAnswer, theirAnswer, theirName, accent, isP1 }) {
  const myColor = myChoice === 'cooperate' ? '#4a9eff' : '#ff4a4a'
  const theirColor = theirChoice === 'cooperate' ? '#4a9eff' : '#ff4a4a'
  const myLabel = myChoice === 'cooperate' ? '🤝 合作' : '⚔️ 竞争'
  const theirLabel = theirChoice === 'cooperate' ? '🤝 合作' : '⚔️ 竞争'

  const betrayal = (myChoice === 'compete' && theirChoice === 'cooperate') ||
                   (myChoice === 'cooperate' && theirChoice === 'compete')

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-3">
        <div className="flex-1 rounded-xl border p-3 text-center"
          style={{ borderColor: `${myColor}44`, background: `${myColor}08` }}>
          <div className="text-xs text-gray-500 mb-1">你</div>
          <div className="text-sm font-bold" style={{ color: myColor }}>{myLabel}</div>
        </div>
        <div className="text-lg" style={{ color: betrayal ? '#f59e0b' : '#555' }}>
          {betrayal ? '⚡' : 'vs'}
        </div>
        <div className="flex-1 rounded-xl border p-3 text-center"
          style={{ borderColor: `${theirColor}44`, background: `${theirColor}08` }}>
          <div className="text-xs text-gray-500 mb-1">{theirName}</div>
          <div className="text-sm font-bold" style={{ color: theirColor }}>{theirLabel}</div>
        </div>
      </div>
      {/* 双方方案 */}
      <div className="grid grid-cols-2 gap-3">
        <div className="rounded-xl border border-white/8 p-3 bg-white/[0.02]">
          <div className="text-xs text-gray-600 mb-1">你的方案</div>
          <div className="text-xs text-gray-400 leading-relaxed">{myAnswer}</div>
        </div>
        <div className="rounded-xl border border-white/8 p-3 bg-white/[0.02]">
          <div className="text-xs text-gray-600 mb-1">{theirName} 的方案</div>
          <div className="text-xs text-gray-400 leading-relaxed">{theirAnswer}</div>
        </div>
      </div>
    </div>
  )
}

function VerdictCard({ name, answer, choice, verdict, survived, accent, isYou }) {
  const color = survived ? '#6bcf6b' : '#ff4a4a'
  const choiceColor = choice === 'cooperate' ? '#4a9eff' : '#ff4a4a'
  const choiceLabel = choice === 'cooperate' ? '🤝 合作' : '⚔️ 竞争'
  return (
    <div className="rounded-xl border p-4 space-y-2"
      style={{ borderColor: `${color}44`, background: `${color}08` }}>
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium" style={{ color: isYou ? accent : '#888' }}>{name}</span>
        <span className="text-xs" style={{ color: choiceColor }}>{choiceLabel}</span>
      </div>
      {answer && <div className="text-xs text-gray-500 line-clamp-3 leading-relaxed">{answer}</div>}
      <div className="text-sm font-bold" style={{ color }}>{survived ? '✓ 存活' : '✗ 淘汰'}</div>
      {verdict && (
        <div className="text-xs leading-relaxed" style={{ color: `${color}cc` }}>
          {verdict.replace(/^(存活|淘汰)[：:]\s*/, '')}
        </div>
      )}
    </div>
  )
}

function PrevRoundBar({ prev, isP1, theirName, accent }) {
  const myRole = isP1 ? 'p1' : 'p2'
  const theirRole = isP1 ? 'p2' : 'p1'
  const myV = prev[`${myRole}_verdict`]
  const theirV = prev[`${theirRole}_verdict`]
  const survived = (v) => v?.startsWith('存活')
  const outcomeInfo = OUTCOME_LABELS[prev.outcome]
  return (
    <div className="rounded-xl px-4 py-2.5 text-xs space-y-1 border border-white/5 bg-white/[0.02]">
      <div className="flex items-center justify-between">
        <span className="text-gray-500">上一轮</span>
        {outcomeInfo && <span style={{ color: outcomeInfo.color }}>{outcomeInfo.label}</span>}
      </div>
      <div className="flex gap-4">
        <span style={{ color: survived(myV) ? '#6bcf6b' : '#ff6b6b' }}>
          你：{survived(myV) ? '✓ 存活' : '✗ 淘汰'}
        </span>
        <span style={{ color: survived(theirV) ? '#6bcf6b' : '#ff6b6b' }}>
          {theirName}：{survived(theirV) ? '✓ 存活' : '✗ 淘汰'}
        </span>
      </div>
    </div>
  )
}

function ScoreBar({ gs, isP1, accent }) {
  const myScore = isP1 ? gs.scores.p1 : gs.scores.p2
  const theirScore = isP1 ? gs.scores.p2 : gs.scores.p1
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs text-gray-600">
        <span>你存活 {myScore} 次</span>
        <span>对方 {theirScore} 次</span>
      </div>
      <div className="h-1.5 rounded-full bg-white/5">
        <div className="h-full rounded-full transition-all duration-500"
          style={{ width: `${(myScore / gs.max_rounds) * 100}%`, background: accent }} />
      </div>
    </div>
  )
}

function LoadingRound({ accent }) {
  return (
    <div className="flex flex-col items-center justify-center h-40 gap-3">
      <div className="w-6 h-6 rounded-full border-2 border-t-transparent animate-spin" style={{ borderColor: accent }} />
      <div className="text-xs text-gray-600">生成场景中…</div>
    </div>
  )
}
