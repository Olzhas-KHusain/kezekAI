import http from 'k6/http'
import { check } from 'k6'
import { Counter, Rate } from 'k6/metrics'

export const BASE = (__ENV.BASE_URL || 'http://localhost:8021').replace(/\/+$/, '')
export const API = BASE + '/api/v1'

// Keep the exact status distribution in the k6 summary for incident triage.
const statuses = new Counter('endpoint_status')
// The edge (Traefik middleware `api-limit`) allows 20 rps per client with a
// burst of 40 and answers 429 above that. Every k6 runner is one client, so the
// share of 429s says whether a scenario stayed inside the public allowance.
export const throttled = new Rate('throttled')
export const server_error = new Rate('server_error')

// Scenarios that deliberately cross the edge allowance use these statuses as
// expected so k6 does not count a working limiter as a transport failure.
const allow429 = __ENV.ALLOW_429 === '1'

function expected(codes) {
  const list = allow429 ? codes.concat([429]) : codes
  return http.expectedStatuses.apply(http, list)
}

function record(response, endpoint) {
  statuses.add(1, { endpoint, status: String(response.status) })
  throttled.add(response.status === 429)
  server_error.add(response.status >= 500)
  return response
}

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
    responseCallback: expected([200]),
  })
  check(response, {
    'catalog: answered': (r) => r.status === 200 || r.status === 429,
    'catalog: shape': (r) => r.status !== 200 || isCatalog(r),
  })
  return record(response, 'catalog')
}

export function directory() {
  const response = http.get(`${API}/public/directory`, {
    tags: { endpoint: 'directory' },
    responseCallback: expected([200]),
  })
  check(response, {
    'directory: answered': (r) => r.status === 200 || r.status === 429,
    'directory: cities': (r) => {
      if (r.status !== 200) return true
      try {
        return Array.isArray(r.json().cities)
      } catch {
        return false
      }
    },
  })
  return record(response, 'directory')
}

export function session() {
  const response = http.get(`${API}/auth/me`, {
    tags: { endpoint: 'auth_me' },
    // An anonymous visitor is expected to receive 401, not an error.
    responseCallback: expected([200, 401]),
  })
  check(response, {
    'auth/me: answered': (r) => r.status === 200 || r.status === 401 || r.status === 429,
  })
  return record(response, 'auth_me')
}

// Read-only mix: the public catalog is the only endpoint that touches PostgreSQL.
export function publicRead() {
  const roll = Math.random()
  if (roll < 0.75) return catalog()
  if (roll < 0.9) return directory()
  return session()
}
