import { useChat } from '../../hooks/useChat'
import { Plus, MessageCircle } from 'lucide-react'
import clsx from 'clsx'

const ConversationSidebar: React.FC = () => {
  const {
    conversations,
    currentConversation,
    selectConversation,
    startNewConversation,
  } = useChat()

  return (
    <div className="w-64 bg-gray-900 text-white flex flex-col">
      {/* New Chat Button */}
      <div className="p-3">
        <button
          onClick={startNewConversation}
          className="w-full flex items-center gap-2 px-3 py-2 rounded-lg border border-gray-700 hover:bg-gray-800 transition-colors"
        >
          <Plus className="w-4 h-4" />
          <span className="text-sm">New Chat</span>
        </button>
      </div>

      {/* Conversations List */}
      <div className="flex-1 overflow-y-auto custom-scrollbar px-2">
        <div className="space-y-1">
          {conversations.map((conv) => (
            <button
              key={conv.id}
              onClick={() => selectConversation(conv.id)}
              className={clsx(
                'w-full flex items-center gap-2 px-3 py-2 rounded-lg text-left transition-colors',
                currentConversation?.id === conv.id
                  ? 'bg-gray-700'
                  : 'hover:bg-gray-800'
              )}
            >
              <MessageCircle className="w-4 h-4 flex-shrink-0 opacity-70" />
              <span className="text-sm truncate flex-1">
                {conv.title || 'New Conversation'}
              </span>
            </button>
          ))}
        </div>
      </div>

      {/* Footer */}
      <div className="p-3 border-t border-gray-800">
        <div className="text-xs text-gray-500 text-center">
          Powered by LangGraph
        </div>
      </div>
    </div>
  )
}

export default ConversationSidebar
