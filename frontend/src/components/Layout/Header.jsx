import { Link } from 'react-router-dom'
import { FiSettings, FiLogOut, FiUser, FiSun, FiMoon } from 'react-icons/fi'
import { useAuth } from '../../hooks/useAuth'
import { useUIStore } from '../../store/uiStore'

/**
 * Header component
 */
const Header = () => {
  const { user, logout } = useAuth()
  const { isDarkMode, toggleDarkMode } = useUIStore()

  return (
    <header className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700 px-4 py-3 transition-colors duration-200">
      <div className="flex items-center justify-between">
        {/* Title */}
        <div>
          <h1 className="text-xl font-semibold text-gray-800 dark:text-white">
            Agentic RAG Assistant
          </h1>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-4">
          {/* Dark Mode Toggle */}
          <button
            onClick={toggleDarkMode}
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
            title={isDarkMode ? 'Light Mode' : 'Dark Mode'}
          >
            {isDarkMode ? (
              <FiSun className="w-5 h-5 text-gray-600 dark:text-gray-300" />
            ) : (
              <FiMoon className="w-5 h-5 text-gray-600 dark:text-gray-300" />
            )}
          </button>

          {/* Settings */}
          <Link
            to="/settings"
            className="p-2 hover:bg-gray-100 dark:hover:bg-gray-700 rounded-lg transition-colors"
            title="Settings"
          >
            <FiSettings className="w-5 h-5 text-gray-600 dark:text-gray-300" />
          </Link>

          {/* User Menu */}
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-2 px-3 py-2 bg-gray-100 dark:bg-gray-700 rounded-lg transition-colors">
              <FiUser className="w-4 h-4 text-gray-600 dark:text-gray-300" />
              <span className="text-sm text-gray-700 dark:text-gray-200">
                {user?.username || 'User'}
              </span>
            </div>

            <button
              onClick={logout}
              className="p-2 hover:bg-red-50 dark:hover:bg-red-900/30 rounded-lg transition-colors"
              title="Logout"
            >
              <FiLogOut className="w-5 h-5 text-gray-600 dark:text-gray-300 hover:text-red-500 dark:hover:text-red-400" />
            </button>
          </div>
        </div>
      </div>
    </header>
  )
}

export default Header
