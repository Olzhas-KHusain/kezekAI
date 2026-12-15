import http from 'k6/http'
import { check } from 'k6'

export const BASE = (__ENV.BASE_URL || 'http://localhost:8021').replace(/\/+$/, '')
export const API = BASE + '/api/v1'

function isCatalog(body) {
  try {
    const value = body.json()
    return Array.isArray(value.items) && typeof value.total === 'number'
  } catch {
    return false
  }
}

export function catalog() {
  const page = 1 + Math.floor(Math.random() * 3)
  const response = http.get(`${API}/public/catalog?page=${page}`, {
    tags: { endpoint: 'catalog' },
  })
  check(response, {
    'catalog: 200': (r) => r.status === 200,
    'catalog: shape': (r) => isCatalog(r),
  })
  return response
}

export function directory() {
  const response = http.get(`${API}/public/directory`, {
    tags: { endpoint: 'directory' },
  })
  check(response, {
    'directory: 200': (r) => r.status === 200,
    'directory: cities': (r) => {
      try {
        return Array.isArray(r.json().cities)
      } catch {
        return false
      }
    },
  })
  return response
}

export function session() {
  const response = http.get(`${API}/auth/me`, {
    tags: { endpoint: 'auth_me' },
    // An anonymous visitor is expected to receive 401, not an error.
    responseCallback: http.expectedStatuses(200, 401),
  })
  check(response, {
    'auth/me: 200 or 401': (r) => r.status === 200 || r.status === 401,
  })
  return response
}

// Read-only mix: the public catalog is the only endpoint that touches PostgreSQL.
export function publicRead() {
  const roll = Math.random()
  if (roll < 0.75) return catalog()
  if (roll < 0.9) return directory()
  return session()
}
