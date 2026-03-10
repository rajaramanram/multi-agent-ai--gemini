import { useCallback } from 'react'
import { useAuthStore } from '../store/authStore'
import { authService } from '../services/authService'

/**
 * Authentication hook
 * @returns {Object} Auth state and methods
 */
export const useAuth = () => {
  const { 
    user, 
    isAuthenticated, 
    isLoading,
    error,
    setUser, 
    setToken, 
    setLoading,
    setError,
    logout: storeLogout,
    clearError
  } = useAuthStore()

  const login = useCallback(async (credentials) => {
    setLoading(true)
    setError(null)
    
    try {
      const response = await authService.login(credentials)
      setToken(response.access_token)
      if (response.user) {
        setUser(response.user)
      }
      return response
    } catch (error) {
      const message = error.response?.data?.detail || 'Login failed'
      setError(message)
      throw error
    } finally {
      setLoading(false)
    }
  }, [setToken, setUser, setLoading, setError])

  const register = useCallback(async (userData) => {
    setLoading(true)
    setError(null)
    
    try {
      const response = await authService.register(userData)
      setToken(response.access_token)
      if (response.user) {
        setUser(response.user)
      }
      return response
    } catch (error) {
      const message = error.response?.data?.detail || 'Registration failed'
      setError(message)
      throw error
    } finally {
      setLoading(false)
    }
  }, [setToken, setUser, setLoading, setError])

  const logout = useCallback(async () => {
    try {
      await authService.logout()
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      storeLogout()
    }
  }, [storeLogout])

  const fetchProfile = useCallback(async () => {
    try {
      const profile = await authService.getProfile()
      setUser(profile)
      return profile
    } catch (error) {
      console.error('Failed to fetch profile:', error)
      throw error
    }
  }, [setUser])

  return {
    user,
    isAuthenticated,
    isLoading,
    error,
    login,
    register,
    logout,
    fetchProfile,
    clearError
  }
}
