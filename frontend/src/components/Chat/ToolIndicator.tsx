import { Search, BookOpen, Database, FileText, Loader2 } from 'lucide-react'

interface ToolIndicatorProps {
  tools: string[]
}

const toolConfig: Record<string, { icon: React.ReactNode; label: string; color: string }> = {
  search: {
    icon: <Search className="w-4 h-4" />,
    label: 'Searching the web',
    color: 'bg-blue-100 text-blue-700 border-blue-200',
  },
  wikipedia: {
    icon: <BookOpen className="w-4 h-4" />,
    label: 'Looking up Wikipedia',
    color: 'bg-green-100 text-green-700 border-green-200',
  },
  rag: {
    icon: <FileText className="w-4 h-4" />,
    label: 'Searching documents',
    color: 'bg-purple-100 text-purple-700 border-purple-200',
  },
  sql: {
    icon: <Database className="w-4 h-4" />,
    label: 'Querying database',
    color: 'bg-orange-100 text-orange-700 border-orange-200',
  },
}

const ToolIndicator: React.FC<ToolIndicatorProps> = ({ tools }) => {
  return (
    <div className="px-4 py-2 border-b border-gray-100 bg-gray-50">
      <div className="max-w-3xl mx-auto flex items-center gap-2 flex-wrap">
        {tools.map((tool) => {
          const config = toolConfig[tool] || {
            icon: <Loader2 className="w-4 h-4 animate-spin" />,
            label: tool,
            color: 'bg-gray-100 text-gray-700 border-gray-200',
          }

          return (
            <div
              key={tool}
              className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-sm border ${config.color}`}
            >
              <Loader2 className="w-3 h-3 animate-spin" />
              {config.icon}
              <span>{config.label}</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default ToolIndicator
