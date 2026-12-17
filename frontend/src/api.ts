import { useState, useEffect } from 'react'
import type { components } from './api/generated'
import { locale, translate } from './i18n'
export type S = components['schemas']
export type User = S['CurrentUser']
export type Service = S['Service']
export type Booking = S['Booking']
export type Hours = S['HoursEntry']
export type Session = S['Session']
export class RequestError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
  }
}
export const issue = (e: unknown) =>
  e instanceof RequestError ? e.message : translate('error.network')
export const journey = globalThis.crypto?.randomUUID?.()
export const apiBase =
  import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://localhost:8000/api/v1' : '/api/v1')
export async function api<T>(path: string, method = 'GET', body?: unknown, key?: string): Promise<T> {
  const r = await fetch(apiBase + path, {
    credentials: 'include',
    method,
    headers: {
      ...(journey && method === 'POST' &&
        ['/bookings', '/auth/register', '/auth/register-owner'].includes(path)
        ? { 'X-Journey': journey } : {}),
      ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      ...(key ? { 'Idempotency-Key': key } : {}),
    },
    body: JSON.stringify(body),
  })
  const d = await r.json().catch(() => null)
  if (!r.ok)
    throw new RequestError(
      r.status,
      typeof d?.detail === 'string' ? d.detail : translate('error.request'),
    )
  return d
}
export function useData<T>(path: string | null) {
  const [item, set] = useState<{ path: string; data?: T; error?: string }>()
  const [version, reload] = useState(0)
  useEffect(() => {
    if (!path) return
    let live = true
    set((old) => (old?.path === path && old.data ? old : { path }))
    api<T>(path)
      .then((data) => {
        if (live) set({ path, data })
      })
      .catch((e) => {
        if (live) set({ path, error: issue(e) })
      })
    return () => {
      live = false
    }
  }, [path, version])
  return {
    data: item?.path === path ? item?.data : undefined,
    error: item?.path === path ? item?.error : undefined,
    reload: () => reload((i) => i + 1),
  }
}
export const money = (n: number) => n.toLocaleString(locale()) + '\u00a0₸'
export const format = (iso: string, opts: Intl.DateTimeFormatOptions) =>
  new Date(iso).toLocaleString(locale(), { timeZone: 'Asia/Almaty', ...opts })
export const time = (s: string) => format(s, { hour: '2-digit', minute: '2-digit' })
export const dateText = (s: string) => format(s, { day: 'numeric', month: 'long', weekday: 'short' })
export const localDay = (d = new Date()) =>
  new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Almaty' }).format(d)
export const shift = (day: string, i: number) =>
  new Date(Date.parse(day) + i * 86400000).toISOString().slice(0, 10)
export const week = (start = '09:00', end = '18:00') =>
  Array.from({ length: 7 }, (_, weekday) => ({ weekday, opens_at: start, closes_at: end }))
