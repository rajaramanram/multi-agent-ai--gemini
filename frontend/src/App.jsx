import { useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { useUIStore } from './store/uiStore'
// import { useAuthStore } from './store/authStore'

// Layout Components
import Layout from './components/Layout/Layout'
// import AuthLayout from './components/Layout/AuthLayout'

// Page Components
import ChatPage from './components/Chat/ChatPage'
// import LoginPage from './components/Auth/LoginPage'
// import RegisterPage from './components/Auth/RegisterPage'
import SettingsPage from './components/Settings/SettingsPage'

// Protected Route Component - DISABLED
// const ProtectedRoute = ({ children }) => {
//   const isAuthenticated = useAuthStore((state) => state.isAuthenticated)
//   
//   if (!isAuthenticated) {
//     return <Navigate to="/login" replace />
//   }
//   
//   return children
// }

function App() {
  const isDarkMode = useUIStore((state) => state.isDarkMode)

  useEffect(() => {
    document.title = 'Technology Agentic RAG System'
  }, [])

  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
  }, [isDarkMode])

  return (
    <Routes>
      {/* Auth Routes - DISABLED */}
      {/* <Route element={<AuthLayout />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
      </Route> */}

      {/* Main Routes - Authentication Disabled */}
      <Route element={<Layout />}>
        {/* Protected Routes - Now Accessible Without Authentication */}
        <Route path="/" element={<ChatPage />} />
        <Route path="/chat" element={<ChatPage />} />
        <Route path="/chat/:conversationId" element={<ChatPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>

      {/* Fallback */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default App
