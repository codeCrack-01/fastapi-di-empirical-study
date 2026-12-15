import http from 'k6/http';
import { Counter } from 'k6/metrics';

const TARGET = __ENV.TARGET_URL || 'http://127.0.0.1:8801';
const RATE = Number(__ENV.RATE);
const DURATION = Number(__ENV.DURATION_MS);
const PATH = __ENV.TARGET_PATH || '/work';
const EXPECT = __ENV.EXPECT_VERSION || '';

// Refuse to run with a missing or non-integer rate/duration (the old empty-KNEE
// bug turned into rate 0 here).
if (!Number.isInteger(RATE) || RATE <= 0) {
  throw new Error(`RATE must be a positive integer, got '${__ENV.RATE}'`);
}
if (!Number.isInteger(DURATION) || DURATION <= 0) {
  throw new Error(`DURATION_MS must be a positive integer, got '${__ENV.DURATION_MS}'`);
}
if (!EXPECT) {
  throw new Error('EXPECT_VERSION must be set');
}

// Every iteration adds to all three counters (0 or 1), so they always appear
// in the summary and the runner can tell "zero" from "metric missing".
//   resp_bad_status  a response arrived but was not 200 (app bug: fatal)
//   resp_no_response status 0: k6 timeout or connection error (saturation)
//   resp_bad_body    200 but the body is not from the expected version
const badStatus = new Counter('resp_bad_status');
const noResponse = new Counter('resp_no_response');
const badBody = new Counter('resp_bad_body');
const NEEDLE = `"version":"${EXPECT}"`;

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
      preAllocatedVUs: Math.max(10, RATE),
      maxVUs: Math.max(50, RATE * 4),
      gracefulStop: '15s',
    },
  },
};

export default function () {
  const res = http.get(TARGET + PATH, { timeout: '10s' });
  const st = res.status;
  noResponse.add(st === 0 ? 1 : 0);
  badStatus.add(st !== 0 && st !== 200 ? 1 : 0);
  badBody.add(st === 200 && (typeof res.body !== 'string' || res.body.indexOf(NEEDLE) < 0) ? 1 : 0);
}
