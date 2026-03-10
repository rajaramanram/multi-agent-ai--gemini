import { useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { useChat } from '../../hooks/useChat'
import ChatMessages from './ChatMessages'
import ChatInput from './ChatInput'
import ChatWelcome from './ChatWelcome'

/**
 * Main chat page component
 */
const ChatPage = () => {
  const { conversationId } = useParams()
  const {
    messages,
    isLoading,
    isStreaming,
    loadConversation,
    loadConversations,
    sendMessageStream
  } = useChat()

  const handleSuggestionClick = async (text) => {
    if (isLoading || isStreaming) return
    try {
      await sendMessageStream(text)
    } catch (error) {
      console.error('Failed to send suggestion:', error)
    }
  }

  useEffect(() => {
    loadConversations()
  }, [loadConversations])

  useEffect(() => {
    if (conversationId) {
      loadConversation(conversationId)
    }
  }, [conversationId, loadConversation])

  return (
    <div className="flex flex-col h-full bg-white rounded-lg shadow-sm">
      {/* Messages Area */}
      <div className="flex-1 overflow-hidden">
        {messages.length === 0 ? (
          <ChatWelcome onSuggestionClick={handleSuggestionClick} />
        ) : (
          <ChatMessages
            messages={messages}
            isLoading={isLoading}
            isStreaming={isStreaming}
          />
        )}
      </div>

      {/* Input Area */}
      <div className="border-t border-gray-200 p-4">
        <ChatInput disabled={isLoading || isStreaming} />
      </div>
    </div>
  )
}

export default ChatPage
