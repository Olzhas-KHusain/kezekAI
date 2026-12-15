import { sleep } from 'k6'
import { publicRead } from './lib.js'

// Sustained moderate traffic. Override with SOAK_DURATION=10m for a shorter check.
export const options = {
  vus: 20,
  duration: __ENV.SOAK_DURATION || '30m',
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500', 'p(99)<1000'],
    checks: ['rate>0.99'],
  },
}

export default function () {
  publicRead()
  sleep(0.5 + Math.random())
}
