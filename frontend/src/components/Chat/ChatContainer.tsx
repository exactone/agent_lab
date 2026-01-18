import { useChat } from '../../hooks/useChat'
import MessageList from './MessageList'
import ChatInput from './ChatInput'
import ConversationSidebar from './ConversationSidebar'
import ToolIndicator from './ToolIndicator'
import { AlertCircle, X } from 'lucide-react'

const ChatContainer: React.FC = () => {
  const {
    messages,
    streamingContent,
    isStreaming,
    activeTools,
    error,
    sendMessage,
    clearError,
  } = useChat()

  return (
    <div className="h-full flex">
      {/* Sidebar */}
      <ConversationSidebar />

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Error Banner */}
        {error && (
          <div className="px-4 py-2 bg-red-50 border-b border-red-200 flex items-center justify-between">
            <div className="flex items-center gap-2 text-red-700">
              <AlertCircle className="w-5 h-5" />
              <span className="text-sm">{error}</span>
            </div>
            <button
              onClick={clearError}
              className="text-red-700 hover:text-red-900"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* Tool Indicator */}
        {activeTools.length > 0 && <ToolIndicator tools={activeTools} />}

        {/* Messages */}
        <MessageList
          messages={messages}
          streamingContent={streamingContent}
          isStreaming={isStreaming}
        />

        {/* Input */}
        <ChatInput onSend={sendMessage} disabled={isStreaming} />
      </div>
    </div>
  )
}

export default ChatContainer
