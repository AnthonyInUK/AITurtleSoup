import { useState, useEffect } from 'react'
import { CharacterCard } from './CharacterCard'
import { api } from '../api'

const ACCENT = {
  casual:      '#4a9eff',
  predict:     '#9b59ff',
  death_by_ai: '#ff4a4a',
  imposter:    '#10b981',
}

// Simple isometric room SVG — decorative
function RoomScene({ activeMode }) {
  const color = ACCENT[activeMode] || '#4a9eff'
  return (
    <svg viewBox="0 0 480 320" xmlns="http://www.w3.org/2000/svg" className="w-full h-full">
      {/* Floor */}
      <polygon points="240,60 440,170 240,280 40,170" fill="#0e0e1a" stroke="#1a1a2e" strokeWidth="1" />
      {/* Floor grid lines */}
      {[0.25, 0.5, 0.75].map((t, i) => (
        <g key={i}>
          <line
            x1={40 + (200 * t)} y1={170 - (110 * t)}
            x2={40 + (200 * t) + 200} y2={170 + (110 * t)}
            stroke="#1a1a2e" strokeWidth="0.8"
          />
          <line
            x1={40 + (200 * t)} y1={170 + (110 * t)}
            x2={40 + (200 * t) + 200} y2={170 - (110 * t)}
            stroke="#1a1a2e" strokeWidth="0.8"
          />
        </g>
      ))}
      {/* Left wall */}
      <polygon points="40,60 240,60 240,170 40,170" fill="#0b0b16" stroke="#1a1a2e" strokeWidth="1" />
      {/* Right wall */}
      <polygon points="240,60 440,60 440,170 240,170" fill="#0d0d1a" stroke="#1a1a2e" strokeWidth="1" />
      {/* Wall accent lines */}
      <line x1="40" y1="100" x2="240" y2="100" stroke="#1a1a2e" strokeWidth="0.6" />
      <line x1="240" y1="100" x2="440" y2="100" stroke="#1a1a2e" strokeWidth="0.6" />

      {/* Round table */}
      <ellipse cx="240" cy="195" rx="70" ry="35" fill="#141420" stroke={color} strokeWidth="1.5" opacity="0.9" />
      <ellipse cx="240" cy="195" rx="58" ry="28" fill="#0f0f1c" stroke={color} strokeWidth="0.5" opacity="0.5" />
      {/* Table glow */}
      <ellipse cx="240" cy="195" rx="70" ry="35" fill={color} opacity="0.04" />

      {/* Hologram on table */}
      <ellipse cx="240" cy="187" rx="20" ry="10" fill={color} opacity="0.1" />
      <line x1="240" y1="177" x2="240" y2="160" stroke={color} strokeWidth="0.8" opacity="0.4" />
      <text x="233" y="158" fill={color} fontSize="9" opacity="0.6">AI</text>

      {/* Players around table */}
      {/* Top */}
      <circle cx="240" cy="165" r="8" fill="#1a1a2e" stroke={color} strokeWidth="1.5" />
      <circle cx="240" cy="162" r="4" fill="#2a2a4a" />
      {/* Bottom */}
      <circle cx="240" cy="225" r="8" fill="#1a1a2e" stroke="#444" strokeWidth="1" />
      <circle cx="240" cy="222" r="4" fill="#2a2a4a" />
      {/* Left */}
      <circle cx="180" cy="195" r="8" fill="#1a1a2e" stroke={color} strokeWidth="1.5" />
      <circle cx="180" cy="192" r="4" fill="#2a2a4a" />
      {/* Right */}
      <circle cx="300" cy="195" r="8" fill="#1a1a2e" stroke="#444" strokeWidth="1" />
      <circle cx="300" cy="192" r="4" fill="#2a2a4a" />

      {/* Server racks — left wall */}
      <rect x="55" y="75" width="30" height="50" rx="2" fill="#111120" stroke="#222235" strokeWidth="1" />
      <rect x="57" y="80" width="26" height="8" rx="1" fill="#1a1a30" />
      <rect x="57" y="91" width="26" height="8" rx="1" fill="#1a1a30" />
      <circle cx="80" cy="84" r="1.5" fill={color} opacity="0.7" />
      <circle cx="80" cy="95" r="1.5" fill={color} opacity="0.4" />

      {/* Monitor — right wall */}
      <rect x="340" y="72" width="50" height="32" rx="3" fill="#111120" stroke="#222235" strokeWidth="1" />
      <rect x="343" y="75" width="44" height="26" rx="2" fill="#0a0a18" />
      {/* Screen content */}
      <line x1="347" y1="82" x2="383" y2="82" stroke={color} strokeWidth="0.8" opacity="0.5" />
      <line x1="347" y1="87" x2="370" y2="87" stroke={color} strokeWidth="0.8" opacity="0.3" />
      <line x1="347" y1="92" x2="376" y2="92" stroke={color} strokeWidth="0.8" opacity="0.4" />

      {/* Plants — decoration */}
      <rect x="415" y="150" width="8" height="18" rx="2" fill="#0a1a0a" />
      <circle cx="419" cy="150" r="9" fill="#0a2a0a" />
      <circle cx="415" cy="147" r="6" fill="#0d2a0d" />
      <circle cx="423" cy="147" r="6" fill="#0d2a0d" />
    </svg>
  )
}

