// SVG character avatars for each game mode

export function CasualAvatar() {
  return (
    <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-full h-full">
      {/* Background glow */}
      <circle cx="40" cy="38" r="28" fill="#1a2e4a" />
      {/* Collar / suit */}
      <path d="M20 70 Q30 55 40 58 Q50 55 60 70" fill="#1e4080" />
      <path d="M36 58 L40 65 L44 58" fill="#fff" opacity="0.9" />
      {/* Neck */}
      <rect x="35" y="52" width="10" height="8" rx="3" fill="#f4c08a" />
      {/* Head */}
      <ellipse cx="40" cy="42" rx="16" ry="18" fill="#f4c08a" />
      {/* Hair */}
      <path d="M24 38 Q26 22 40 20 Q54 22 56 38 Q52 24 40 23 Q28 24 24 38Z" fill="#2c1810" />
      {/* Eyes */}
      <ellipse cx="34" cy="41" rx="3" ry="3.5" fill="white" />
      <ellipse cx="46" cy="41" rx="3" ry="3.5" fill="white" />
      <circle cx="35" cy="42" r="2" fill="#1a3a6b" />
      <circle cx="47" cy="42" r="2" fill="#1a3a6b" />
      <circle cx="35.5" cy="41.5" r="0.7" fill="white" />
      <circle cx="47.5" cy="41.5" r="0.7" fill="white" />
      {/* Brows */}
      <path d="M31 37 Q34 35.5 37 37" stroke="#2c1810" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M43 37 Q46 35.5 49 37" stroke="#2c1810" strokeWidth="1.5" strokeLinecap="round" />
      {/* Mouth — confident smile */}
      <path d="M35 49 Q40 52 45 49" stroke="#c0705a" strokeWidth="1.5" strokeLinecap="round" fill="none" />
      {/* Scale icon on chest */}
      <line x1="40" y1="61" x2="40" y2="64" stroke="#4a9eff" strokeWidth="1.2" />
      <line x1="36" y1="62" x2="44" y2="62" stroke="#4a9eff" strokeWidth="1.2" />
      <path d="M36 62 L34 65 L38 65Z" stroke="#4a9eff" strokeWidth="0.8" fill="none" />
      <path d="M44 62 L42 65 L46 65Z" stroke="#4a9eff" strokeWidth="0.8" fill="none" />
    </svg>
  )
}

export function PredictAvatar() {
  return (
    <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-full h-full">
      <circle cx="40" cy="38" r="28" fill="#1e1a3a" />
      {/* Robe */}
      <path d="M18 72 Q28 54 40 57 Q52 54 62 72" fill="#2d1b6e" />
      {/* Neck */}
      <rect x="35" y="52" width="10" height="7" rx="3" fill="#e8b89a" />
      {/* Head */}
      <ellipse cx="40" cy="42" rx="15" ry="17" fill="#e8b89a" />
      {/* Hair — long, dark purple */}
      <path d="M25 35 Q25 20 40 19 Q55 20 55 35 Q53 22 40 22 Q27 22 25 35Z" fill="#1a0a3a" />
      <path d="M25 40 Q23 50 25 58 Q27 50 26 42Z" fill="#1a0a3a" />
      <path d="M55 40 Q57 50 55 58 Q53 50 54 42Z" fill="#1a0a3a" />
      {/* Closed eyes — all-knowing */}
      <path d="M31 41 Q34 38.5 37 41" stroke="#3a2060" strokeWidth="1.8" strokeLinecap="round" fill="none" />
      <path d="M43 41 Q46 38.5 49 41" stroke="#3a2060" strokeWidth="1.8" strokeLinecap="round" fill="none" />
      {/* Lashes */}
      <line x1="31" y1="41" x2="30" y2="43" stroke="#3a2060" strokeWidth="1" />
      <line x1="37" y1="41" x2="38" y2="43" stroke="#3a2060" strokeWidth="1" />
      <line x1="43" y1="41" x2="42" y2="43" stroke="#3a2060" strokeWidth="1" />
      <line x1="49" y1="41" x2="50" y2="43" stroke="#3a2060" strokeWidth="1" />
      {/* Third eye */}
      <ellipse cx="40" cy="34" rx="3" ry="3" fill="#7c3aed" opacity="0.9" />
      <circle cx="40" cy="34" r="1.5" fill="#c4b5fd" />
      <circle cx="40.5" cy="33.5" r="0.5" fill="white" />
      {/* Knowing smile */}
      <path d="M35 48 Q40 50.5 45 48" stroke="#b07060" strokeWidth="1.5" strokeLinecap="round" fill="none" />
      {/* Crystal ball */}
      <circle cx="40" cy="67" r="5" fill="#3b1f8c" opacity="0.7" />
      <circle cx="38" cy="65" r="1.5" fill="#a78bfa" opacity="0.6" />
    </svg>
  )
}

