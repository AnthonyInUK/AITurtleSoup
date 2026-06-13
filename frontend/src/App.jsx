import { useState, useEffect, Component } from 'react'
import { Lobby } from './components/Lobby'
import { Room } from './components/Room'

class ErrorBoundary extends Component {
  state = { error: null }
  static getDerivedStateFromError(e) { return { error: e } }
  render() {
    if (this.state.error) return (
      <div className="flex flex-col items-center justify-center h-full gap-4 p-8">
        <div className="text-red-400 text-sm font-mono bg-red-400/10 rounded-xl p-4 w-full max-w-lg">
          <div className="font-bold mb-2">渲染错误</div>
          <div className="text-xs opacity-80">{String(this.state.error)}</div>
        </div>
        <button
          onClick={() => this.setState({ error: null })}
          className="px-4 py-2 rounded-lg text-sm bg-white/10 text-gray-300"
        >返回</button>
      </div>
    )
    return this.props.children
  }
}
// App.css intentionally not imported — Tailwind handles all styles

function uid() {
  return Math.random().toString(36).slice(2, 10) + Date.now().toString(36)
}

function getOrCreateUser() {
  let id = localStorage.getItem('ts_uid')
  if (!id) { id = uid(); localStorage.setItem('ts_uid', id) }
  const name = localStorage.getItem('ts_name')
  return { id, name }
}

export default function App() {
  const [screen, setScreen] = useState('loading')
  const [userId, setUserId] = useState('')
  const [nickname, setNickname] = useState('')
  const [roomId, setRoomId] = useState(null)
  const [nicknameInput, setNicknameInput] = useState('')

  useEffect(() => {
    const { id, name } = getOrCreateUser()
    setUserId(id)
    const params = new URLSearchParams(window.location.search)
    const room = params.get('room')
    if (room) setRoomId(room)

    if (name) {
      setNickname(name)
      setScreen(room ? 'room' : 'lobby')
    } else {
      setScreen('login')
    }
  }, [])

  const handleLogin = (e) => {
    e.preventDefault()
    const name = nicknameInput.trim()
    if (!name) return
    localStorage.setItem('ts_name', name)
    setNickname(name)
    setScreen(roomId ? 'room' : 'lobby')
  }

  const handleEnterRoom = (id) => {
    setRoomId(id)
    setScreen('room')
    window.history.pushState({}, '', `/?room=${id}`)
  }

  const handleBack = () => {
    setRoomId(null)
    setScreen('lobby')
    window.history.pushState({}, '', '/')
  }

  if (screen === 'loading') return null

  if (screen === 'login') {
    return (
      <div className="flex items-center justify-center h-screen">
        <div className="w-full max-w-sm px-6">
          <div className="text-center mb-10">
            <div className="text-3xl font-bold tracking-wider mb-2 bg-gradient-to-br from-[#4a9eff] to-[#9b59ff] bg-clip-text text-transparent">
              turtle-soup
            </div>
            <div className="text-xs text-gray-600">AI 社交派对游戏</div>
          </div>
          <form onSubmit={handleLogin} className="space-y-4">
            <div>
              <label className="text-xs text-gray-500 block mb-2">你的昵称</label>
              <input
                autoFocus
                type="text"
                value={nicknameInput}
                onChange={e => setNicknameInput(e.target.value)}
                placeholder="起个好听的名字…"
                maxLength={16}
                className="w-full rounded-xl border border-white/10 bg-white/[0.03] text-sm text-gray-200 px-4 py-3.5 focus:outline-none focus:border-white/20 placeholder-gray-700"
              />
            </div>
            <button
              type="submit"
              disabled={!nicknameInput.trim()}
              className="w-full py-3.5 rounded-xl text-sm font-semibold disabled:opacity-30 bg-gradient-to-br from-[#4a9eff] to-[#9b59ff] text-[#08080f]"
            >
              进入大厅
            </button>
          </form>
          <p className="text-center text-xs text-gray-700 mt-6">与朋友实时对决，AI 出题 · AI 裁判</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-screen overflow-hidden">
      <header className="flex items-center justify-between px-6 py-3 border-b border-white/5 shrink-0">
        <div className="flex items-center gap-3">
          <span className="text-sm font-bold tracking-wider bg-gradient-to-br from-[#4a9eff] to-[#9b59ff] bg-clip-text text-transparent">
            turtle-soup
          </span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/5 text-gray-600 uppercase tracking-wider">
            multiplayer
          </span>
        </div>
        <div className="flex items-center gap-2 text-xs text-gray-600">
          <div className="w-1.5 h-1.5 rounded-full bg-green-500" />
          {nickname}
        </div>
      </header>
      <div className="flex-1 overflow-hidden">
        {screen === 'lobby' && (
          <Lobby userId={userId} nickname={nickname} onEnterRoom={handleEnterRoom} />
        )}
        {screen === 'room' && roomId && (
          <ErrorBoundary key={roomId}>
            <Room
              roomId={roomId}
              userId={userId}
              nickname={nickname}
              onBack={handleBack}
              onEnterRoom={handleEnterRoom}
            />
          </ErrorBoundary>
        )}
      </div>
    </div>
  )
}
