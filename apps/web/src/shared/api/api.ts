export type ApiError = { error: { code: string; message: string; details: unknown }; request_id: string }
export type Session = { access_token: string; organization_id: string; user_email: string }
export type Assignment = {
  id: string; title: string; jira_issue_key: string; state: string; community_id: string;
  project_id: string; team_id: string; updated_at?: string
}
export type Community = { id: string; name: string; description?: string | null }

const base = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export async function api<T>(path: string, session: Session | null, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  if (init.body && !headers.has('Content-Type') && !(init.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json')
  }
  if (session) {
    headers.set('Authorization', `Bearer ${session.access_token}`)
    headers.set('X-Organization-ID', session.organization_id)
  }
  const response = await fetch(`${base}${path}`, { ...init, headers })
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const payload = data as ApiError | null
    throw new Error(payload?.error?.message || `Falha HTTP ${response.status}`)
  }
  return data as T
}

export function saveSession(session: Session | null): void {
  if (session) sessionStorage.setItem('vulpes-work-session', JSON.stringify(session))
  else sessionStorage.removeItem('vulpes-work-session')
}

export function loadSession(): Session | null {
  try {
    const value = sessionStorage.getItem('vulpes-work-session')
    return value ? JSON.parse(value) as Session : null
  } catch {
    return null
  }
}


export type OrganizationSummary = { id: string; name: string; slug: string }
export type AuthOrganizations = {
  user: { id: string; email: string; full_name: string }
  organizations: OrganizationSummary[]
}

export async function bootstrapStatus(): Promise<{ completed: boolean }> {
  const response = await fetch(`${base}/auth/bootstrap/status`, { headers: { Accept: 'application/json' } })
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const payload = data as ApiError | null
    throw new Error(payload?.error?.message || `Falha HTTP ${response.status}`)
  }
  return data as { completed: boolean }
}

export async function organizationsForToken(token: string): Promise<AuthOrganizations> {
  const response = await fetch(`${base}/auth/organizations`, {
    headers: { Accept: 'application/json', Authorization: `Bearer ${token}` },
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const payload = data as ApiError | null
    throw new Error(payload?.error?.message || `Falha HTTP ${response.status}`)
  }
  return data as AuthOrganizations
}

export async function acceptInvitationForToken(token: string, organizationId: string, invitationToken: string): Promise<void> {
  const params = new URLSearchParams({ token: invitationToken })
  const response = await fetch(`${base}/auth/invitations/accept?${params.toString()}`, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      Authorization: `Bearer ${token}`,
      'X-Organization-ID': organizationId,
    },
  })
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const payload = data as ApiError | null
    throw new Error(payload?.error?.message || `Falha HTTP ${response.status}`)
  }
}
