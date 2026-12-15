import { sleep } from 'k6'
import { publicRead, throttled } from './lib.js'

// Functional check of the edge limiter, not a capacity test. 40 rps from one
// client is twice the configured average (20 rps), so a working limiter answers
// 429 for a share of requests while still serving the rest.
export const options = {
  scenarios: {
    limiter: {
      executor: 'constant-arrival-rate',
      rate: 40,
      timeUnit: '1s',
      duration: '60s',
      preAllocatedVUs: 20,
      maxVUs: 60,
      gracefulStop: '15s',
    },
  },
  thresholds: {
    throttled: ['rate>0.10'],
    server_error: ['rate==0'],
    checks: ['rate>0.99'],
  },
}

export default function () {
  publicRead()
  sleep(0.05 + Math.random() * 0.1)
}
