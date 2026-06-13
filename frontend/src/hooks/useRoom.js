import { useState, useEffect, useRef } from 'react'
import { api } from '../api'

export function useRoom(roomId, userId = '') {
  const [room, setRoom] = useState(null)
  const [loading, setLoading] = useState(true)
  const intervalRef = useRef(null)

  const fetchRoom = async () => {
    try {
      const data = await api.getRoom(roomId, userId)
      setRoom(data)
      setLoading(false)
      // Stop polling when game is done
      if (data.game_state?.status === 'done') {
        clearInterval(intervalRef.current)
      }
    } catch (e) {
      console.error('useRoom fetch error:', e)
    }
  }

  useEffect(() => {
    if (!roomId) return
    fetchRoom()
    intervalRef.current = setInterval(fetchRoom, 2000)
    return () => clearInterval(intervalRef.current)
  }, [roomId])

  return { room, loading, refresh: fetchRoom }
}
