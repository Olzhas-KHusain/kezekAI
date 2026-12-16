import { api, journey, type S } from './api'

type Event = S['ProductEvent']
// Pricing clears its confirmation fragment on mount. Inspect only its presence beforehand.
const pricingConfirmation = location.pathname.startsWith('/pricing') && Boolean(location.hash)
let viewed: Promise<unknown> | undefined
let started = false
let active = false

function send(data: Omit<Event, 'journey'>) {
  if (!journey) return Promise.resolve()
  return api('/analytics/events', 'POST', { ...data, journey }).catch(() => undefined)
}

// The workspace navigates by document loads. StrictMode may mount the same page twice.
export function pageView() {
  if (viewed || document.visibilityState !== 'visible') return
  const path = location.pathname.replace(/\/$/, '')
  const target = path.match(/^\/(book|company)\/([a-z0-9-]+)$/)
  const pages: Record<string, Event['page']> = {
    '': 'home', '/catalog': 'catalog', '/setup': 'setup', '/pricing': 'pricing',
  }
  const page = target ? (target[1] === 'book' ? 'booking' : 'company') : pages[path]
  if (!page || pricingConfirmation) return
  if (page === 'pricing') {
    try {
      if (new URLSearchParams(location.search).get('test') === '1' ||
          localStorage.getItem('pricing-test') === '1') return
    } catch {
      return
    }
  }
  const source = new URLSearchParams(location.search).has('utm_source') ? 'campaign'
    : !document.referrer ? 'direct'
    : document.referrer.startsWith(location.origin + '/') ? 'unknown' : 'referral'
  viewed = send({ event: 'page_view', page, slug: target?.[2], source })
}

export function startBooking() {
  if (started) return
  started = true
  void viewed?.then(() => send({ event: 'booking_started' }))
}

export function accountOpened() {
  if (active || document.visibilityState !== 'visible') return
  active = true
  void send({ event: 'user_active' })
}
