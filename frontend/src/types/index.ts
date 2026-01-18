// User types
export interface User {
  id: string
  email: string
  created_at: string
}

// Auth types
export interface LoginCredentials {
  email: string
  password: string
}

export interface RegisterCredentials {
  email: string
  password: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
}

// Chat types
export interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  tool_calls?: string
  created_at: string
}

export interface Conversation {
  id: string
  title: string
  created_at: string
  messages: Message[]
}

export interface ChatRequest {
  message: string
  conversation_id?: string
}

// SSE Event types
export interface StreamEvent {
  type: 'token' | 'tool_start' | 'tool_end' | 'error' | 'done'
  content?: string
  name?: string
  result?: string
  conversation_id?: string
  message_id?: string
}

// Task types
export interface AsyncTask {
  task_id: string
  celery_task_id: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  progress: number
  error_message?: string
}

export interface TaskResult {
  task_id: string
  status: string
  result?: {
    conversation_id: string
    message_id: string
    content: string
    intent: string
  }
  progress: number
  created_at: string
  completed_at?: string
}
