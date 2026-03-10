import api from './api'

/**
 * Authentication service
 */
export const authService = {
  /**
   * Login user
   * @param {Object} credentials - { username, password }
   * @returns {Promise<Object>} Auth response with token
   */
  async login(credentials) {
    const response = await api.post('/auth/login', credentials)
    if (response.data.access_token) {
      localStorage.setItem('access_token', response.data.access_token)
    }
    return response.data
  },

  /**
   * Register new user
   * @param {Object} userData - { username, email, password }
   * @returns {Promise<Object>} Auth response with token
   */
  async register(userData) {
    const response = await api.post('/auth/register', userData)
    if (response.data.access_token) {
      localStorage.setItem('access_token', response.data.access_token)
    }
    return response.data
  },

  /**
   * Logout user
   * @returns {Promise<void>}
   */
  async logout() {
    try {
      await api.post('/auth/logout')
    } finally {
      localStorage.removeItem('access_token')
    }
  },

  /**
   * Get current user profile
   * @returns {Promise<Object>} User data
   */
  async getProfile() {
    const response = await api.get('/auth/me')
    return response.data
  },

  /**
   * Update user profile
   * @param {Object} userData - Updated user data
   * @returns {Promise<Object>} Updated user
   */
  async updateProfile(userData) {
    const response = await api.put('/auth/me', userData)
    return response.data
  },

  /**
   * Get stored token
   * @returns {string|null} Token
   */
  getToken() {
    return localStorage.getItem('access_token')
  },

  /**
   * Check if user is authenticated
   * @returns {boolean}
   */
  isAuthenticated() {
    return !!this.getToken()
  }
}
