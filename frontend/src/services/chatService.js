import api from './api'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

/**
 * Chat service for handling chat operations
 */
export const chatService = {
  /**
   * Send a chat message
   * @param {Object} request - { message, conversation_id, options }
   * @returns {Promise<Object>} Chat response
   */
  async sendMessage(request) {
    const response = await api.post('/api/v1/chat/message', request)
    return response.data
  },

  /**
   * Send a streaming chat message
   * @param {Object} request - { message, conversation_id }
   * @param {Function} onChunk - Callback for each chunk
   * @param {Function} onComplete - Callback when complete
   * @param {Function} onError - Callback on error
   */
  async sendMessageStream(request, onChunk, onComplete, onError) {
    const token = localStorage.getItem('access_token')
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/v1/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(token && { Authorization: `Bearer ${token}` })
        },
        body: JSON.stringify(request)
      })

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`)
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder()

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value, { stream: true })
        
        // Parse SSE format
        const lines = chunk.split('\n')
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6)
            if (data === '[DONE]') {
              onComplete && onComplete()
            } else {
              try {
                const parsed = JSON.parse(data)
                onChunk && onChunk(parsed)
              } catch {
                onChunk && onChunk({ content: data })
              }
            }
          }
        }
      }

      onComplete && onComplete()
    } catch (error) {
      onError && onError(error)
    }
  },

  /**
   * Get conversation history
   * @param {string} conversationId - Conversation ID
   * @returns {Promise<Object>} Conversation with messages
   */
  async getConversation(conversationId) {
    const response = await api.get(`/api/v1/chat/conversations/${conversationId}`)
    return response.data
  },

  /**
   * Get all conversations for user
   * @param {Object} params - { page, limit }
   * @returns {Promise<Array>} List of conversations
   */
  async getConversations(params = {}) {
    const response = await api.get('/api/v1/chat/conversations', { params })
    return response.data
  },

  /**
   * Create new conversation
   * @param {Object} data - { title }
   * @returns {Promise<Object>} New conversation
   */
  async createConversation(data = {}) {
    const response = await api.post('/api/v1/chat/conversations', data)
    return response.data
  },

  /**
   * Delete conversation
   * @param {string} conversationId - Conversation ID
   * @returns {Promise<void>}
   */
  async deleteConversation(conversationId) {
    await api.delete(`/api/v1/chat/conversations/${conversationId}`)
  },

  /**
   * Update conversation title
   * @param {string} conversationId - Conversation ID
   * @param {string} title - New title
   * @returns {Promise<Object>} Updated conversation
   */
  async updateConversationTitle(conversationId, title) {
    const response = await api.patch(`/api/v1/chat/conversations/${conversationId}`, {
      title
    })
    return response.data
  }
}
