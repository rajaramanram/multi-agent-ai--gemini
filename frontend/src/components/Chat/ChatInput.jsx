import { useState, useRef, useEffect } from 'react'
import PropTypes from 'prop-types'
import { FiSend, FiPaperclip, FiStopCircle, FiX } from 'react-icons/fi'
import { useChat } from '../../hooks/useChat'
import { uploadService } from '../../services/uploadService'
import { validateMessage } from '../../utils/validators'

/**
 * Chat input component with send functionality
 */
const ChatInput = ({ disabled }) => {
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [attachments, setAttachments] = useState([])
  const [isUploading, setIsUploading] = useState(false)
  const textareaRef = useRef(null)
  const fileInputRef = useRef(null)

  const { sendMessageStream, isStreaming, stopStreaming } = useChat()

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`
    }
  }, [message])

  const handleFileChange = async (e) => {
    const files = Array.from(e.target.files)
    if (files.length === 0) return

    setIsUploading(true)
    setError('')

    try {
      const uploadedFiles = await Promise.all(
        files.map(file => uploadService.uploadFile(file))
      )
      setAttachments(prev => [...prev, ...uploadedFiles])
    } catch (err) {
      setError('Failed to upload one or more files.')
      console.error('File upload error:', err)
    } finally {
      setIsUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const removeAttachment = (id) => {
    setAttachments(prev => prev.filter(attr => attr.id !== id))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()

    if (!message.trim() && attachments.length === 0) return

    const validation = validateMessage(message, attachments.length > 0)
    if (!validation.isValid) {
      setError(validation.errors[0])
      return
    }

    setError('')
    const content = message.trim()
    const currentAttachments = [...attachments]

    setMessage('')
    setAttachments([])

    try {
      // Use streaming by default
      // In a real implementation, we would send attachment IDs to the backend
      await sendMessageStream(content, { attachments: currentAttachments })
    } catch (err) {
      console.error('Failed to send message:', err)
      // Restore message on failure
      setMessage(content)
      setAttachments(currentAttachments)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit(e)
    }
  }

  const handleStop = () => {
    stopStreaming()
  }

  return (
    <div className="flex flex-col gap-2">
      {/* Attachment Previews */}
      {attachments.length > 0 && (
        <div className="flex flex-wrap gap-2 mb-1 px-2">
          {attachments.map((file) => (
            <div
              key={file.id}
              className="flex items-center gap-2 bg-indigo-50 text-indigo-700 px-3 py-1.5 rounded-full text-xs font-medium border border-indigo-100 group transition-all hover:bg-indigo-100"
            >
              <span className="truncate max-w-[150px]">{file.filename}</span>
              <button
                onClick={() => removeAttachment(file.id)}
                className="text-indigo-400 hover:text-indigo-600 focus:outline-none"
              >
                <FiX className="w-3.5 h-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}

      <form onSubmit={handleSubmit} className="relative">
        {error && (
          <p className="text-sm text-red-500 mb-2 px-2">{error}</p>
        )}

        <div className="flex items-end gap-2 bg-gray-50 dark:bg-gray-800 rounded-2xl border border-gray-200 dark:border-gray-700 p-2 shadow-sm focus-within:ring-2 focus-within:ring-indigo-500/20 focus-within:border-indigo-500 transition-all">
          {/* Hidden File Input */}
          <input
            type="file"
            multiple
            ref={fileInputRef}
            onChange={handleFileChange}
            className="hidden"
          />

          {/* Attachment Button */}
          <button
            type="button"
            onClick={() => fileInputRef.current?.click()}
            disabled={disabled || isUploading}
            className={`p-2 transition-colors ${isUploading ? 'text-indigo-500 animate-pulse' : 'text-gray-400 dark:text-gray-500 hover:text-indigo-600 dark:hover:text-indigo-400'}`}
            title="Attach file"
          >
            <FiPaperclip className="w-5 h-5" />
          </button>

          {/* Text Input */}
          <textarea
            ref={textareaRef}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={isUploading ? "Uploading files..." : "Type your message..."}
            disabled={disabled || isUploading}
            rows={1}
            className="flex-1 bg-transparent border-none resize-none focus:outline-none text-gray-800 dark:text-gray-100 placeholder-gray-400 dark:placeholder-gray-500 max-h-[200px] py-2"
          />


          {/* Send/Stop Button */}
          {isStreaming ? (
            <button
              type="button"
              onClick={handleStop}
              className="p-2 bg-red-500 text-white rounded-xl hover:bg-red-600 transition-colors shadow-sm active:scale-95"
              title="Stop generating"
            >
              <FiStopCircle className="w-5 h-5" />
            </button>
          ) : (
            <button
              type="submit"
              disabled={disabled || isUploading || (!message.trim() && attachments.length === 0)}
              className="p-2 bg-indigo-600 text-white rounded-xl hover:bg-indigo-700 disabled:bg-gray-300 dark:disabled:bg-gray-700 disabled:cursor-not-allowed transition-colors shadow-sm active:scale-95"
              title="Send message"
            >
              <FiSend className="w-5 h-5" />
            </button>
          )}
        </div>

        <p className="text-[10px] text-gray-400 dark:text-gray-500 text-center mt-2 font-medium">
          Press Enter to send · Shift+Enter for new line · Attach files up to 10MB
        </p>
      </form>
    </div>
  )
}

ChatInput.propTypes = {
  disabled: PropTypes.bool
}

export default ChatInput
