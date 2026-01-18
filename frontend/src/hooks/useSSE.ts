import { useState, useCallback, useRef } from 'react'
import type { StreamEvent } from '../types'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

interface UseSSEOptions {
  onEvent?: (event: StreamEvent) => void
  onError?: (error: Error) => void
  onComplete?: () => void
}

export const useSSE = (options: UseSSEOptions = {}) => {
  const [isConnected, setIsConnected] = useState(false)
  const [content, setContent] = useState('')
  const abortControllerRef = useRef<AbortController | null>(null)

  const startStream = useCallback(
    async (message: string, conversationId?: string) => {
      const token = localStorage.getItem('access_token')

      // Abort any existing connection
      if (abortControllerRef.current) {
        abortControllerRef.current.abort()
      }

      abortControllerRef.current = new AbortController()
      setIsConnected(true)
      setContent('')

      try {
        const response = await fetch(`${API_URL}/api/chat/stream`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({
            message,
            conversation_id: conversationId,
          }),
          signal: abortControllerRef.current.signal,
        })

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`)
        }

        const reader = response.body?.getReader()
        if (!reader) {
          throw new Error('No response body')
        }

        const decoder = new TextDecoder()
        let buffer = ''

        while (true) {
          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const event = JSON.parse(line.slice(6)) as StreamEvent

                if (event.type === 'token' && event.content) {
                  setContent((prev) => prev + event.content)
                }

                options.onEvent?.(event)

                if (event.type === 'done') {
                  options.onComplete?.()
                }
              } catch {
                // Ignore parse errors
              }
            }
          }
        }
      } catch (error) {
        if ((error as Error).name !== 'AbortError') {
          options.onError?.(error as Error)
        }
      } finally {
        setIsConnected(false)
      }
    },
    [options]
  )

  const stopStream = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
      setIsConnected(false)
    }
  }, [])

  return {
    isConnected,
    content,
    startStream,
    stopStream,
  }
}
