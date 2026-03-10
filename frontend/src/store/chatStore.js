import { create } from 'zustand'

/**
 * Chat store using Zustand
 */
export const useChatStore = create((set, get) => ({
  conversations: [],
  currentConversation: null,
  messages: [],
  isLoading: false,
  isStreaming: false,
  error: null,

  setConversations: (conversations) => set({ conversations }),
  
  setCurrentConversation: (conversation) => set({ 
    currentConversation: conversation,
    messages: conversation?.messages || []
  }),
  
  addConversation: (conversation) => set((state) => ({
    conversations: [conversation, ...state.conversations]
  })),
  
  updateConversation: (id, updates) => set((state) => ({
    conversations: state.conversations.map((conv) =>
      conv.id === id ? { ...conv, ...updates } : conv
    )
  })),
  
  deleteConversation: (id) => set((state) => ({
    conversations: state.conversations.filter((conv) => conv.id !== id),
    currentConversation: state.currentConversation?.id === id 
      ? null 
      : state.currentConversation
  })),
  
  setMessages: (messages) => set({ messages }),
  
  addMessage: (message) => set((state) => ({
    messages: [...state.messages, message]
  })),
  
  updateMessage: (id, updates) => set((state) => ({
    messages: state.messages.map((msg) =>
      msg.id === id ? { ...msg, ...updates } : msg
    )
  })),
  
  appendToLastMessage: (content) => set((state) => {
    const messages = [...state.messages]
    if (messages.length > 0) {
      const lastMessage = messages[messages.length - 1]
      messages[messages.length - 1] = {
        ...lastMessage,
        content: lastMessage.content + content
      }
    }
    return { messages }
  }),
  
  setIsLoading: (isLoading) => set({ isLoading }),
  
  setIsStreaming: (isStreaming) => set({ isStreaming }),
  
  setError: (error) => set({ error }),
  
  clearMessages: () => set({ messages: [] }),
  
  clearError: () => set({ error: null })
}))
