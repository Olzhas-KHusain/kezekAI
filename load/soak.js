import { sleep } from 'k6'
import { publicRead } from './lib.js'

// Sustained moderate traffic for half an hour inside the per-client allowance.
// Override with SOAK_DURATION=10m for a shorter check.
export const options = {
  scenarios: {
    soak: {
      executor: 'constant-arrival-rate',
      rate: 12,
      timeUnit: '1s',
      duration: __ENV.SOAK_DURATION || '30m',
      preAllocatedVUs: 10,
      maxVUs: 40,
      gracefulStop: '30s',
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500', 'p(99)<1000'],
    checks: ['rate>0.99'],
    throttled: ['rate<0.01'],
    server_error: ['rate==0'],
  },
}

export default function () {
  publicRead()
  sleep(0.5 + Math.random())
}
