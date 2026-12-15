import { sleep } from 'k6'
import { publicRead } from './lib.js'

// Expected traffic: browsing the catalog and directory during a busy hour.
// A single runner shares one client IP, and the edge allows 20 rps per client
// (burst 40). 15 rps stays inside that allowance, so latency here describes the
// API rather than the limiter. See docs/load-testing/README.md.
export const options = {
  scenarios: {
    browsing: {
      executor: 'constant-arrival-rate',
      rate: 15,
      timeUnit: '1s',
      duration: __ENV.LOAD_DURATION || '9m',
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
