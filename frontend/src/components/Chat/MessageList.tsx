import { useEffect, useRef } from 'react'
import type { Message } from '../../types'
import MessageItem from './MessageItem'
import StreamingMessage from './StreamingMessage'

interface MessageListProps {
  messages: Message[]
  streamingContent: string
  isStreaming: boolean
}

const MessageList: React.FC<MessageListProps> = ({
  messages,
  streamingContent,
  isStreaming,
}) => {
  const bottomRef = useRef<HTMLDivElement>(null)

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, streamingContent])

  return (
    <div className="flex-1 overflow-y-auto custom-scrollbar px-4 py-6">
      <div className="max-w-3xl mx-auto space-y-4">
        {messages.length === 0 && !isStreaming && (
          <div className="text-center py-12">
            <h2 className="text-2xl font-semibold text-gray-700 mb-2">
              How can I help you today?
            </h2>
            <p className="text-gray-500">
              Ask me anything - I can search the web, look up Wikipedia, query
              databases, and more.
            </p>
          </div>
        )}

        {messages.map((message) => (
          <MessageItem key={message.id} message={message} />
        ))}

        {isStreaming && streamingContent && (
          <StreamingMessage content={streamingContent} />
        )}

        {isStreaming && !streamingContent && (
          <div className="flex items-center gap-2 text-gray-500">
            <div className="flex gap-1">
              <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
              <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
              <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
            </div>
            <span className="text-sm">Thinking...</span>
          </div>
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  )
}

export default MessageList
