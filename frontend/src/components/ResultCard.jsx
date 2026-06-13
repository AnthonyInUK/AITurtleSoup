// 结果卡 — 关系类型档案，设计用于截图分享到微信朋友圈
// 用法：<ResultCard roomId={roomId} room={room} gs={gs} />

import { useState, useEffect, useRef } from 'react'
import { api } from '../api'

export function ResultCard({ roomId, room, gs }) {
  const [card, setCard] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const cardRef = useRef(null)

  useEffect(() => {
    if (!roomId || gs?.status !== 'done') return
    api.getCard(roomId)
      .then(setCard)
      .catch(() => setCard(null))
      .finally(() => setLoading(false))
  }, [roomId])

  const handleSave = () => {
    if (!card || saving) return
    setSaving(true)
    try {
      const S = 3           // scale
      const W = 390, H = 520
      const cvs = document.createElement('canvas')
      cvs.width = W * S; cvs.height = H * S
      const c = cvs.getContext('2d')
      c.scale(S, S)

      const color = card.archetype_color
      const pad = 24
      const sans = '"PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif'

      // bg
      c.fillStyle = '#0b0b14'
      c.fillRect(0, 0, W, H)

      // border
      c.strokeStyle = color + '50'
      c.lineWidth = 1
      c.beginPath(); c.roundRect(1, 1, W - 2, H - 2, 20); c.stroke()

      // glow
      const g = c.createRadialGradient(W, 0, 0, W, 0, 200)
      g.addColorStop(0, color + '12'); g.addColorStop(1, 'transparent')
      c.fillStyle = g; c.fillRect(0, 0, W, H)

      // app label
      c.font = `12px ${sans}`; c.fillStyle = '#444'; c.textAlign = 'left'
      c.fillText('🐢 关系局', pad, pad + 14)

      // mode badge (right)
      c.font = `10px ${sans}`; c.fillStyle = color; c.textAlign = 'right'
      c.fillText(card.mode_display, W - pad, pad + 14)

      // emoji
      c.font = `42px serif`; c.textAlign = 'center'
      c.fillText(card.archetype_emoji, W / 2, 108)

      // name
      c.font = `bold 26px ${sans}`; c.fillStyle = color
      c.fillText(card.archetype_name, W / 2, 148)

      // tagline
      c.font = `13px ${sans}`; c.fillStyle = '#666'
      c.fillText(card.tagline, W / 2, 172)

      // divider
      const div = (y) => {
        c.strokeStyle = '#ffffff0d'; c.lineWidth = 1
        c.beginPath(); c.moveTo(pad, y); c.lineTo(W - pad, y); c.stroke()
      }
      div(196)

      // stats
      if (card.stats?.value) {
        c.font = `bold 30px ${sans}`; c.fillStyle = color; c.textAlign = 'center'
        c.fillText(card.stats.value, W / 2, 236)
        c.font = `12px ${sans}`; c.fillStyle = '#555'
        c.fillText(card.stats.sub, W / 2, 256)
      }

      // comment
      c.font = `13px ${sans}`; c.fillStyle = '#777'; c.textAlign = 'center'
      c.fillText(`「${card.ai_comment}」`, W / 2, 286)

      div(308)

      // player names
      c.font = `13px ${sans}`
      const p1w = c.measureText(card.p1_name).width
      const p2w = c.measureText(card.p2_name).width
      const xw  = c.measureText(' × ').width
      const rowW = p1w + 20 + xw + p2w
      let rx = (W - rowW) / 2

      // p1 pill
      c.fillStyle = color + '15'
      c.strokeStyle = color + '35'; c.lineWidth = 1
      c.beginPath(); c.roundRect(rx - 2, 320, p1w + 24, 22, 11)
      c.fill(); c.stroke()
      c.fillStyle = color; c.textAlign = 'left'
      c.fillText(card.p1_name, rx + 10, 336)
      rx += p1w + 22

      // ×
      c.fillStyle = '#444'
      c.fillText(' × ', rx, 336)
      rx += xw

      // p2
      c.fillStyle = '#666'
      c.fillText(card.p2_name, rx, 336)

      // cta
      c.font = `11px ${sans}`; c.fillStyle = '#333'; c.textAlign = 'center'
      c.fillText('测测你们是什么关系 →', W / 2, 370)

      // download
      const a = document.createElement('a')
      a.download = `关系类型-${card.archetype_name}.png`
      a.href = cvs.toDataURL('image/png')
      a.click()
      setSaved(true)
      setTimeout(() => setSaved(false), 3000)
    } catch(e) {
      console.error(e)
      alert('保存失败，请截图')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center gap-2 py-6 text-xs text-gray-600">
        <div className="w-3 h-3 rounded-full border border-t-transparent animate-spin border-gray-600" />
        生成关系档案…
      </div>
    )
  }

  if (!card) return null

  const color = card.archetype_color

  return (
    <div className="space-y-3">
      {/* ── 卡片正文（这一块会被截图）── */}
      <div
        ref={cardRef}
        style={{
          background: '#0b0b14',
          border: `1px solid ${color}40`,
          borderRadius: '20px',
          padding: '28px 24px 24px',
          fontFamily: '-apple-system, "PingFang SC", "Helvetica Neue", sans-serif',
          position: 'relative',
          overflow: 'hidden',
        }}
      >
        {/* 背景光晕 */}
        <div style={{
          position: 'absolute', top: -60, right: -60,
          width: 200, height: 200,
          borderRadius: '50%',
          background: `${color}10`,
          pointerEvents: 'none',
        }} />

        {/* 顶部：应用标识 + 游戏模式 */}
        <div style={{
          display: 'flex', justifyContent: 'space-between', alignItems: 'center',
          marginBottom: 24,
        }}>
          <div style={{ fontSize: 12, color: '#444', letterSpacing: '0.05em' }}>
            🐢 关系局
          </div>
          <div style={{
            fontSize: 10, color: color, padding: '2px 8px',
            border: `1px solid ${color}40`, borderRadius: 20,
            letterSpacing: '0.05em',
          }}>
            {card.mode_display}
          </div>
        </div>

        {/* 核心：类型名 */}
        <div style={{ textAlign: 'center', marginBottom: 20 }}>
          <div style={{ fontSize: 44, marginBottom: 10, lineHeight: 1 }}>
            {card.archetype_emoji}
          </div>
          <div style={{
            fontSize: 26, fontWeight: 700, color,
            marginBottom: 6, letterSpacing: '0.02em',
          }}>
            {card.archetype_name}
          </div>
          <div style={{ fontSize: 13, color: '#666', lineHeight: 1.5 }}>
            {card.tagline}
          </div>
        </div>

        {/* 分隔线 */}
        <div style={{ borderTop: '1px solid #ffffff0a', margin: '16px 0' }} />

        {/* 数据 + AI 点评 */}
        <div style={{ marginBottom: 16 }}>
          {card.stats?.value && (
            <div style={{
              display: 'flex', alignItems: 'baseline', gap: 6,
              marginBottom: 10, justifyContent: 'center',
            }}>
              <span style={{ fontSize: 28, fontWeight: 700, color }}>
                {card.stats.value}
              </span>
              <span style={{ fontSize: 12, color: '#555' }}>
                {card.stats.sub}
              </span>
            </div>
          )}
          <div style={{
            fontSize: 13, color: '#888', lineHeight: 1.7,
            textAlign: 'center', fontStyle: 'italic',
          }}>
            「{card.ai_comment}」
          </div>
        </div>

        {/* 分隔线 */}
        <div style={{ borderTop: '1px solid #ffffff0a', margin: '16px 0' }} />

        {/* 玩家名 */}
        <div style={{
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          gap: 12, marginBottom: 16,
        }}>
          <PlayerTag name={card.p1_name} color={color} primary />
          <span style={{ color: '#333', fontSize: 14 }}>×</span>
          <PlayerTag name={card.p2_name} color={color} />
        </div>

        {/* 底部 CTA */}
        <div style={{ textAlign: 'center' }}>
          <div style={{ fontSize: 11, color: '#333' }}>
            测测你们是什么关系 →
          </div>
        </div>
      </div>

      {/* ── 保存按钮（不截入图片）── */}
      <button
        onClick={handleSave}
        disabled={saving}
        style={{
          width: '100%', padding: '10px 0', borderRadius: 12,
          fontSize: 13, fontWeight: 500,
          background: saved ? `${color}25` : 'transparent',
          color: saved ? color : '#555',
          border: `1px solid ${saved ? color + '50' : '#ffffff10'}`,
          cursor: saving ? 'not-allowed' : 'pointer',
          transition: 'all 0.2s',
        }}
      >
        {saving ? '生成图片中…' : saved ? '已保存 ✓' : '保存图片 · 发朋友圈'}
      </button>
    </div>
  )
}

function PlayerTag({ name, color, primary }) {
  return (
    <div style={{
      fontSize: 13,
      color: primary ? color : '#555',
      padding: '3px 10px',
      background: primary ? `${color}12` : 'transparent',
      border: `1px solid ${primary ? color + '30' : '#ffffff08'}`,
      borderRadius: 20,
    }}>
      {name}
    </div>
  )
}
