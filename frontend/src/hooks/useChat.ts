import { useEffect } from 'react'
import { useChatStore } from '../store/chatSlice'

export const useChat = () => {
  const {
    conversations,
    currentConversation,
    messages,
    streamingContent,
    isStreaming,
    activeTools,
    isLoading,
    error,
    loadConversations,
    selectConversation,
    startNewConversation,
    sendMessage,
    clearError,
  } = useChatStore()

  useEffect(() => {
    loadConversations()
  }, [loadConversations])

  return {
    conversations,
    currentConversation,
    messages,
    streamingContent,
    isStreaming,
    activeTools,
    isLoading,
    error,
    loadConversations,
    selectConversation,
    startNewConversation,
    sendMessage,
    clearError,
  }
}
