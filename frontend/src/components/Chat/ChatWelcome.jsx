import { FiMessageSquare, FiDatabase, FiGlobe, FiUser, FiZap } from 'react-icons/fi'

/**
 * Welcome screen shown when no conversation is active
 */
const ChatWelcome = ({ onSuggestionClick }) => {
  const suggestions = [
    {
      icon: <FiDatabase className="w-5 h-5" />,
      title: 'Query Your Data',
      description: 'Ask questions about your database',
      example: 'List all products in the database'
    },
    {
      icon: <FiGlobe className="w-5 h-5" />,
      title: 'Search the Web',
      description: 'Get real-time information from the internet',
      example: 'Search for the latest AI technology trends'
    },
    {
      icon: <FiUser className="w-5 h-5" />,
      title: 'Personal Documents',
      description: 'Search through your uploaded documents',
      example: 'What are my allergies?'
    },
    {
      icon: <FiZap className="w-5 h-5" />,
      title: 'Complex Analysis',
      description: 'Multi-step reasoning and calculations',
      example: 'Compare the features of Python and JavaScript'
    }
  ]

  return (
    <div className="h-full flex flex-col items-center justify-center p-8">
      {/* Logo */}
      <div className="w-20 h-20 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-2xl flex items-center justify-center mb-6 shadow-lg shadow-indigo-500/20">
        <FiMessageSquare className="w-10 h-10 text-white" />
      </div>

      {/* Title */}
      <h2 className="text-2xl font-bold text-gray-800 dark:text-white mb-2 transition-colors">
        How can I help you today?
      </h2>
      <p className="text-gray-500 dark:text-gray-400 mb-8 text-center max-w-md transition-colors">
        I'm your AI assistant powered by multiple specialized agents.
        Ask me anything!
      </p>

      {/* Suggestions Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 w-full max-w-2xl">
        {suggestions.map((suggestion, index) => (
          <button
            key={index}
            onClick={() => onSuggestionClick && onSuggestionClick(suggestion.example)}
            className="flex items-start gap-4 p-4 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-750 rounded-xl text-left transition-all cursor-pointer active:scale-95 border border-transparent dark:border-gray-700 hover:border-gray-200 dark:hover:border-gray-600"
          >
            <div className="p-2 bg-indigo-100 dark:bg-indigo-900/30 text-indigo-600 dark:text-indigo-400 rounded-lg transition-colors">
              {suggestion.icon}
            </div>
            <div>
              <h3 className="font-medium text-gray-800 dark:text-gray-200 transition-colors">{suggestion.title}</h3>
              <p className="text-sm text-gray-500 dark:text-gray-400 mt-1 transition-colors">{suggestion.description}</p>
              <p className="text-sm text-indigo-600 dark:text-indigo-400 mt-2 italic transition-colors">
                "{suggestion.example}"
              </p>
            </div>
          </button>
        ))}
      </div>
    </div>
  )
}

export default ChatWelcome
