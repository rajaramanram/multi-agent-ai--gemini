import { useEffect, useState, useCallback, useRef } from 'react'

/**
 * WebSocket hook for real-time communication
 * @param {string} url - WebSocket URL
 * @param {Object} options - Configuration options
 * @returns {Object} WebSocket state and methods
 */
export const useWebSocket = (url, options = {}) => {
  const {
    onMessage,
    onOpen,
    onClose,
    onError,
    reconnect = true,
    reconnectInterval = 3000,
    maxRetries = 5
  } = options

  const [isConnected, setIsConnected] = useState(false)
  const [lastMessage, setLastMessage] = useState(null)
  const wsRef = useRef(null)
  const retriesRef = useRef(0)

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    const ws = new WebSocket(url)

    ws.onopen = (event) => {
      setIsConnected(true)
      retriesRef.current = 0
      onOpen && onOpen(event)
    }

    ws.onclose = (event) => {
      setIsConnected(false)
      onClose && onClose(event)

      // Reconnect logic
      if (reconnect && retriesRef.current < maxRetries) {
        retriesRef.current += 1
        setTimeout(connect, reconnectInterval)
      }
    }

    ws.onerror = (event) => {
      onError && onError(event)
    }

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      setLastMessage(data)
      onMessage && onMessage(data)
    }

    wsRef.current = ws
  }, [url, onMessage, onOpen, onClose, onError, reconnect, reconnectInterval, maxRetries])

  const disconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
  }, [])

  const send = useCallback((data) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])

  useEffect(() => {
    connect()
    return () => disconnect()
  }, [connect, disconnect])

  return {
    isConnected,
    lastMessage,
    send,
    connect,
    disconnect
  }
}