export function DeathAvatar() {
  return (
    <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-full h-full">
      <circle cx="40" cy="38" r="28" fill="#1a0808" />
      {/* Dark chassis / body */}
      <path d="M18 72 Q28 54 40 56 Q52 54 62 72" fill="#1a1a1a" />
      {/* Metal neck */}
      <rect x="36" y="51" width="8" height="7" rx="2" fill="#333" />
      <line x1="36" y1="53" x2="44" y2="53" stroke="#555" strokeWidth="0.8" />
      <line x1="36" y1="56" x2="44" y2="56" stroke="#555" strokeWidth="0.8" />
      {/* Angular head */}
      <rect x="24" y="25" width="32" height="28" rx="5" fill="#1c1c1c" />
      <rect x="26" y="27" width="28" height="24" rx="4" fill="#222" />
      {/* One red eye glowing */}
      <ellipse cx="34" cy="39" rx="5" ry="5" fill="#3a0000" />
      <ellipse cx="34" cy="39" rx="3.5" ry="3.5" fill="#cc0000" />
      <circle cx="34" cy="39" r="2" fill="#ff2200" />
      <circle cx="33" cy="38" r="0.8" fill="#ff8888" />
      {/* Normal eye — dimmed */}
      <ellipse cx="46" cy="39" rx="5" ry="5" fill="#1a1a1a" />
      <ellipse cx="46" cy="39" rx="3.5" ry="3.5" fill="#333" />
      <circle cx="46" cy="39" r="2" fill="#444" />
      {/* Circuit lines */}
      <line x1="24" y1="33" x2="28" y2="33" stroke="#ff220044" strokeWidth="1" />
      <line x1="52" y1="33" x2="56" y2="33" stroke="#ff220044" strokeWidth="1" />
      <line x1="24" y1="45" x2="28" y2="45" stroke="#ff220044" strokeWidth="1" />
      <line x1="52" y1="45" x2="56" y2="45" stroke="#ff220044" strokeWidth="1" />
      {/* Flat mouth — line */}
      <line x1="33" y1="48" x2="47" y2="48" stroke="#cc0000" strokeWidth="1.5" strokeLinecap="round" />
      {/* Glow effect */}
      <circle cx="34" cy="39" r="8" fill="#ff0000" opacity="0.06" />
    </svg>
  )
}

export function ImposterAvatar() {
  return (
    <svg viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" className="w-full h-full">
      <circle cx="40" cy="38" r="28" fill="#0a1a12" />
      {/* Dark outfit */}
      <path d="M18 72 Q28 54 40 57 Q52 54 62 72" fill="#0f2a1a" />
      {/* Neck */}
      <rect x="35" y="52" width="10" height="7" rx="3" fill="#d4a574" />
      {/* Head */}
      <ellipse cx="40" cy="42" rx="15" ry="17" fill="#d4a574" />
      {/* Hair */}
      <path d="M25 36 Q26 21 40 20 Q54 21 55 36 Q52 23 40 22 Q28 23 25 36Z" fill="#111" />
      {/* Mask — covers lower half */}
      <path d="M25 44 Q26 58 40 59 Q54 58 55 44 Q50 47 40 47 Q30 47 25 44Z" fill="#0f2a1a" />
      {/* Suspicious left eye — narrow */}
      <ellipse cx="34" cy="40" rx="4" ry="2.5" fill="white" />
      <ellipse cx="34" cy="40" rx="2.5" ry="2" fill="#10b981" />
      <circle cx="34.5" cy="40" r="1.2" fill="#064e3b" />
      <circle cx="34.8" cy="39.5" r="0.4" fill="white" />
      {/* Right eye — normal */}
      <ellipse cx="46" cy="40" rx="4" ry="3" fill="white" />
      <ellipse cx="46.5" cy="40" rx="2.5" ry="2.5" fill="#10b981" />
      <circle cx="47" cy="40" r="1.2" fill="#064e3b" />
      <circle cx="47.3" cy="39.5" r="0.4" fill="white" />
      {/* Brows — one arched suspiciously */}
      <path d="M30 36.5 Q34 34.5 38 36.5" stroke="#111" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M42 37.5 Q46 36 50 37" stroke="#111" strokeWidth="1.5" strokeLinecap="round" />
      {/* Question mark on mask */}
      <text x="36" y="55" fill="#10b981" fontSize="10" fontWeight="bold" opacity="0.8">?</text>
    </svg>
  )
}
