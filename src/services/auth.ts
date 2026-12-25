import API_BASE_URL from './api'
const API_URL = `${API_BASE_URL}/api/auth/`

export interface User {
  id: number
  username: string
  email: string
}

interface Tokens {
  access: string
  refresh: string
}

const ACCESS_TOKEN_KEY = 'tripcraft_access_token'
const REFRESH_TOKEN_KEY = 'tripcraft_refresh_token'

// --------------------------------------------------
// ERROR HANDLING
// --------------------------------------------------

function getErrorField(value: unknown): string | undefined {
  if (typeof value === 'string' && value.trim()) {
    return value
  }

  if (Array.isArray(value)) {
    const firstMessage = value.find(
      (item): item is string =>
        typeof item === 'string' && item.trim().length > 0
    )

    return firstMessage
  }

  return undefined
}

async function handleResponse<T>(response: Response): Promise<T> {
  const text = await response.text()

  let data: Record<string, unknown> = {}

  if (text) {
    try {
      const parsed: unknown = JSON.parse(text)

      if (
        typeof parsed === 'object' &&
        parsed !== null &&
        !Array.isArray(parsed)
      ) {
        data = parsed as Record<string, unknown>
      }
    } catch {
      throw new Error(
        `Server returned an invalid response (HTTP ${response.status}).`
      )
    }
  }

  if (!response.ok) {
    const message =
      getErrorField(data.detail) ||
      getErrorField(data.email) ||
      getErrorField(data.username) ||
      getErrorField(data.password) ||
      getErrorField(data.error) ||
      getErrorField(data.message) ||
      `Request failed with status ${response.status}.`

    throw new Error(message)
  }

  return data as T
}

// --------------------------------------------------
// TOKEN MANAGEMENT
// --------------------------------------------------

export function getAccessToken(): string | null {
  return localStorage.getItem(ACCESS_TOKEN_KEY)
}

function getRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

function saveTokens(tokens: Tokens): void {
  localStorage.setItem(ACCESS_TOKEN_KEY, tokens.access)

  if (tokens.refresh) {
    localStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh)
  }
}

function clearTokens(): void {
  localStorage.removeItem(ACCESS_TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
}

// --------------------------------------------------
// REGISTER
// --------------------------------------------------

export async function register(
  username: string,
  email: string,
  password: string
): Promise<User> {
  const response = await fetch(`${API_URL}register/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      username,
      email,
      password,
    }),
  })

  return handleResponse<User>(response)
}

// --------------------------------------------------
// LOGIN
// --------------------------------------------------

export async function login(
  username: string,
  password: string
): Promise<User> {
  clearTokens()

  const response = await fetch(`${API_URL}login/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      username,
      password,
    }),
  })

  const tokens = await handleResponse<Tokens>(response)

  if (!tokens.access || !tokens.refresh) {
    throw new Error(
      'Login response did not contain valid access and refresh tokens.'
    )
  }

  saveTokens(tokens)

  try {
    return await getProfile()
  } catch (error) {
    clearTokens()
    throw error
  }
}

// --------------------------------------------------
// TOKEN REFRESH
// --------------------------------------------------

let refreshPromise: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = getRefreshToken()

  if (!refreshToken) {
    clearTokens()
    return null
  }

  let response: Response

  try {
    response = await fetch(`${API_URL}refresh/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        refresh: refreshToken,
      }),
    })
  } catch (error) {
    // Network failure: preserve existing tokens.
    console.error('Token refresh network error:', error)

    throw new Error(
      'Unable to contact the authentication server. Please check your connection.'
    )
  }

  // Invalid or expired refresh token.
  if (response.status === 400 || response.status === 401) {
    clearTokens()
    return null
  }

  // Temporary server errors should not destroy the session.
  if (!response.ok) {
    throw new Error(
      `Authentication service temporarily unavailable (HTTP ${response.status}).`
    )
  }

  const data = await handleResponse<{
    access: string
    refresh?: string
  }>(response)

  if (!data.access) {
    throw new Error(
      'The authentication server did not return an access token.'
    )
  }

  saveTokens({
    access: data.access,
    refresh: data.refresh || refreshToken,
  })

  return data.access
}

// --------------------------------------------------
// SHARED TOKEN REFRESH
// --------------------------------------------------

function getNewAccessToken(): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = refreshAccessToken().finally(() => {
      refreshPromise = null
    })
  }

  return refreshPromise
}

// --------------------------------------------------
// AUTHENTICATED API REQUESTS
// --------------------------------------------------

export async function authenticatedFetch(
  url: string,
  options: RequestInit = {}
): Promise<Response> {
  const originalAccessToken = getAccessToken()

  const headers = new Headers(options.headers)

  if (originalAccessToken) {
    headers.set(
      'Authorization',
      `Bearer ${originalAccessToken}`
    )
  }

  let response = await fetch(url, {
    ...options,
    headers,
  })

  if (response.status !== 401) {
    return response
  }

  // Another request may already have refreshed the token.
  let retryAccessToken = getAccessToken()

  if (
    !retryAccessToken ||
    retryAccessToken === originalAccessToken
  ) {
    retryAccessToken = await getNewAccessToken()
  }

  if (!retryAccessToken) {
    return response
  }

  // Retry the original request once.
  const retryHeaders = new Headers(options.headers)

  retryHeaders.set(
    'Authorization',
    `Bearer ${retryAccessToken}`
  )

  response = await fetch(url, {
    ...options,
    headers: retryHeaders,
  })

  return response
}

// --------------------------------------------------
// GET USER PROFILE
// --------------------------------------------------

export async function getProfile(): Promise<User> {
  const accessToken = getAccessToken()

  if (!accessToken) {
    throw new Error('Please log in first.')
  }

  const response = await authenticatedFetch(
    `${API_URL}profile/`,
    {
      method: 'GET',
    }
  )

  if (response.status === 401) {
    clearTokens()

    throw new Error(
      'Your session has expired. Please log in again.'
    )
  }

  return handleResponse<User>(response)
}

// --------------------------------------------------
// RESTORE LOGIN SESSION
// --------------------------------------------------

export async function restoreSession(): Promise<User | null> {
  if (!getAccessToken()) {
    return null
  }

  try {
    // authenticatedFetch already handles refresh and retry.
    return await getProfile()
  } catch (error) {
    console.error('Session restoration failed:', error)

    // Preserve tokens on temporary network/server failures.
    return null
  }
}

// --------------------------------------------------
// LOGOUT
// --------------------------------------------------

export async function logout(): Promise<void> {
  const accessToken = getAccessToken()
  const refreshToken = getRefreshToken()

  if (!accessToken || !refreshToken) {
    clearTokens()
    return
  }

  try {
    const response = await fetch(`${API_URL}logout/`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${accessToken}`,
      },
      body: JSON.stringify({
        refresh: refreshToken,
      }),
    })

    await handleResponse<unknown>(response)
  } finally {
    clearTokens()
  }
}
