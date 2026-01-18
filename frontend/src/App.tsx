import { Routes, Route, Navigate } from 'react-router-dom'
import { useAuthStore } from './store/authSlice'
import LoginPage from './pages/LoginPage'
import ChatPage from './pages/ChatPage'
import ProtectedRoute from './components/Auth/ProtectedRoute'

function App() {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)

  return (
    <Routes>
      <Route
        path="/login"
        element={isAuthenticated ? <Navigate to="/chat" /> : <LoginPage />}
      />
      <Route
        path="/chat"
        element={
          <ProtectedRoute>
            <ChatPage />
          </ProtectedRoute>
        }
      />
      <Route path="/" element={<Navigate to={isAuthenticated ? '/chat' : '/login'} />} />
    </Routes>
  )
}

export default App
