import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Bot } from 'lucide-react'

interface StreamingMessageProps {
  content: string
}

const StreamingMessage: React.FC<StreamingMessageProps> = ({ content }) => {
  return (
    <div className="flex gap-3">
      {/* Avatar */}
      <div className="w-8 h-8 rounded-full bg-gray-200 flex items-center justify-center flex-shrink-0">
        <Bot className="w-5 h-5 text-gray-600" />
      </div>

      {/* Message Content */}
      <div className="max-w-[80%] rounded-2xl rounded-bl-md px-4 py-2 message-assistant">
        <div className="markdown-content">
          <ReactMarkdown remarkPlugins={[remarkGfm]}>
            {content}
          </ReactMarkdown>
          <span className="typing-cursor inline-block w-2 h-4 bg-gray-400 ml-0.5" />
        </div>
      </div>
    </div>
  )
}

export default StreamingMessage
