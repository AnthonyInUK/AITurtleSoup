// All API calls to FastAPI backend

async function fetchJSON(url, options) {
  const r = await fetch(url, options)
  const text = await r.text()
  try {
    const data = JSON.parse(text)
    if (!r.ok) throw new Error(data.detail || `HTTP ${r.status}`)
    return data
  } catch (e) {
    if (!r.ok) throw new Error(`HTTP ${r.status}: ${text.slice(0, 120)}`)
    throw e
  }
}

export const api = {
  // ── Modes ─────────────────────────────────────────────────────────────────
  getModes: () => fetchJSON('/api/modes'),

  // ── Rooms ─────────────────────────────────────────────────────────────────
  createRoom: (userId, nickname, topic, gameMode, vsAi = false) =>
    fetchJSON('/api/room/create', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, nickname, topic, game_mode: gameMode, vs_ai: vsAi }),
    }),

  getRoom: (roomId, userId = '') => fetchJSON(`/api/room/${roomId}?user_id=${userId}`),

  joinRoom: (roomId, userId, nickname) =>
    fetchJSON(`/api/room/${roomId}/join`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, nickname }),
    }),

  submitMove: (roomId, userId, move) =>
    fetchJSON(`/api/room/${roomId}/move`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, move }),
    }),

  // ── Match history ─────────────────────────────────────────────────────────
  getMyResults: (userId) => fetchJSON(`/api/my/${userId}`),
  getRecent: () => fetchJSON('/api/recent'),

  // ── Result card ───────────────────────────────────────────────────────────
  getCard: (roomId) => fetchJSON(`/api/room/${roomId}/card`),
}
