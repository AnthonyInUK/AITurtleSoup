import { CasualAvatar, PredictAvatar, DeathAvatar, ImposterAvatar } from './Avatars'

const AVATARS = {
  casual: CasualAvatar,
  predict: PredictAvatar,
  death_by_ai: DeathAvatar,
  imposter: ImposterAvatar,
}

const ACCENT = {
  casual:      { border: '#4a9eff', glow: '#4a9eff22', badge: 'bg-blue-900/60 text-blue-300' },
  predict:     { border: '#9b59ff', glow: '#9b59ff22', badge: 'bg-purple-900/60 text-purple-300' },
  death_by_ai: { border: '#ff4a4a', glow: '#ff4a4a22', badge: 'bg-red-900/60 text-red-300' },
  imposter:    { border: '#10b981', glow: '#10b98122', badge: 'bg-emerald-900/60 text-emerald-300' },
}

export function CharacterCard({ mode, selected, onClick }) {
  const Avatar = AVATARS[mode.key]
  const accent = ACCENT[mode.key]

  return (
    <div
      onClick={onClick}
      className="flex flex-col items-center cursor-pointer group"
    >
      {/* Avatar frame */}
      <div
        className="relative w-20 h-20 rounded-xl mb-2 transition-all duration-200"
        style={{
          border: `2px solid ${selected ? accent.border : '#2a2a3a'}`,
          boxShadow: selected ? `0 0 20px ${accent.glow}, inset 0 0 20px ${accent.glow}` : 'none',
          background: selected ? accent.glow : '#111118',
        }}
      >
        <Avatar />
        {selected && (
          <div
            className="absolute -bottom-1 left-1/2 -translate-x-1/2 w-2 h-2 rounded-full"
            style={{ background: accent.border }}
          />
        )}
      </div>

      {/* Name */}
      <span
        className="text-xs font-medium text-center leading-tight transition-colors"
        style={{ color: selected ? accent.border : '#666' }}
      >
        {mode.name}
      </span>
    </div>
  )
}
