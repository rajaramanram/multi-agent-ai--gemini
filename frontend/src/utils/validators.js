/**
 * Validate email address
 * @param {string} email - Email to validate
 * @returns {boolean}
 */
export const validateEmail = (email) => {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
  return emailRegex.test(email)
}

/**
 * Validate password strength
 * @param {string} password - Password to validate
 * @returns {Object} Validation result
 */
export const validatePassword = (password) => {
  const result = {
    isValid: true,
    errors: []
  }

  if (password.length < 8) {
    result.isValid = false
    result.errors.push('Password must be at least 8 characters')
  }

  if (!/[A-Z]/.test(password)) {
    result.errors.push('Password should contain at least one uppercase letter')
  }

  if (!/[a-z]/.test(password)) {
    result.errors.push('Password should contain at least one lowercase letter')
  }

  if (!/[0-9]/.test(password)) {
    result.errors.push('Password should contain at least one number')
  }

  return result
}

/**
 * Validate username
 * @param {string} username - Username to validate
 * @returns {Object} Validation result
 */
export const validateUsername = (username) => {
  const result = {
    isValid: true,
    errors: []
  }

  if (username.length < 3) {
    result.isValid = false
    result.errors.push('Username must be at least 3 characters')
  }

  if (username.length > 20) {
    result.isValid = false
    result.errors.push('Username must be less than 20 characters')
  }

  if (!/^[a-zA-Z0-9_]+$/.test(username)) {
    result.isValid = false
    result.errors.push('Username can only contain letters, numbers, and underscores')
  }

  return result
}

/**
 * Validate required field
 * @param {*} value - Value to check
 * @param {string} fieldName - Field name for error message
 * @returns {Object} Validation result
 */
export const validateRequired = (value, fieldName = 'Field') => {
  const isValid = value !== null && value !== undefined && value !== ''
  return {
    isValid,
    errors: isValid ? [] : [`${fieldName} is required`]
  }
}

/**
 * Validate message content
 * @param {string} message - Message to validate
 * @returns {Object} Validation result
 */
export const validateMessage = (message, allowEmpty = false) => {
  const result = {
    isValid: true,
    errors: []
  }

  if (!allowEmpty && (!message || !message.trim())) {
    result.isValid = false
    result.errors.push('Message cannot be empty')
  }

  if (message && message.length > 10000) {
    result.isValid = false
    result.errors.push('Message is too long (max 10000 characters)')
  }

  return result
}