export function Lobby({ userId, nickname, onEnterRoom }) {
  const [modes, setModes] = useState([])
  const [selectedMode, setSelectedMode] = useState('casual')
  const [vsAi, setVsAi] = useState(false)
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.getModes()
      .then(data => setModes(Object.values(data)))
      .catch(() => setError('后端未启动，请先运行 bash dev.sh'))
  }, [])

  const selectedModeData = modes.find(m => m.key === selectedMode)

  const handleCreate = async () => {
    if (creating) return
    setCreating(true)
    setError('')
    try {
      const topic = selectedModeData?.desc || selectedMode
      const res = await api.createRoom(userId, nickname, topic, selectedMode, vsAi)
      if (res.room_id) {
        onEnterRoom(res.room_id)
      } else {
        setError(res.detail || '创建失败，请检查后端日志')
        setCreating(false)
      }
    } catch (e) {
      setError('网络错误：' + e.message)
      setCreating(false)
    }
  }

  const accent = ACCENT[selectedMode] || '#4a9eff'

  return (
    <div className="flex flex-col h-full">

      {/* Character row */}
      <div className="flex items-center gap-2 px-6 py-4 border-b border-white/5 overflow-x-auto">
        <span className="text-xs text-gray-600 mr-2 shrink-0">游戏模式</span>
        <div className="flex gap-6">
          {modes.map(m => (
            <CharacterCard
              key={m.key}
              mode={m}
              selected={selectedMode === m.key}
              onClick={() => setSelectedMode(m.key)}
            />
          ))}
        </div>
      </div>

      {/* Main area */}
      <div className="flex flex-1 overflow-hidden">

        {/* Room scene */}
        <div className="flex-1 flex items-center justify-center p-8">
          <div className="w-full max-w-xl">
            <RoomScene activeMode={selectedMode} />
          </div>
        </div>

        {/* Right panel */}
        <div className="w-72 border-l border-white/5 flex flex-col p-5 gap-4">

          {/* Mode info */}
          {selectedModeData && (
            <div
              className="rounded-xl p-4 border"
              style={{ borderColor: `${accent}33`, background: `${accent}0a` }}
            >
              <div className="text-xs mb-1" style={{ color: accent }}>
                {selectedModeData.rounds} 轮
              </div>
              <div className="font-semibold text-sm mb-2">{selectedModeData.name}</div>
              <div className="text-xs text-gray-400 leading-relaxed">{selectedModeData.desc}</div>
            </div>
          )}

          {/* Rules */}
          <div className="flex-1 rounded-xl border border-white/5 p-4 bg-white/[0.02]">
            <div className="text-xs text-gray-500 mb-3 uppercase tracking-wider">规则</div>
            {selectedMode === 'casual' && <Rules texts={[
              '双方看到同一道 A/B 题',
              '各自秘密选择，同时揭晓',
              '选同一个：双方各得 1 分',
              '选不同：本轮平局，无得分',
              '7 轮后最高分获胜',
            ]} accent={accent} />}
            {selectedMode === 'predict' && <Rules texts={[
              '交替担任「答题者」和「预测者」',
              '答题者如实回答 A/B 题',
              '预测者猜对方会选哪个',
              '猜对：预测者得 1 分',
              '6 轮，奇数轮 P1 答题，偶数轮 P2 答题',
            ]} accent={accent} />}
            {selectedMode === 'death_by_ai' && <Rules texts={[
              '双方面对同一个生存场景',
              '各自写下逃脱/应对方案',
              'AI 独立裁判每个方案',
              '判定「存活」：得 1 分',
              '5 轮，场景根据结果动态升级',
            ]} accent={accent} />}
            {selectedMode === 'imposter' && <Rules texts={[
              'AI 给双方各一个词（一人是近义词）',
              '3 轮，每轮各给出一个线索词',
              '最后一轮猜出「真正的词」是什么',
              '卧底猜对：卧底赢',
              '正常玩家暴露卧底：正常玩家赢',
            ]} accent={accent} />}
          </div>

          {/* vs AI toggle */}
          <button
            onClick={() => setVsAi(v => !v)}
            className="flex items-center justify-between w-full px-4 py-2.5 rounded-xl border transition-all"
            style={{
              borderColor: vsAi ? `${accent}66` : '#222',
              background: vsAi ? `${accent}12` : 'transparent',
            }}
          >
            <span className="text-xs text-gray-400">单人练习（vs AI）</span>
            <span
              className="w-8 h-4 rounded-full relative transition-all"
              style={{ background: vsAi ? accent : '#333' }}
            >
              <span
                className="absolute top-0.5 w-3 h-3 rounded-full bg-white transition-all"
                style={{ left: vsAi ? '1rem' : '0.125rem' }}
              />
            </span>
          </button>

          {/* Create room button */}
          <button
            onClick={handleCreate}
            disabled={creating || modes.length === 0}
            className="w-full py-3 rounded-xl font-semibold text-sm transition-all duration-200 disabled:opacity-50"
            style={{
              background: accent,
              color: '#08080f',
              boxShadow: creating ? 'none' : `0 0 20px ${accent}44`,
            }}
          >
            {creating ? '生成题目中…' : vsAi ? '单人开始' : '创建房间'}
          </button>

          {error
            ? <p className="text-xs text-red-400 text-center">{error}</p>
            : <p className="text-xs text-gray-600 text-center">
                {vsAi ? '直接开始，AI 自动加入' : '创建后复制链接发给对方'}
              </p>
          }
        </div>
      </div>
    </div>
  )
}

function Rules({ texts, accent }) {
  return (
    <ul className="space-y-2">
      {texts.map((t, i) => (
        <li key={i} className="flex items-start gap-2 text-xs text-gray-400">
          <span className="mt-0.5 w-1.5 h-1.5 rounded-full shrink-0" style={{ background: accent }} />
          {t}
        </li>
      ))}
    </ul>
  )
}
