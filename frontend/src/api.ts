const SERVER_UNREACHABLE =
  'Unable to connect to Stage Hub. Please try again shortly.'

async function request(input: string, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(input, init)
  } catch {
    throw new Error(SERVER_UNREACHABLE)
  }
}

export async function api<T = void>(
  path: string,
  method = 'GET',
  body?: unknown
): Promise<T> {
  const response = await request(`/api${path}`, {
    method,
    headers: body === undefined
      ? undefined
      : { 'Content-Type': 'application/json' },
    body: body === undefined
      ? undefined
      : JSON.stringify(body)
  })

  if (!response.ok) {
    const error = await response.json().catch(() => null)

    throw new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : response.status >= 500
          ? SERVER_UNREACHABLE
          : 'The server rejected that request.'
    )
  }

  return response.status === 204
    ? (undefined as T)
    : response.json()
}

export async function login(
  email: string,
  password: string
): Promise<void> {
  const response = await request('/api/auth/login', {
    method: 'POST',
    body: new URLSearchParams({
      username: email,
      password
    })
  })

  if (!response.ok) {
    if (
      response.status === 400 ||
      response.status === 401 ||
      response.status === 422
    ) {
      throw new Error('Invalid email or password.')
    }

    if (response.status === 403) {
      throw new Error('Unable to sign in with this account.')
    }

    if (response.status === 429) {
      throw new Error(
        'Too many sign-in attempts. Please try again later.'
      )
    }

    if (response.status >= 500) {
      throw new Error(SERVER_UNREACHABLE)
    }

    throw new Error(
      'Unable to sign in. Please try again.'
    )
  }
}

export async function downloadPdf(
  path: string,
  filename: string
): Promise<void> {
  const response = await request(`/api${path}`)

  if (!response.ok) {
    const error = await response.json().catch(() => null)

    throw new Error(
      typeof error?.detail === 'string'
        ? error.detail
        : 'Unable to download the report.'
    )
  }

  const contentType = response.headers.get('content-type')

  if (!contentType?.includes('application/pdf')) {
    throw new Error('The server did not return a valid PDF.')
  }

  const blob = await response.blob()
  const url = URL.createObjectURL(blob)

  const link = document.createElement('a')
  link.href = url
  link.download = filename

  document.body.appendChild(link)
  link.click()
  link.remove()

  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
