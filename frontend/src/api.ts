// Calls the backend through the dev proxy; the login cookie rides along automatically.
export async function api<T = void>(
  path: string,
  method = 'GET',
  body?: unknown
): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body)
  })

  if (!response.ok) {
    const error = await response.json().catch(() => null)

    throw new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : 'The server rejected that request.'
    )
  }

  return response.status === 204 ? (undefined as T) : response.json()
}

export async function login(email: string, password: string) {
  // the login route takes form fields, not JSON
  const response = await fetch('/api/auth/login', {
    method: 'POST',
    body: new URLSearchParams({ username: email, password })
  })

  if (!response.ok) {
    throw new Error('Invalid email or password.')
  }
}
