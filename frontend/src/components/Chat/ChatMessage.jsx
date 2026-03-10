import React from 'react'
import PropTypes from 'prop-types'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { FiUser, FiCpu, FiExternalLink } from 'react-icons/fi'
import { formatTime } from '../../utils/formatters'
import { cn } from '../../utils/helpers'

/**
 * Individual chat message component
 */
const ChatMessage = ({ message, isStreaming }) => {
  const isUser = message.role === 'user'

  return (
    <div
      className={cn(
        'flex gap-4',
        isUser ? 'flex-row-reverse' : 'flex-row'
      )}
    >
      {/* Avatar */}
      <div
        className={cn(
          'flex-shrink-0 w-10 h-10 rounded-full flex items-center justify-center',
          isUser ? 'bg-indigo-600' : 'bg-gray-700'
        )}
      >
        {isUser ? (
          <FiUser className="w-5 h-5 text-white" />
        ) : (
          <FiCpu className="w-5 h-5 text-white" />
        )}
      </div>

      {/* Message Content */}
      <div
        className={cn(
          'flex-1 max-w-3xl',
          isUser ? 'text-right' : 'text-left'
        )}
      >
        {/* Message Bubble */}
        <div
          className={cn(
            'inline-block p-4 rounded-2xl',
            isUser
              ? 'bg-indigo-600 text-white rounded-tr-sm'
              : 'bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-100 rounded-tl-sm'
          )}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <div className="markdown-content prose prose-sm max-w-none dark:prose-invert">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  // Make inline citations like [1], [2] clickable
                  p: ({ node, children, ...props }) => {
                    // Process text to make citations clickable
                    const processedChildren = React.Children.map(children, child => {
                      if (typeof child === 'string') {
                        // Match citation patterns like [1], [2], etc.
                        const parts = child.split(/(\[\d+\])/g);
                        return parts.map((part, i) => {
                          const match = part.match(/^\[(\d+)\]$/);
                          if (match && message.sources) {
                            const index = parseInt(match[1]) - 1;
                            const source = message.sources[index];
                            if (source) {
                              return (
                                <a
                                  key={i}
                                  href={source.url}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="inline-flex items-center text-indigo-600 dark:text-indigo-400 hover:text-indigo-800 dark:hover:text-indigo-300 font-semibold no-underline"
                                  title={source.title || source.url}
                                >
                                  [{match[1]}]
                                </a>
                              );
                            }
                          }
                          return part;
                        });
                      }
                      return child;
                    });
                    return <p {...props}>{processedChildren}</p>;
                  }
                }}
              >
                {message.content}
              </ReactMarkdown>
              {isStreaming && (
                <span className="inline-block w-2 h-4 bg-gray-500 dark:bg-gray-400 animate-pulse ml-1" />
              )}
            </div>
          )}
        </div>

        {/* Timestamp */}
        {message.timestamp && (
          <p className="text-xs text-gray-400 dark:text-gray-500 mt-1">
            {formatTime(message.timestamp)}
          </p>
        )}

        {/* Sources */}
        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="mt-4 p-3 bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700">
            <p className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3 flex items-center gap-2">
              <FiExternalLink className="w-4 h-4" />
              Sources
            </p>
            <div className="space-y-2">
              {message.sources.map((source, index) => (
                <div
                  key={index}
                  className="group flex items-start gap-2 p-2 rounded hover:bg-gray-50 dark:hover:bg-gray-750 transition-colors"
                >
                  <span className="flex-shrink-0 w-6 h-6 rounded-full bg-indigo-100 dark:bg-indigo-900/50 text-indigo-700 dark:text-indigo-300 text-xs font-semibold flex items-center justify-center">
                    {index + 1}
                  </span>
                  <div className="flex-1 min-w-0">
                    <a
                      href={source.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-sm font-medium text-gray-900 dark:text-white hover:text-indigo-600 dark:hover:text-indigo-400 line-clamp-1 block"
                    >
                      {source.title || source.domain || 'Source'}
                    </a>
                    <a
                      href={source.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs text-gray-500 dark:text-gray-400 hover:text-indigo-500 dark:hover:text-indigo-400 truncate block mt-0.5"
                    >
                      {source.url}
                    </a>
                  </div>
                  <a
                    href={source.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity"
                  >
                    <FiExternalLink className="w-4 h-4 text-gray-400 dark:text-gray-500 hover:text-indigo-600 dark:hover:text-indigo-400" />
                  </a>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Follow-up Questions */}
        {!isUser && message.followUps && message.followUps.length > 0 && (
          <div className="mt-3">
            <p className="text-xs font-medium text-gray-500 dark:text-gray-400 mb-2">Related questions:</p>
            <div className="space-y-1">
              {message.followUps.map((question, index) => (
                <button
                  key={index}
                  className="block w-full text-left px-3 py-2 bg-indigo-50 dark:bg-gray-800 hover:bg-indigo-100 dark:hover:bg-gray-700 rounded-lg text-sm text-indigo-700 dark:text-indigo-300 transition-colors"
                >
                  {question}
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

ChatMessage.propTypes = {
  message: PropTypes.shape({
    id: PropTypes.string,
    content: PropTypes.string.isRequired,
    role: PropTypes.oneOf(['user', 'assistant', 'system']).isRequired,
    timestamp: PropTypes.string,
    sources: PropTypes.arrayOf(
      PropTypes.shape({
        title: PropTypes.string,
        url: PropTypes.string
      })
    ),
    followUps: PropTypes.arrayOf(PropTypes.string)
  }).isRequired,
  isStreaming: PropTypes.bool
}

export default ChatMessage
