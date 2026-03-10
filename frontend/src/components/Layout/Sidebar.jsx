import { useNavigate } from 'react-router-dom'
import { FiPlus, FiMessageSquare, FiTrash2, FiMenu } from 'react-icons/fi'
import { useChat } from '../../hooks/useChat'
import { useUIStore } from '../../store/uiStore'
import { truncate, formatRelativeTime } from '../../utils/formatters'

/**
 * Sidebar with conversation list
 */
const Sidebar = () => {
  const navigate = useNavigate()
  const { sidebarOpen, toggleSidebar } = useUIStore()
  const { 
    conversations, 
    currentConversation, 
    startNewChat,
    deleteConversation,
    loadConversation
  } = useChat()

  const handleNewChat = () => {
    startNewChat()
    navigate('/chat')
  }

  const handleSelectConversation = (conversation) => {
    loadConversation(conversation.id)
    navigate(`/chat/${conversation.id}`)
  }

  const handleDeleteConversation = async (e, conversationId) => {
    e.stopPropagation()
    if (window.confirm('Delete this conversation?')) {
      await deleteConversation(conversationId)
    }
  }

  if (!sidebarOpen) {
    return (
      <button
        onClick={toggleSidebar}
        className="fixed top-4 left-4 z-50 p-2 bg-white rounded-lg shadow-md hover:bg-gray-100"
      >
        <FiMenu className="w-5 h-5" />
      </button>
    )
  }

  return (
    <aside className="fixed left-0 top-0 h-full w-64 bg-gray-900 text-white flex flex-col z-40">
      {/* Header */}
      <div className="p-4 border-b border-gray-700">
        <button
          onClick={handleNewChat}
          className="w-full flex items-center justify-center gap-2 px-4 py-2 bg-indigo-600 hover:bg-indigo-700 rounded-lg transition-colors"
        >
          <FiPlus className="w-5 h-5" />
          <span>New Chat</span>
        </button>
      </div>

      {/* Conversation List */}
      <div className="flex-1 overflow-y-auto p-2">
        {conversations.length === 0 ? (
          <p className="text-gray-500 text-center py-4 text-sm">
            No conversations yet
          </p>
        ) : (
          <ul className="space-y-1">
            {conversations.map((conversation) => (
              <li key={conversation.id}>
                <button
                  onClick={() => handleSelectConversation(conversation)}
                  className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-left transition-colors ${
                    currentConversation?.id === conversation.id
                      ? 'bg-gray-700'
                      : 'hover:bg-gray-800'
                  }`}
                >
                  <FiMessageSquare className="w-4 h-4 flex-shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-sm truncate">
                      {truncate(conversation.title, 25)}
                    </p>
                    <p className="text-xs text-gray-500">
                      {formatRelativeTime(conversation.updated_at)}
                    </p>
                  </div>
                  <button
                    onClick={(e) => handleDeleteConversation(e, conversation.id)}
                    className="p-1 hover:bg-gray-600 rounded opacity-0 group-hover:opacity-100 transition-opacity"
                  >
                    <FiTrash2 className="w-4 h-4 text-gray-400 hover:text-red-400" />
                  </button>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Footer */}
      <div className="p-4 border-t border-gray-700">
        <button
          onClick={toggleSidebar}
          className="w-full text-sm text-gray-400 hover:text-white"
        >
          Hide Sidebar
        </button>
      </div>
    </aside>
  )
}

export default Sidebar
