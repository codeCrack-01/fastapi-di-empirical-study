import http from 'k6/http';
import { check } from 'k6';

const TARGET = __ENV.TARGET_URL || 'http://127.0.0.1:8801';
const RATE = Number(__ENV.RATE || 10);
const DURATION = Number(__ENV.DURATION_MS || 20000);
const PATH = __ENV.TARGET_PATH || '/work';

// One pure measurement run. The runner warms the server with a separate,
// discarded run of the same script first, so every request counted here is
// already at the target rate.
export const options = {
  summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(90)', 'p(95)', 'p(99)'],
  scenarios: {
    steady: {
      executor: 'constant-arrival-rate',
      rate: RATE,
      timeUnit: '1s',
      duration: DURATION + 'ms',
      preAllocatedVUs: Math.max(10, Math.ceil(RATE * 1.0)),
      maxVUs: Math.max(50, RATE * 4),
    },
  },
};

export default function () {
  const res = http.get(TARGET + PATH, { timeout: '10s' });
  check(res, { 'status 200': (r) => r.status === 200 });
}
