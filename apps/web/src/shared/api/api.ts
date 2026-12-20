export type ApiError = { error: { code: string; message: string; details: unknown }; request_id: string }
export type Session = {
  user_id: string
  user_email: string
  user_full_name: string
  email_verified: boolean
  organization_id: string | null
}
export type AuthSession = {
  authenticated: true
  user: { id: string; email: string; full_name: string; email_verified: boolean }
  session: { id: string; expires_at: string; absolute_expires_at: string }
  auth_methods: { local_password: boolean; google_linked: boolean }
}
export type Assignment = {
  id: string; title: string; jira_issue_key: string; state: string; community_id: string;
  project_id: string; team_id: string; updated_at?: string
}
export type Community = { id: string; name: string; description?: string | null }
export type OrganizationSummary = { id: string; name: string; slug: string }
export type AuthOrganizations = {
  user: { id: string; email: string; full_name: string }
  organizations: OrganizationSummary[]
}

export class ApiRequestError extends Error {
  readonly status: number
  readonly code: string
  readonly requestId?: string

  constructor(message: string, status: number, code = 'http_error', requestId?: string) {
    super(message)
    this.name = 'ApiRequestError'
    this.status = status
    this.code = code
    this.requestId = requestId
  }
}

const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'
export const SESSION_EXPIRED_EVENT = 'vulpes:session-expired'
let csrfToken: string | null = null
let csrfPromise: Promise<string> | null = null

function isMutation(method: string): boolean {
  return !['GET', 'HEAD', 'OPTIONS'].includes(method.toUpperCase())
}

async function readResponse<T>(response: Response): Promise<T> {
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const payload = data as ApiError | null
    throw new ApiRequestError(
      payload?.error?.message || `Falha HTTP ${response.status}`,
      response.status,
      payload?.error?.code || 'http_error',
      payload?.request_id,
    )
  }
  return data as T
}

export async function getCsrfToken(force = false): Promise<string> {
  if (force) csrfToken = null
  if (csrfToken) return csrfToken
  if (csrfPromise) return csrfPromise
  csrfPromise = (async () => {
    const response = await fetch(`${base}/auth/csrf`, {
      method: 'GET', credentials: 'include', headers: { Accept: 'application/json' },
      cache: 'no-store',
    })
    try {
      const result = await readResponse<{ csrf_token: string }>(response)
      csrfToken = result.csrf_token
      return result.csrf_token
    } catch (error) {
      if (error instanceof ApiRequestError && error.status === 401 && typeof window !== 'undefined') {
        window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
      }
      throw error
    }
  })()
  try {
    return await csrfPromise
  } finally {
    csrfPromise = null
  }
}

export function clearCsrfToken(): void {
  csrfToken = null
  csrfPromise = null
}

export async function api<T>(path: string, session: Session | null, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Accept', headers.get('Accept') || 'application/json')
  if (init.body && !headers.has('Content-Type') && !(init.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }
  if (session?.organization_id) headers.set('X-Organization-ID', session.organization_id)
  const method = (init.method || 'GET').toUpperCase()
  if (session && isMutation(method)) headers.set('X-CSRF-Token', await getCsrfToken())

  const request = () => fetch(`${base}${path}`, {
    ...init, method, headers, credentials: 'include', cache: 'no-store',
  })
  let response = await request()

  // A second tab can rotate the session's synchronizer token. Retry once only
  // when the backend identifies a CSRF failure; permission 403s are not retried.
  if (session && isMutation(method) && response.status === 403) {
    const payload = await response.clone().json().catch(() => null) as ApiError | null
    const code = payload?.error?.code || ''
    if (code.startsWith('csrf_')) {
      headers.set('X-CSRF-Token', await getCsrfToken(true))
      response = await request()
    }
  }

  if (session && response.status === 401 && typeof window !== 'undefined') {
    const payload = await response.clone().json().catch(() => null) as ApiError | null
    const code = payload?.error?.code || ''
    if (code === 'unauthenticated' || code === 'invalid_session') {
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
    }
  }
  return readResponse<T>(response)
}

export async function loadCurrentSession(): Promise<AuthSession | null> {
  try {
    return await api<AuthSession>('/auth/session', null)
  } catch (error) {
    if (error instanceof ApiRequestError && error.status === 401) return null
    throw error
  }
}

export async function bootstrapStatus(): Promise<{ completed: boolean }> {
  return api<{ completed: boolean }>('/auth/bootstrap/status', null)
}

export async function organizationsForCurrentSession(session: Session): Promise<AuthOrganizations> {
  return api<AuthOrganizations>('/auth/organizations', session)
}

export async function acceptInvitation(
  session: Session, organizationId: string, invitationToken: string,
): Promise<void> {
  const params = new URLSearchParams({ token: invitationToken })
  await api(`/auth/invitations/accept?${params.toString()}`, {
    ...session, organization_id: organizationId,
  }, { method: 'POST' })
}

export async function logout(session: Session): Promise<void> {
  try {
    await api('/auth/logout', session, { method: 'POST' })
  } finally {
    clearCsrfToken()
  }
}
