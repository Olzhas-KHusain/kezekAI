import { sleep } from 'k6'
import { publicRead } from './lib.js'

// Push a single client past the edge allowance (20 rps, burst 40) to confirm the
// limiter sheds the excess with 429 and returns to normal once the load drops.
// This cannot find the breaking point of the node: one runner is one client IP.
export const options = {
  scenarios: {
    stress: {
      executor: 'ramping-vus',
      startVUs: 1,
      stages: [
        { duration: '1m', target: 30 },
        { duration: '2m', target: 120 },
        { duration: '2m', target: 120 },
        { duration: '1m', target: 0 },
      ],
      gracefulRampDown: '30s',
    },
  },
  thresholds: {
    // 429 is an expected answer here; a 5xx or a broken payload is not.
    server_error: ['rate==0'],
    checks: ['rate>0.99'],
    throttled: ['rate>0.05'],
  },
}

export default function () {
  publicRead()
  sleep(0.05 + Math.random() * 0.2)
}
