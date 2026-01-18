import { useNavigate } from 'react-router-dom'
import LoginForm from '../components/Auth/LoginForm'
import { MessageSquare } from 'lucide-react'

const LoginPage: React.FC = () => {
  const navigate = useNavigate()

  const handleSuccess = () => {
    navigate('/chat')
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 to-primary-100 flex items-center justify-center p-4">
      <div className="w-full max-w-md">
        {/* Logo */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-16 h-16 bg-primary-600 rounded-2xl mb-4">
            <MessageSquare className="w-8 h-8 text-white" />
          </div>
          <h1 className="text-3xl font-bold text-gray-900">LangGraph Chatbot</h1>
          <p className="text-gray-600 mt-2">
            Intelligent conversations powered by AI
          </p>
        </div>

        {/* Login Form */}
        <LoginForm onSuccess={handleSuccess} />

        {/* Features */}
        <div className="mt-8 grid grid-cols-2 gap-4 text-center text-sm text-gray-600">
          <div className="p-3 bg-white/50 rounded-lg">
            <div className="font-medium text-gray-900">Web Search</div>
            <div>Real-time information</div>
          </div>
          <div className="p-3 bg-white/50 rounded-lg">
            <div className="font-medium text-gray-900">Wikipedia</div>
            <div>Factual knowledge</div>
          </div>
          <div className="p-3 bg-white/50 rounded-lg">
            <div className="font-medium text-gray-900">RAG</div>
            <div>Document search</div>
          </div>
          <div className="p-3 bg-white/50 rounded-lg">
            <div className="font-medium text-gray-900">SQL</div>
            <div>Database queries</div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default LoginPage
