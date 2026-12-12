const API_BASE = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'

export type User = { id: string; name: string; email: string; role: 'customer' | 'employee' | 'admin'; business_id?: string | null }
export type Session = { user: User }
export type Service = { id: string; name: string; description?: string | null; duration_minutes: number; buffer_minutes: number }
export type Business = { id: string; name: string; slug: string; timezone: string; address?: string | null; services: Service[] }
export type Booking = { id: string; service_id: string; employee_user_id: string; start_at: string; end_at: string; buffer_minutes: number; status: string }
export type Slot = { employee_user_id: string; starts_at: string }
export type Job = { id: string; booking_id: string; assigned_employee_user_id: string; status: string }
export type Recommendation = { source: 'ai' | 'deterministic_fallback'; candidates: { service_id: string; service_name: string; starts_at: string; reason: string }[] }

export function saveSession(session: Session) {
  localStorage.setItem('kezekai-user', JSON.stringify(session.user))
  return session.user
}

export function clearSession() {
  localStorage.removeItem('kezekai-user')
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Content-Type', 'application/json')
  const response = await fetch(`${API_BASE}${path}`, { ...init, headers, credentials: 'include' })
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new Error(payload?.detail || `Ошибка запроса (${response.status})`)
  }
  return response.json() as Promise<T>
}

export function localBusinessDate(value = new Date()) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Almaty', year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(value)
  const take = (key: string) => parts.find((part) => part.type === key)?.value || ''
  return `${take('year')}-${take('month')}-${take('day')}`
}

export function formatBusinessDate(value: string, options: Intl.DateTimeFormatOptions = {}) {
  return new Intl.DateTimeFormat('ru-RU', { timeZone: 'Asia/Almaty', ...options }).format(new Date(value))
}

export function formatBusinessTime(value: string) {
  return formatBusinessDate(value, { hour: '2-digit', minute: '2-digit' })
}

export function getSavedUser(): User | null {
  const raw = localStorage.getItem('kezekai-user')
  if (!raw) return null
  try { return JSON.parse(raw) as User } catch { return null }
}
