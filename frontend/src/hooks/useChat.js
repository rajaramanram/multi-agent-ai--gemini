import { useCallback, useRef } from 'react'
import { useChatStore } from '../store/chatStore'
import { chatService } from '../services/chatService'

/**
 * Chat hook for managing chat state and operations
 * @returns {Object} Chat state and methods
 */
export const useChat = () => {
  const {
    conversations,
    currentConversation,
    messages,
    isLoading,
    isStreaming,
    error,
    setConversations,
    setCurrentConversation,
    addConversation,
    deleteConversation: storeDeleteConversation,
    setMessages,
    addMessage,
    updateMessage,
    appendToLastMessage,
    setIsLoading,
    setIsStreaming,
    setError,
    clearMessages,
    clearError
  } = useChatStore()

  const abortControllerRef = useRef(null)

  /**
   * Send a message (non-streaming)
   */
  const sendMessage = useCallback(async (content) => {
    if (!content.trim()) return

    const userMessage = {
      id: `user_${Date.now()}`,
      content,
      role: 'user',
      timestamp: new Date().toISOString()
    }

    addMessage(userMessage)
    setIsLoading(true)
    setError(null)

    try {
      const response = await chatService.sendMessage({
        message: content,
        conversation_id: currentConversation?.id,
        user_id: 'test_user_123'  // Test user for personal_info agent
      })

      const assistantMessage = {
        id: `assistant_${Date.now()}`,
        content: response.message || response.response,
        role: 'assistant',
        timestamp: new Date().toISOString(),
        sources: response.sources || [],
        followUps: response.follow_ups || []
      }

      addMessage(assistantMessage)

      // Update conversation if new
      if (response.conversation_id && !currentConversation) {
        setCurrentConversation({
          id: response.conversation_id,
          title: content.slice(0, 50),
          messages: [userMessage, assistantMessage],
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        })
      }

      return response
    } catch (err) {
      const errorMessage = err.response?.data?.detail || err.message || 'Failed to send message'
      setError(errorMessage)
      throw err
    } finally {
      setIsLoading(false)
    }
  }, [currentConversation, addMessage, setCurrentConversation, setIsLoading, setError])

  /**
   * Send a message with streaming response
   */
  const sendMessageStream = useCallback(async (content, options = {}) => {
    if (!content.trim() && (!options.attachments || options.attachments.length === 0)) return

    const userMessage = {
      id: `user_${Date.now()}`,
      content,
      role: 'user',
      timestamp: new Date().toISOString(),
      attachments: options.attachments || []
    }

    addMessage(userMessage)

    const assistantMessage = {
      id: `assistant_${Date.now()}`,
      content: '',
      role: 'assistant',
      timestamp: new Date().toISOString(),
      sources: [],
      followUps: []
    }

    addMessage(assistantMessage)
    setIsStreaming(true)
    setError(null)

    try {
      await chatService.sendMessageStream(
        {
          message: content,
          conversation_id: currentConversation?.id,
          attachments: options.attachments || [],
          mode: options.mode || 'single',
          user_id: 'test_user_123'  // Test user for personal_info agent
        },
        // On chunk
        (chunk) => {
          if (chunk.content) {
            appendToLastMessage(chunk.content)
          }
          if (chunk.sources) {
            updateMessage(assistantMessage.id, { sources: chunk.sources })
          }
          if (chunk.follow_ups) {
            updateMessage(assistantMessage.id, { followUps: chunk.follow_ups })
          }
        },
        // On complete
        () => {
          setIsStreaming(false)
        },
        // On error
        (error) => {
          setError(error.message)
          setIsStreaming(false)
        }
      )
    } catch (err) {
      setError(err.message)
      setIsStreaming(false)
    }
  }, [currentConversation, addMessage, appendToLastMessage, updateMessage, setIsStreaming, setError])

  /**
   * Stop streaming response
   */
  const stopStreaming = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
      abortControllerRef.current = null
    }
    setIsStreaming(false)
  }, [setIsStreaming])

  /**
   * Load conversations
   */
  const loadConversations = useCallback(async () => {
    try {
      const data = await chatService.getConversations()
      setConversations(data.conversations || data)
    } catch (err) {
      console.error('Failed to load conversations:', err)
    }
  }, [setConversations])

  /**
   * Load a specific conversation
   */
  const loadConversation = useCallback(async (conversationId) => {
    setIsLoading(true)
    try {
      const data = await chatService.getConversation(conversationId)
      setCurrentConversation(data)
      setMessages(data.messages || [])
    } catch (err) {
      setError('Failed to load conversation')
    } finally {
      setIsLoading(false)
    }
  }, [setCurrentConversation, setMessages, setIsLoading, setError])

  /**
   * Create new conversation
   */
  const createConversation = useCallback(async (title = 'New Chat') => {
    try {
      const data = await chatService.createConversation({ title })
      addConversation(data)
      setCurrentConversation(data)
      clearMessages()
      return data
    } catch (err) {
      setError('Failed to create conversation')
      throw err
    }
  }, [addConversation, setCurrentConversation, clearMessages, setError])

  /**
   * Delete conversation
   */
  const deleteConversation = useCallback(async (conversationId) => {
    try {
      await chatService.deleteConversation(conversationId)
      storeDeleteConversation(conversationId)
    } catch (err) {
      setError('Failed to delete conversation')
      throw err
    }
  }, [storeDeleteConversation, setError])

  /**
   * Start a new chat
   */
  const startNewChat = useCallback(() => {
    setCurrentConversation(null)
    clearMessages()
    clearError()
  }, [setCurrentConversation, clearMessages, clearError])

  return {
    // State
    conversations,
    currentConversation,
    messages,
    isLoading,
    isStreaming,
    error,

    // Methods
    sendMessage,
    sendMessageStream,
    stopStreaming,
    loadConversations,
    loadConversation,
    createConversation,
    deleteConversation,
    startNewChat,
    clearError
  }
}
