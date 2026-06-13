// 道德积分 — A/B choice, both answers reveal simultaneously

export function CasualBoard({ gs, room, isP1, alreadyMoved, onMove, accent, judging }) {
  const ri = gs.current_round ?? 0
  const round = gs.rounds?.[ri]
  const prevRound = ri > 0 ? gs.rounds[ri - 1] : null  // 上一轮结果

  if (!round) return <LoadingRound accent={accent} />

  const myChoice = isP1 ? round.p1_choice : round.p2_choice
  const theirChoice = isP1 ? round.p2_choice : round.p1_choice
  const theirName = isP1 ? room?.p2_nickname : room?.p1_nickname
  const bothAnswered = round.p1_choice != null && round.p2_choice != null
  const result = round.result

  return (
    <div className="max-w-lg mx-auto space-y-6">
      {/* 上一轮结果 */}
      {prevRound?.result && (
        <div
          className="rounded-xl px-4 py-2.5 text-xs flex items-center gap-2"
          style={{
            background: prevRound.result === 'match' ? '#6bcf6b18' : '#ff6b6b18',
            border: `1px solid ${prevRound.result === 'match' ? '#6bcf6b33' : '#ff6b6b33'}`,
          }}
        >
          <span>{prevRound.result === 'match' ? '💫' : '⚡'}</span>
          <span style={{ color: prevRound.result === 'match' ? '#6bcf6b' : '#ff6b6b' }}>
            上一轮：{prevRound.result === 'match' ? '心有灵犀，各得 1 分' : '分道扬镳，无得分'}
          </span>
        </div>
      )}

      {/* Round badge */}
      <div className="text-center">
        <span className="text-xs px-3 py-1 rounded-full" style={{ background: `${accent}22`, color: accent }}>
          第 {ri + 1} 轮 / 共 {gs.max_rounds} 轮
        </span>
        <div className="text-xs text-gray-600 mt-2">道德积分</div>
      </div>

      {/* Question */}
      <div
        className="rounded-2xl border p-6 text-center"
        style={{ borderColor: `${accent}33`, background: `${accent}08` }}
      >
        <div className="text-base font-medium leading-relaxed text-gray-200">
          {round.question}
        </div>
      </div>

      {/* Options */}
      <div className="grid grid-cols-2 gap-4">
        {[round.A, round.B].map((opt, idx) => {
          const letter = idx === 0 ? 'A' : 'B'
          const chosen = myChoice === letter
          const theirPick = theirChoice === letter

          return (
            <button
              key={letter}
              onClick={() => !alreadyMoved && onMove({ type: 'choice', value: letter })}
              disabled={alreadyMoved}
              className="relative rounded-xl border p-4 text-left transition-all duration-200"
              style={{
                borderColor: chosen ? accent : bothAnswered && theirPick ? `${accent}66` : '#2a2a3a',
                background: chosen ? `${accent}18` : '#111118',
                cursor: alreadyMoved ? 'default' : 'pointer',
                opacity: alreadyMoved && !chosen ? 0.5 : 1,
              }}
            >
              <div className="flex items-center gap-3">
                <span
                  className="w-8 h-8 rounded-lg flex items-center justify-center text-sm font-bold shrink-0"
                  style={{ background: chosen ? accent : '#1a1a2e', color: chosen ? '#08080f' : '#666' }}
                >
                  {letter}
                </span>
                <span className="text-sm text-gray-300 leading-snug">{opt}</span>
              </div>

              {/* Reveal: show who picked what */}
              {bothAnswered && (
                <div className="mt-3 flex gap-2 flex-wrap">
                  {round.p1_choice === letter && (
                    <Tag name={room?.p1_nickname} isYou={isP1} accent={accent} />
                  )}
                  {round.p2_choice === letter && (
                    <Tag name={room?.p2_nickname} isYou={!isP1} accent={accent} />
                  )}
                </div>
              )}
            </button>
          )
        })}
      </div>

      {/* Status */}
      {!alreadyMoved && !bothAnswered && (
        <p className="text-center text-xs text-gray-600">选择你的答案</p>
      )}
      {alreadyMoved && !bothAnswered && (
        <WaitingStatus name={theirName} accent={accent} />
      )}
      {judging && (
        <JudgingStatus accent={accent} />
      )}
      {bothAnswered && result && !judging && (
        <ResultBanner result={result} accent={accent} ri={ri} maxRounds={gs.max_rounds} />
      )}

      {/* Score bar */}
      <ScoreBar gs={gs} isP1={isP1} accent={accent} />
    </div>
  )
}

function Tag({ name, isYou, accent }) {
  return (
    <span
      className="text-[10px] px-2 py-0.5 rounded-full"
      style={{ background: isYou ? `${accent}33` : '#2a2a3a', color: isYou ? accent : '#888' }}
    >
      {isYou ? '你' : name}
    </span>
  )
}

function ResultBanner({ result, accent, ri, maxRounds }) {
  const match = result === 'match'
  return (
    <div
      className="rounded-xl p-4 text-center"
      style={{ background: match ? '#6bcf6b18' : '#ff6b6b18', border: `1px solid ${match ? '#6bcf6b44' : '#ff6b6b44'}` }}
    >
      <div className="text-lg mb-1">{match ? '💫' : '⚡'}</div>
      <div className="text-sm font-medium" style={{ color: match ? '#6bcf6b' : '#ff6b6b' }}>
        {match ? '心有灵犀！双方各得 1 分' : '分道扬镳，本轮无得分'}
      </div>
      {ri < maxRounds - 1 && (
        <div className="text-xs text-gray-600 mt-1">下一轮即将开始…</div>
      )}
    </div>
  )
}

function WaitingStatus({ name, accent }) {
  return (
    <div className="flex items-center justify-center gap-2 text-xs text-gray-600">
      <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
      等待 {name} 选择…
    </div>
  )
}

function JudgingStatus({ accent }) {
  return (
    <div className="flex items-center justify-center gap-2 text-xs" style={{ color: accent }}>
      <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
      AI 正在生成下一轮题目…
    </div>
  )
}

function ScoreBar({ gs, isP1, accent }) {
  const myScore = isP1 ? gs.scores.p1 : gs.scores.p2
  const theirScore = isP1 ? gs.scores.p2 : gs.scores.p1
  const total = myScore + theirScore
  const myPct = total === 0 ? 50 : (myScore / gs.max_rounds) * 100

  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs text-gray-600">
        <span>你 {myScore} 分</span>
        <span>对方 {theirScore} 分</span>
      </div>
      <div className="h-1.5 rounded-full bg-white/5">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${myPct}%`, background: accent }}
        />
      </div>
    </div>
  )
}

function LoadingRound({ accent }) {
  return (
    <div className="flex flex-col items-center justify-center h-40 gap-3">
      <div className="w-6 h-6 rounded-full border-2 border-t-transparent animate-spin" style={{ borderColor: accent }} />
      <div className="text-xs text-gray-600">生成题目中…</div>
    </div>
  )
}
