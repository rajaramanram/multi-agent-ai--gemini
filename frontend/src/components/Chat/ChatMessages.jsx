import { useEffect, useRef } from 'react'
import PropTypes from 'prop-types'
import ChatMessage from './ChatMessage'
import { Spinner } from '../Common'

/**
 * Chat messages container with auto-scroll
 */
const ChatMessages = ({ messages, isLoading, isStreaming }) => {
  const containerRef = useRef(null)
  const bottomRef = useRef(null)

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' })
    }
  }, [messages, isStreaming])

  return (
    <div
      ref={containerRef}
      className="h-full overflow-y-auto p-4 space-y-4"
    >
      {messages.map((message, index) => (
        <ChatMessage
          key={message.id || index}
          message={message}
          isStreaming={isStreaming && index === messages.length - 1 && message.role === 'assistant'}
        />
      ))}

      {isLoading && !isStreaming && (
        <div className="flex items-center gap-3 p-4">
          <Spinner size="sm" />
          <span className="text-gray-500 dark:text-gray-400">Thinking...</span>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}

ChatMessages.propTypes = {
  messages: PropTypes.arrayOf(
    PropTypes.shape({
      id: PropTypes.string,
      content: PropTypes.string.isRequired,
      role: PropTypes.oneOf(['user', 'assistant', 'system']).isRequired,
      timestamp: PropTypes.string,
      sources: PropTypes.array,
      followUps: PropTypes.array
    })
  ).isRequired,
  isLoading: PropTypes.bool,
  isStreaming: PropTypes.bool
}

export default ChatMessages
