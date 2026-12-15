import { sleep } from 'k6'
import { publicRead } from './lib.js'

// Find the breaking point of the dev node. Abort instead of hammering a dead API.
export const options = {
  scenarios: {
    stress: {
      executor: 'ramping-vus',
      startVUs: 1,
      stages: [
        { duration: '2m', target: 50 },
        { duration: '3m', target: 150 },
        { duration: '3m', target: 150 },
        { duration: '2m', target: 0 },
      ],
      gracefulRampDown: '30s',
    },
  },
  thresholds: {
    http_req_failed: [{ threshold: 'rate<0.20', abortOnFail: true, delayAbortEval: '30s' }],
    http_req_duration: ['p(95)<1500'],
    checks: ['rate>0.95'],
  },
}

export default function () {
  publicRead()
  sleep(0.2 + Math.random() * 0.5)
}
