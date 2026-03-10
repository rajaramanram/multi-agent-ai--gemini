export const APP_NAME = 'Technology Agentic RAG System'
export const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8001'
export const WS_BASE_URL = import.meta.env.VITE_WS_URL || 'ws://localhost:8001'
export const DEFAULT_PAGE_SIZE = 20
export const TOAST_DURATION = 3000
export const MAX_MESSAGE_LENGTH = 10000
export const MAX_FILE_SIZE = 10 * 1024 * 1024 // 10MB

// Agent types
export const AGENT_TYPES = {
  LANGCHAIN: 'langchain',
  SQL_RAG: 'sql_rag',
  PERSONAL_INFO: 'personal_info',
  WEB_SEARCH: 'web_search'
}

// Message roles
export const MESSAGE_ROLES = {
  USER: 'user',
  ASSISTANT: 'assistant',
  SYSTEM: 'system'
}

// Response status
export const RESPONSE_STATUS = {
  SUCCESS: 'success',
  ERROR: 'error',
  LOADING: 'loading',
  STREAMING: 'streaming'
}
