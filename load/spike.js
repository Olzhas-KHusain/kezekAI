import { sleep } from 'k6'
import { publicRead } from './lib.js'

// Sudden arrival of many visitors from one client, then recovery. The edge is
// expected to answer 429 while the spike lasts; the API must keep serving and
// must not answer 5xx.
export const options = {
  scenarios: {
    spike: {
      executor: 'ramping-vus',
      startVUs: 5,
      stages: [
        { duration: '1m', target: 5 },
        { duration: '10s', target: 150 },
        { duration: '30s', target: 150 },
        { duration: '10s', target: 5 },
        { duration: '2m', target: 5 },
      ],
      gracefulRampDown: '30s',
    },
  },
  thresholds: {
    server_error: ['rate==0'],
    checks: ['rate>0.99'],
    throttled: ['rate>0.05'],
  },
}

export default function () {
  publicRead()
  sleep(0.05 + Math.random() * 0.2)
}
