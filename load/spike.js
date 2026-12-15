import { sleep } from 'k6'
import { publicRead } from './lib.js'

// Sudden arrival of many visitors, then recovery.
export const options = {
  scenarios: {
    spike: {
      executor: 'ramping-vus',
      startVUs: 5,
      stages: [
        { duration: '1m', target: 5 },
        { duration: '10s', target: 200 },
        { duration: '30s', target: 200 },
        { duration: '10s', target: 5 },
        { duration: '2m', target: 5 },
      ],
      gracefulRampDown: '30s',
    },
  },
  thresholds: {
    http_req_failed: [{ threshold: 'rate<0.10', abortOnFail: true, delayAbortEval: '30s' }],
    http_req_duration: ['p(95)<2000'],
    checks: ['rate>0.90'],
  },
}

export default function () {
  publicRead()
  sleep(0.2 + Math.random() * 0.5)
}
