# On-Call Runbook

## Severity levels

P1 incidents page the on-call engineer immediately through PagerDuty. P2 incidents
are handled during business hours. The response SLA for the Model Gateway is 4
hours for a P1 incident.

## First five minutes

Check the `/healthz` endpoint of the affected service and open the Grafana
dashboard named `atlas-gateway`. Look at error rate, p95 latency and the circuit
breaker state before making any change.

## Rate limits

If dashboards show HTTP 429 responses from a provider, slow down retries and wait
for the Retry-After interval instead of retrying in a tight loop. Reduce request
concurrency until the error rate returns to normal.

## Rollback

To roll back a bad deployment, re-deploy the previous container image tag. The
rollback command is kept in the deployment repository and takes about two minutes.
After rollback, confirm `/healthz` returns 200 and error rate is below 1 percent.
