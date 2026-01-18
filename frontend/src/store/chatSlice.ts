import { create } from 'zustand'
import type { Conversation, Message, StreamEvent } from '../types'
import { chatApi } from '../api/chat'

interface ChatState {
  conversations: Conversation[]
  currentConversation: Conversation | null
  messages: Message[]
  streamingContent: string
  isStreaming: boolean
  activeTools: string[]
  isLoading: boolean
  error: string | null

  // Actions
  loadConversations: () => Promise<void>
  selectConversation: (conversationId: string) => Promise<void>
  startNewConversation: () => void
  sendMessage: (content: string) => Promise<void>
  handleStreamEvent: (event: StreamEvent) => void
  clearError: () => void
}

export const useChatStore = create<ChatState>((set, get) => ({
  conversations: [],
  currentConversation: null,
  messages: [],
  streamingContent: '',
  isStreaming: false,
  activeTools: [],
  isLoading: false,
  error: null,

  loadConversations: async () => {
    set({ isLoading: true })
    try {
      const conversations = await chatApi.getConversations()
      set({ conversations, isLoading: false })
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : 'Failed to load conversations'
      set({ error: message, isLoading: false })
    }
  },

  selectConversation: async (conversationId: string) => {
    set({ isLoading: true })
    try {
      const conversation = await chatApi.getConversation(conversationId)
      set({
        currentConversation: conversation,
        messages: conversation.messages,
        isLoading: false,
      })
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : 'Failed to load conversation'
      set({ error: message, isLoading: false })
    }
  },

  startNewConversation: () => {
    set({
      currentConversation: null,
      messages: [],
      streamingContent: '',
    })
  },

  sendMessage: async (content: string) => {
    const { currentConversation, messages } = get()

    // Add user message immediately
    const userMessage: Message = {
      id: `temp-${Date.now()}`,
      role: 'user',
      content,
      created_at: new Date().toISOString(),
    }

    set({
      messages: [...messages, userMessage],
      isStreaming: true,
      streamingContent: '',
      activeTools: [],
      error: null,
    })

    try {
      await chatApi.streamChat(
        {
          message: content,
          conversation_id: currentConversation?.id,
        },
        (event) => get().handleStreamEvent(event),
        (error) => {
          set({
            error: error.message,
            isStreaming: false,
          })
        }
      )
    } catch (error: unknown) {
      const message = error instanceof Error ? error.message : 'Failed to send message'
      set({ error: message, isStreaming: false })
    }
  },

  handleStreamEvent: (event: StreamEvent) => {
    const { messages, streamingContent, activeTools } = get()

    switch (event.type) {
      case 'token':
        set({ streamingContent: streamingContent + (event.content || '') })
        break

      case 'tool_start':
        if (event.name) {
          set({ activeTools: [...activeTools, event.name] })
        }
        break

      case 'tool_end':
        if (event.name) {
          set({
            activeTools: activeTools.filter((t) => t !== event.name),
          })
        }
        break

      case 'done':
        // Add assistant message from streamed content
        const assistantMessage: Message = {
          id: event.message_id || `msg-${Date.now()}`,
          role: 'assistant',
          content: get().streamingContent,
          created_at: new Date().toISOString(),
        }

        set({
          messages: [...messages, assistantMessage],
          streamingContent: '',
          isStreaming: false,
          activeTools: [],
        })

        // Update conversation ID if it was a new conversation
        if (event.conversation_id && !get().currentConversation) {
          set({
            currentConversation: {
              id: event.conversation_id,
              title: 'New Conversation',
              created_at: new Date().toISOString(),
              messages: [],
            },
          })
          // Reload conversations list
          get().loadConversations()
        }
        break

      case 'error':
        set({
          error: event.content || 'An error occurred',
          isStreaming: false,
          activeTools: [],
        })
        break
    }
  },

  clearError: () => set({ error: null }),
}))
