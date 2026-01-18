import apiClient from './client'
import type { ChatRequest, Conversation, StreamEvent, AsyncTask, TaskResult } from '../types'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const chatApi = {
  // Get all conversations
  getConversations: async (): Promise<Conversation[]> => {
    const response = await apiClient.get<Conversation[]>('/api/chat/conversations')
    return response.data
  },

  // Get single conversation with messages
  getConversation: async (conversationId: string): Promise<Conversation> => {
    const response = await apiClient.get<Conversation>(
      `/api/chat/conversations/${conversationId}`
    )
    return response.data
  },

  // Stream chat response using SSE
  streamChat: async (
    request: ChatRequest,
    onEvent: (event: StreamEvent) => void,
    onError: (error: Error) => void
  ): Promise<void> => {
    const token = localStorage.getItem('access_token')

    try {
      const response = await fetch(`${API_URL}/api/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(request),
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
              const data = JSON.parse(line.slice(6))
              onEvent(data as StreamEvent)
            } catch {
              // Ignore parse errors for incomplete JSON
            }
          }
        }
      }
    } catch (error) {
      onError(error as Error)
    }
  },

  // Sync chat (non-streaming)
  sendMessage: async (request: ChatRequest) => {
    const response = await apiClient.post('/api/chat/', request)
    return response.data
  },

  // Create async task
  createTask: async (request: ChatRequest): Promise<AsyncTask> => {
    const response = await apiClient.post<AsyncTask>('/api/tasks/', {
      ...request,
      task_type: 'chat',
    })
    return response.data
  },

  // Get task status
  getTaskStatus: async (taskId: string): Promise<AsyncTask> => {
    const response = await apiClient.get<AsyncTask>(`/api/tasks/${taskId}`)
    return response.data
  },

  // Get task result
  getTaskResult: async (taskId: string): Promise<TaskResult> => {
    const response = await apiClient.get<TaskResult>(`/api/tasks/${taskId}/result`)
    return response.data
  },

  // Cancel task
  cancelTask: async (taskId: string): Promise<void> => {
    await apiClient.delete(`/api/tasks/${taskId}`)
  },
}
