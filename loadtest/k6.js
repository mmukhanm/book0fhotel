// Load test for the HPA demo.
// docker run --rm -i -e BASE_URL=https://<ALB IP> grafana/k6 run - < loadtest/k6.js
import http from 'k6/http';
import { check } from 'k6';

export const options = {
  insecureSkipTLSVerify: true, // self-signed certificate
  stages: [
    { duration: '1m', target: 50 },
    { duration: '3m', target: 150 },
    { duration: '1m', target: 0 },
  ],
  thresholds: { http_req_failed: ['rate<0.05'] },
};

export default function () {
  const base = __ENV.BASE_URL;
  const res = http.get(`${base}/api/hotels`);
  check(res, { 'status is 200': (r) => r.status === 200 });
  http.get(`${base}/api/hotels/1/rooms`);
}
