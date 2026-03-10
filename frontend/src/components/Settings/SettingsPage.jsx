import { useState } from 'react'
import { FiUser, FiLock, FiMoon, FiSun, FiBell, FiGlobe, FiDatabase, FiSave } from 'react-icons/fi'
import { useAuth } from '../../hooks/useAuth'
import { Button, Input } from '../Common'

/**
 * Settings page component
 */
const SettingsPage = () => {
  const { user } = useAuth()
  const [activeTab, setActiveTab] = useState('profile')
  const [isDark, setIsDark] = useState(false)
  const [notifications, setNotifications] = useState(true)
  const [isSaving, setIsSaving] = useState(false)

  const tabs = [
    { id: 'profile', label: 'Profile', icon: <FiUser /> },
    { id: 'security', label: 'Security', icon: <FiLock /> },
    { id: 'appearance', label: 'Appearance', icon: <FiMoon /> },
    { id: 'notifications', label: 'Notifications', icon: <FiBell /> },
    { id: 'data', label: 'Data Sources', icon: <FiDatabase /> }
  ]

  const handleSave = async () => {
    setIsSaving(true)
    // Simulate save
    await new Promise(resolve => setTimeout(resolve, 1000))
    setIsSaving(false)
  }

  return (
    <div className="max-w-4xl mx-auto p-6">
      <h1 className="text-2xl font-bold text-gray-800 mb-6">Settings</h1>

      <div className="flex gap-6">
        {/* Sidebar Tabs */}
        <div className="w-48 flex-shrink-0">
          <nav className="space-y-1">
            {tabs.map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`w-full flex items-center gap-3 px-4 py-2 rounded-lg text-left transition-colors ${
                  activeTab === tab.id
                    ? 'bg-indigo-50 text-indigo-600'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                {tab.icon}
                <span>{tab.label}</span>
              </button>
            ))}
          </nav>
        </div>

        {/* Content Area */}
        <div className="flex-1 bg-white rounded-xl shadow-sm p-6">
          {activeTab === 'profile' && (
            <div className="space-y-6">
              <h2 className="text-lg font-semibold text-gray-800">Profile Settings</h2>
              
              <div className="flex items-center gap-4">
                <div className="w-20 h-20 bg-indigo-100 rounded-full flex items-center justify-center text-indigo-600 text-2xl font-bold">
                  {user?.name?.charAt(0) || 'U'}
                </div>
                <Button variant="outline" size="sm">Change Photo</Button>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <Input
                  label="First Name"
                  defaultValue={user?.name?.split(' ')[0] || ''}
                  placeholder="Enter first name"
                />
                <Input
                  label="Last Name"
                  defaultValue={user?.name?.split(' ')[1] || ''}
                  placeholder="Enter last name"
                />
              </div>

              <Input
                label="Email"
                type="email"
                defaultValue={user?.email || ''}
                placeholder="Enter email"
              />

              <Input
                label="Bio"
                placeholder="Tell us about yourself"
              />
            </div>
          )}

          {activeTab === 'security' && (
            <div className="space-y-6">
              <h2 className="text-lg font-semibold text-gray-800">Security Settings</h2>

              <Input
                label="Current Password"
                type="password"
                placeholder="Enter current password"
              />

              <Input
                label="New Password"
                type="password"
                placeholder="Enter new password"
              />

              <Input
                label="Confirm New Password"
                type="password"
                placeholder="Confirm new password"
              />

              <div className="pt-4 border-t border-gray-200">
                <h3 className="font-medium text-gray-800 mb-3">Two-Factor Authentication</h3>
                <p className="text-sm text-gray-500 mb-3">
                  Add an extra layer of security to your account
                </p>
                <Button variant="outline">Enable 2FA</Button>
              </div>
            </div>
          )}

          {activeTab === 'appearance' && (
            <div className="space-y-6">
              <h2 className="text-lg font-semibold text-gray-800">Appearance Settings</h2>

              <div className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                <div className="flex items-center gap-3">
                  {isDark ? <FiMoon className="w-5 h-5" /> : <FiSun className="w-5 h-5" />}
                  <div>
                    <p className="font-medium text-gray-800">Dark Mode</p>
                    <p className="text-sm text-gray-500">Toggle dark theme</p>
                  </div>
                </div>
                <button
                  onClick={() => setIsDark(!isDark)}
                  className={`w-12 h-6 rounded-full transition-colors ${
                    isDark ? 'bg-indigo-600' : 'bg-gray-300'
                  }`}
                >
                  <div
                    className={`w-5 h-5 bg-white rounded-full shadow transform transition-transform ${
                      isDark ? 'translate-x-6' : 'translate-x-0.5'
                    }`}
                  />
                </button>
              </div>

              <div>
                <h3 className="font-medium text-gray-800 mb-3">Font Size</h3>
                <div className="flex gap-2">
                  {['Small', 'Medium', 'Large'].map(size => (
                    <button
                      key={size}
                      className="px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg text-sm transition-colors"
                    >
                      {size}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'notifications' && (
            <div className="space-y-6">
              <h2 className="text-lg font-semibold text-gray-800">Notification Settings</h2>

              {[
                { label: 'Email Notifications', desc: 'Receive updates via email' },
                { label: 'Push Notifications', desc: 'Browser push notifications' },
                { label: 'Query Alerts', desc: 'Get notified when queries complete' },
                { label: 'System Updates', desc: 'Updates about new features' }
              ].map((item, index) => (
                <div key={index} className="flex items-center justify-between p-4 bg-gray-50 rounded-lg">
                  <div>
                    <p className="font-medium text-gray-800">{item.label}</p>
                    <p className="text-sm text-gray-500">{item.desc}</p>
                  </div>
                  <button
                    onClick={() => setNotifications(!notifications)}
                    className={`w-12 h-6 rounded-full transition-colors ${
                      notifications ? 'bg-indigo-600' : 'bg-gray-300'
                    }`}
                  >
                    <div
                      className={`w-5 h-5 bg-white rounded-full shadow transform transition-transform ${
                        notifications ? 'translate-x-6' : 'translate-x-0.5'
                      }`}
                    />
                  </button>
                </div>
              ))}
            </div>
          )}

          {activeTab === 'data' && (
            <div className="space-y-6">
              <h2 className="text-lg font-semibold text-gray-800">Data Sources</h2>

              <div className="space-y-4">
                {[
                  { name: 'PostgreSQL Database', status: 'Connected', icon: <FiDatabase /> },
                  { name: 'Web Search API', status: 'Connected', icon: <FiGlobe /> },
                  { name: 'Vector Store (Qdrant)', status: 'Connected', icon: <FiDatabase /> }
                ].map((source, index) => (
                  <div key={index} className="flex items-center justify-between p-4 border border-gray-200 rounded-lg">
                    <div className="flex items-center gap-3">
                      <div className="p-2 bg-gray-100 rounded-lg text-gray-600">
                        {source.icon}
                      </div>
                      <div>
                        <p className="font-medium text-gray-800">{source.name}</p>
                        <p className="text-sm text-green-600">{source.status}</p>
                      </div>
                    </div>
                    <Button variant="outline" size="sm">Configure</Button>
                  </div>
                ))}
              </div>

              <Button variant="outline" className="w-full">
                + Add Data Source
              </Button>
            </div>
          )}

          {/* Save Button */}
          <div className="mt-8 pt-6 border-t border-gray-200">
            <Button onClick={handleSave} isLoading={isSaving}>
              <FiSave className="w-4 h-4 mr-2" />
              Save Changes
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}

export default SettingsPage
