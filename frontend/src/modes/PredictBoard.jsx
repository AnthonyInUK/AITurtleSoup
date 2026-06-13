// 预测对方 — Devil's Advocate
// Alternating: odd rounds P1 answers, even rounds P2 answers
// Other player guesses which option their partner will pick

export function PredictBoard({ gs, room, isP1, alreadyMoved, onMove, accent, judging }) {
  const ri = gs.current_round ?? 0
  const round = gs.rounds?.[ri]
  const prevRound = ri > 0 ? gs.rounds[ri - 1] : null

  if (!round) return <LoadingRound accent={accent} />

  // answerer is "p1" or "p2"
  const iAmAnswerer = (round.answerer === 'p1' && isP1) || (round.answerer === 'p2' && !isP1)
  const iAmPredictor = !iAmAnswerer

  const myRole = iAmAnswerer ? 'answerer' : 'predictor'
  const answererName = round.answerer === 'p1' ? room?.p1_nickname : room?.p2_nickname
  const predictorName = round.answerer === 'p1' ? room?.p2_nickname : room?.p1_nickname

  // Fields
  const answererChoice = round.answerer === 'p1' ? round.p1_choice : round.p2_choice
  const predictorGuess  = round.answerer === 'p1' ? round.p2_choice : round.p1_choice
  const myChoice = isP1 ? round.p1_choice : round.p2_choice
  const bothAnswered = answererChoice != null && predictorGuess != null
  const result = round.result

  return (
    <div className="max-w-lg mx-auto space-y-6">
      {/* 上一轮结果 */}
      {prevRound?.result && (
        <div
          className="rounded-xl px-4 py-2.5 text-xs flex items-center gap-2"
          style={{
            background: prevRound.result === 'correct' ? '#6bcf6b18' : '#ff6b6b18',
            border: `1px solid ${prevRound.result === 'correct' ? '#6bcf6b33' : '#ff6b6b33'}`,
          }}
        >
          <span>{prevRound.result === 'correct' ? '🎯' : '❌'}</span>
          <span style={{ color: prevRound.result === 'correct' ? '#6bcf6b' : '#ff6b6b' }}>
            上一轮：{prevRound.result === 'correct' ? '猜对了！+1 分' : '没猜中，无得分'}
          </span>
        </div>
      )}

      {/* Header */}
      <div className="text-center space-y-1">
        <span className="text-xs px-3 py-1 rounded-full" style={{ background: `${accent}22`, color: accent }}>
          第 {ri + 1} 轮 / 共 {gs.max_rounds} 轮
        </span>
        <div className="text-xs text-gray-600 mt-1">预测对方</div>
      </div>

      {/* Role badge */}
      <RoleBadge
        iAmAnswerer={iAmAnswerer}
        answererName={answererName}
        predictorName={predictorName}
        accent={accent}
      />

      {/* Question */}
      <div
        className="rounded-2xl border p-6 text-center"
        style={{ borderColor: `${accent}33`, background: `${accent}08` }}
      >
        <div className="text-base font-medium leading-relaxed text-gray-200">
          {round.question}
        </div>
      </div>

      {/* Options — both roles use same UI */}
      <div className="grid grid-cols-2 gap-4">
        {[round.A, round.B].map((opt, idx) => {
          const letter = idx === 0 ? 'A' : 'B'
          const chosen = myChoice === letter

          return (
            <button
              key={letter}
              onClick={() => !alreadyMoved && onMove({ type: 'choice', value: letter })}
              disabled={alreadyMoved}
              className="relative rounded-xl border p-4 text-left transition-all duration-200"
              style={{
                borderColor: chosen ? accent : '#2a2a3a',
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

              {/* Reveal after both answered */}
              {bothAnswered && (
                <div className="mt-3 flex gap-2 flex-wrap">
                  {answererChoice === letter && (
                    <Tag name={answererName} label="答题者" accent={accent} highlight />
                  )}
                  {predictorGuess === letter && (
                    <Tag name={predictorName} label="预测者" accent={accent} highlight={false} />
                  )}
                </div>
              )}
            </button>
          )
        })}
      </div>

      {/* Status area */}
      {!alreadyMoved && !bothAnswered && (
        <RoleHint iAmAnswerer={iAmAnswerer} accent={accent} />
      )}
      {alreadyMoved && !bothAnswered && (
        <WaitingStatus
          name={iAmAnswerer ? predictorName : answererName}
          label={iAmAnswerer ? '等待预测结果…' : '等待答题者回答…'}
          accent={accent}
        />
      )}
      {judging && <JudgingStatus accent={accent} />}
      {bothAnswered && result && !judging && (
        <ResultBanner
          result={result}
          correct={answererChoice === predictorGuess}
          predictorName={predictorName}
          accent={accent}
          ri={ri}
          maxRounds={gs.max_rounds}
        />
      )}

      {/* Score */}
      <ScoreBar gs={gs} isP1={isP1} accent={accent} />
    </div>
  )
}

function RoleBadge({ iAmAnswerer, answererName, predictorName, accent }) {
  return (
    <div className="flex items-center justify-center gap-4">
      <div className="flex items-center gap-2">
        <div
          className="w-2.5 h-2.5 rounded-full"
          style={{ background: accent }}
        />
        <span className="text-xs" style={{ color: accent }}>答题者: {answererName}</span>
      </div>
      <span className="text-gray-700 text-xs">→</span>
      <div className="flex items-center gap-2">
        <div className="w-2.5 h-2.5 rounded-full bg-gray-600" />
        <span className="text-xs text-gray-500">预测者: {predictorName}</span>
      </div>
      <div
        className="ml-2 text-xs px-2 py-0.5 rounded-full"
        style={{ background: iAmAnswerer ? `${accent}22` : '#1a1a2e', color: iAmAnswerer ? accent : '#666' }}
      >
        你是{iAmAnswerer ? '答题者' : '预测者'}
      </div>
    </div>
  )
}

function RoleHint({ iAmAnswerer, accent }) {
  return (
    <div className="text-center text-xs" style={{ color: `${accent}88` }}>
      {iAmAnswerer
        ? '如实选择你的答案，对方会来预测你'
        : '猜猜对方会选哪个？'}
    </div>
  )
}

function Tag({ name, label, accent, highlight }) {
  return (
    <span
      className="text-[10px] px-2 py-0.5 rounded-full"
      style={{
        background: highlight ? `${accent}33` : '#2a2a3a',
        color: highlight ? accent : '#888'
      }}
    >
      {name} ({label})
    </span>
  )
}

function ResultBanner({ result, correct, predictorName, accent, ri, maxRounds }) {
  return (
    <div
      className="rounded-xl p-4 text-center"
      style={{
        background: correct ? '#6bcf6b18' : '#ff6b6b18',
        border: `1px solid ${correct ? '#6bcf6b44' : '#ff6b6b44'}`
      }}
    >
      <div className="text-lg mb-1">{correct ? '🎯' : '❌'}</div>
      <div className="text-sm font-medium" style={{ color: correct ? '#6bcf6b' : '#ff6b6b' }}>
        {correct
          ? `${predictorName} 猜对了！+1 分`
          : `${predictorName} 没猜中，本轮无得分`}
      </div>
      {ri < maxRounds - 1 && (
        <div className="text-xs text-gray-600 mt-1">角色互换，下一轮即将开始…</div>
      )}
    </div>
  )
}

function WaitingStatus({ name, label, accent }) {
  return (
    <div className="flex items-center justify-center gap-2 text-xs text-gray-600">
      <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
      {name} {label}
    </div>
  )
}

function JudgingStatus({ accent }) {
  return (
    <div className="flex items-center justify-center gap-2 text-xs" style={{ color: accent }}>
      <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin" style={{ borderColor: accent }} />
      AI 生成下一轮题目…
    </div>
  )
}

function ScoreBar({ gs, isP1, accent }) {
  const myScore = isP1 ? gs.scores.p1 : gs.scores.p2
  const theirScore = isP1 ? gs.scores.p2 : gs.scores.p1
  return (
    <div className="space-y-1">
      <div className="flex justify-between text-xs text-gray-600">
        <span>你 {myScore} 分</span>
        <span>对方 {theirScore} 分</span>
      </div>
      <div className="h-1.5 rounded-full bg-white/5">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${(myScore / Math.ceil(gs.max_rounds / 2)) * 100}%`, background: accent }}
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
