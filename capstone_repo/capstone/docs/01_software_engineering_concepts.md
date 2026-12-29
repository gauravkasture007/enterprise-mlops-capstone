# The Complete Beginner's Guide to System Design & Backend Concepts

A definitive reference covering 100+ essential software engineering and infrastructure concepts every
data scientist, ML engineer and backend developer should know. Every term is paired with a beginner-friendly
definition and a real-world example you can relate to.

---

## 1. Rate Limiting

**Definition:** Restricting how many requests a client/user can make within a given time window to
prevent abuse and protect services from overload.

**Example:** The Twitter API allows only 300 tweets per 3-hour window per user. If you exceed it,
the API returns HTTP 429 ("Too Many Requests").

---

## 2. Caching

**Definition:** Storing frequently accessed data in fast storage (memory) so you don't recompute or
refetch it on every request.

**Example:** Your browser caches images from a website so the page loads faster on your next visit.

---

## 3. Load Balancing

**Definition:** Distributing incoming requests across multiple servers so no single machine becomes a
bottleneck.

**Example:** Netflix uses load balancers to route millions of concurrent users across thousands of
servers, ensuring each gets fair share of resources.

---

## 4. Reverse Proxies

**Definition:** A server that sits in front of backend servers, accepts client requests and forwards
them to the right backend. Often does SSL termination and caching.

**Example:** NGINX as a reverse proxy in front of a Node.js app handles HTTPS, gzip compression and
caching before the request hits your app server.

---

## 5. API Gateways

**Definition:** A single entry point that aggregates, routes and manages all incoming API calls.
Combines authentication, rate limiting, logging and request transformation.

**Example:** AWS API Gateway receives one call from a mobile app and routes it to the right
microservice (users, payments, notifications).

---

## 6. CI/CD

**Definition:** Continuous Integration / Continuous Deployment — automating code testing and
deployment so every code change flows reliably from git → tests → production.

**Example:** GitHub Actions runs unit tests on every PR and auto-deploys to staging on `main` push.

---

## 7. Docker

**Definition:** A tool to package an application + all its dependencies into a lightweight portable
"container" that runs the same way anywhere.

**Example:** Package your ML model into a Docker image so it runs identically on a laptop, a server
or AWS.

---

## 8. Kubernetes

**Definition:** An orchestrator that automatically manages hundreds/thousands of Docker containers
across many machines — handles deploys, scaling, healing and networking.

**Example:** Kubernetes scales an inference service from 2 pods to 50 pods automatically when QPS
spikes.

---

## 9. Service Discovery

**Definition:** Mechanism that lets services find each other dynamically (by name → network
location) in environments where IP addresses change constantly.

**Example:** Your order service queries Consul: "Where is the payments service right now?" with
a DNS-like name.

---

## 10. Circuit Breakers

**Definition:** Pattern that wraps a remote call with a fail-fast switch: if the dependency is failing
too often, stop calling it for a cool-down period so the failure doesn't cascade.

**Example:** If the payments API fails 5 times in 30 seconds, open the breaker, fail user-facing
requests immediately for 60 seconds, then try again.

---

## 11. Timeouts

**Definition:** Maximum time a caller will wait for a response before giving up. Prevents
thread/connection starvation.

**Example:** A database query timeout of 5s — cancel and raise an error instead of waiting forever.

---

## 12. Retries

**Definition:** Automatically re-attempting a failed operation a bounded number of times before
escalating to an error.

**Example:** An S3 upload that fails due to a transient network blip is retried up to 3 times.

---

## 13. Exponential Backoff

**Definition:** Retry strategy where the wait between attempts grows exponentially (1s, 2s, 4s, 8s,
16s) and is often combined with random jitter to avoid thundering-herd.

**Example:** AWS SDKs retry throttled API calls with exponential backoff + jitter automatically.

---

## 14. Idempotency

**Definition:** An operation is idempotent if applying it once or many times produces the same
result. Crucial for safe retries.

**Example:** "Set username = 'alice'" is idempotent; "increment balance by 10" is NOT idempotent.

---

## 15. Message Queues

**Definition:** A durable buffer between producers and consumers so they don't have to be online
at the same time and can process at different rates.

**Example:** An e-commerce site places an "order placed" event on RabbitMQ; an email worker, an
inventory worker, and an analytics worker consume it independently.

---

## 16. Pub/Sub

**Definition:** Publishers send messages to a topic/topic; multiple subscribers receive a copy of
each message.

**Example:** When a user signs up, the "UserCreated" event is published; the email service, the CRM
and the analytics service each subscribe.

---

## 17. Event-Driven Architecture

**Definition:** System design where components react to events rather than calling each other
directly. Promotes decoupling and async processing.

**Example:** "Order placed" event triggers inventory decrement, payment capture and shipping.

---

## 18. Distributed Transactions

**Definition:** Coordinated write across multiple databases/services that either all succeed or all
fail. Hard to do correctly.

**Example:** Booking a flight AND a hotel must succeed together — partial failure leaves a customer
stranded.

---

## 19. Saga Pattern

**Definition:** Breaks a distributed transaction into a series of local transactions, each with a
compensating action that undoes it on failure.

**Example:** Book flight → charge card → book hotel; if hotel fails, run "refund card" then
"cancel flight".

---

## 20. Dead Letter Queues

**Definition:** A holding queue where messages that repeatedly failed processing go for manual
review and inspection.

**Example:** Payment payloads that fail validation 5 times go to a DLQ that an on-call engineer
inspects.

---

## 21. Cron Jobs

**Definition:** Scheduled tasks that run at specific times or intervals.

**Example:** Every midnight, generate a daily sales report and email it to leadership.

---

## 22. WebSockets

**Definition:** A persistent, full-duplex TCP connection between client and server. Ideal for
real-time bidirectional traffic.

**Example:** Slack uses WebSockets to push new messages to your browser instantly.

---

## 23. Long Polling

**Definition:** The client sends a request and the server holds it open until new data is available.
Pre-WebSocket hack for real-time.

**Example:** Older chat apps use long-polling to push messages without websockets.

---

## 24. Server-Sent Events (SSE)

**Definition:** One-way streaming of events from server to client over a single long-lived HTTP
connection.

**Example:** A live stock-ticker continuously pushes price updates to the browser via SSE.

---

## 25. Database Indexing

**Definition:** A data structure (usually B-tree) that allows the database to find rows by a
column value without scanning the entire table.

**Example:** An index on `users(email)` makes `WHERE email = X` return in milliseconds instead of
scanning millions of rows.

---

## 26. Query Optimization

**Definition:** Rewriting / restructuring queries so they use indexes, avoid expensive operations
and minimize returned data.

**Example:** Replace `SELECT *` with only the columns you need; replace a correlated subquery with
a JOIN.

---

## 27. N+1 Queries

**Definition:** Anti-pattern where you fetch a list (1 query) then loop and fetch related data for
each item (N more queries).

**Example:** Fetching 100 posts, then querying the comments for each post individually — turn into
a JOIN.

---

## 28. Connection Pooling

**Definition:** Reusing a fixed pool of database connections instead of opening a new TCP connection
per request — saves overhead.

**Example:** PgBouncer holds 20 reusable Postgres connections and serves 1000 concurrent
application threads.

---

## 29. Read Replicas

**Definition:** Read-only copies of the primary database. Writes go to primary; reads can be spread
across replicas for scale.

**Example:** Reporting/analytics queries go to the replica; dashboard updates go to the primary.

---

## 30. Sharding

**Definition:** Splitting a database across multiple machines by a partition key so each machine
holds a subset of rows.

**Example:** Users `A–M` on shard 1, `N–Z` on shard 2.

---

## 31. Partitioning

**Definition:** Splitting one table into smaller physical pieces within the same database, usually
by a key like date or region.

**Example:** Partition `orders` by year — 2024 rows in `p_2024`, 2025 rows in `p_2025`.

---

## 32. Replication

**Definition:** Continuously copying data from one database to one or more copies for redundancy
and read scaling.

**Example:** Postgres primary streams WAL to 2 standby replicas in real-time.

---

## 33. Leader Election

**Definition:** A protocol (often via consensus like Raft/Zab) through which a cluster picks one
node to be the "leader" that coordinates work.

**Example:** In Kafka, one controller broker is elected leader for cluster-wide admin.

---

## 34. CAP Theorem

**Definition:** In any distributed system you can simultaneously guarantee only 2 of 3:
**C**onsistency, **A**vailability, **P**artition tolerance.

**Example:** During a network partition, MongoDB chooses Consistency + Partition tolerance;
Cassandra chooses Availability + Partition tolerance.

---

## 35. Eventual Consistency

**Definition:** A consistency model where, given no new writes, all replicas will converge to the
same value eventually, but reads may return stale data for a short window.

**Example:** DynamoDB writes return immediately; replicas catch up within ~tens of ms.

---

## 36. Optimistic Locking

**Definition:** Assume no conflict; each row has a version; you save only if the version still
matches what you read.

**Example:** `UPDATE t SET v=v+1 WHERE id=x AND version=3` succeeds only if version wasn't bumped
by someone else.

---

## 37. Pessimistic Locking

**Definition:** Acquire a lock on the row before reading; everything else blocks until you commit.

**Example:** `SELECT ... FOR UPDATE` in Postgres blocks concurrent writers.

---

## 38. Distributed Locks

**Definition:** Locking a shared resource (across machines) so only one process at a time can do
something — typically via Redis Redlock, Zookeeper or etcd.

**Example:** Ensures only one scheduler instance fires the daily job even if 5 instances run.

---

## 39. Race Conditions

**Definition:** A bug where the outcome depends on the unpredictable interleaving of operations
across threads or processes.

**Example:** Two threads read balance=$100, both add $10, both write $110 (should be $120).

---

## 40. Deadlocks

**Definition:** Two or more operations each hold a lock the other needs, so all wait forever.

**Example:** Thread A locks Row 1 and waits for Row 2; Thread B locks Row 2 and waits for Row 1.

---

## 41. Memory Leaks

**Definition:** Memory that's allocated but never freed, slowly accumulating until the process
crashes.

**Example:** A cache that grows without bound because eviction logic is broken.

---

## 42. Garbage Collection

**Definition:** Automated memory management — runtime finds unreferenced objects and frees them.

**Example:** Python, Java and Go all have GCs. Sometimes GCs cause small pauses (latency spikes).

---

## 43. Thread Safety

**Definition:** Code that behaves correctly when multiple threads execute it concurrently without
arbitrary interleaving causing bugs.

**Example:** Using a `ConcurrentHashMap` instead of a regular `HashMap` when accessed by many
threads.

---

## 44. Backpressure

**Definition:** A signal from a slow consumer telling the producer to slow down so its buffer
doesn't overflow.

**Example:** When the message queue is almost full, the producer throttles its publishing rate.

---

## 45. Autoscaling

**Definition:** Automatically adding or removing compute capacity based on load metrics
(CPU, QPS, queue depth).

**Example:** AWS Auto Scaling adds 5 EC2 instances when average CPU > 70%.

---

## 46. Horizontal Scaling

**Definition:** Adding more machines to handle more load. Each handles part of the traffic.

**Example:** Going from 3 web servers to 30 web servers.

---

## 47. Vertical Scaling

**Definition:** Upgrading a single machine's resources (CPU, RAM, disk).

**Example:** Upgrading the DB server from 16 GB to 128 GB RAM.

---

## 48. CDN

**Definition:** A geographically distributed network of edge servers that cache and serve content
close to users.

**Example:** Cloudflare serves YouTube thumbnails from a server near you, not from California.

---

## 49. Edge Caching

**Definition:** Caching responses at CDN edge nodes near end users for low latency.

**Example:** Netflix caches popular episodes on edge servers in your city.

---

## 50. Cache Invalidation

**Definition:** Removing or updating cached entries when the underlying source-of-truth changes.

**Example:** When a user updates their avatar, you explicitly delete the cached image or set a
new cache key.

---

## 51. Feature Flags

**Definition:** Toggle functionality on/off at runtime without redeploying. Great for gradual
rollouts.

**Example:** LaunchDarkly turns a new UI on for 5% of users and 100% after metrics look fine.

---

## 52. Blue-Green Deployments

**Definition:** Two identical production environments (blue = current, green = new); switch all
traffic over after green is verified.

**Example:** Deploy to green; test; flip the load balancer; if something fails, instantly flip
back to blue.

---

## 53. Canary Releases

**Definition:** Roll out a new version to a small percentage of users first; expand to 100% if
healthy.

**Example:** Send 5% of traffic to v2 for 24 hours; promote to 100% if error rate is unchanged.

---

## 54. Rolling Deployments

**Definition:** Gradually replace old instances with new ones — usually one batch at a time.

**Example:** Kubernetes `Deployment` with `maxUnavailable: 0, maxSurge: 1` updates pods one at a
time.

---

## 55. Rollbacks

**Definition:** Reverting the application to the previous known-good version when a deploy
fails or a regression is detected.

**Example:** `kubectl rollout undo deployment/api` brings back the previous version.

---

## 56. Health Checks

**Definition:** An endpoint the orchestrator probes to decide whether an instance is alive and
healthy.

**Example:** `GET /health` returns 200 with a JSON body listing downstream statuses.

---

## 57. Liveness & Readiness Probes

**Definition:** Kubernetes probes. **Liveness** = restart if dead. **Readiness** = remove from
load balancer until ready.

**Example:** A model-serving pod is "alive" when the process runs, "ready" only after the model
has loaded from S3 into memory.

---

## 58. Monitoring

**Definition:** Continuously measuring and recording system health (CPU, latency, error rates,
queue depth).

**Example:** A Datadog dashboard showing red/green status for each microservice.

---

## 59. Logging

**Definition:** Recording structured (or unstructured) timestamped events emitted by
applications.

**Example:** Every API request logs `{ts, user_id, path, status, latency_ms}` to stdout →
file → log aggregator.

---

## 60. Distributed Tracing

**Definition:** Tracking a single request as it flows across multiple services by propagating a
trace ID and recording spans.

**Example:** Jaeger shows that a "checkout" request took 1.2s, of which auth=80ms,
cart=120ms, payment=900ms, inventory=100ms.

---

## 61. Metrics

**Definition:** Numerical time-series measurements about a system (counters, gauges,
histograms).

**Example:** `request_count_total`, `p99_latency_ms`, `active_connections`.

---

## 62. Alerting

**Definition:** Automatic notifications (PagerDuty, Slack, email) triggered when a metric
crosses a threshold.

**Example:** Page on-call when 5xx error rate > 1% for 5 minutes.

---

## 63. SLOs

**Definition:** **Service Level Objective** — internal reliability target like "99.9% of
requests under 300 ms."

**Example:** "Monthly availability ≥ 99.95%."

---

## 64. SLIs

**Definition:** **Service Level Indicator** — the actual measured value that feeds the SLO.

**Example:** "We currently achieve 99.92% success rate measured over 30 days."

---

## 65. Error Budgets

**Definition:** The amount of unreliability you're allowed within an SLO period — if you burn
it, you must freeze new releases.

**Example:** At 99.9% SLO over 30 days you have ~43 minutes of downtime allowed.

---

## 66. Observability

**Definition:** The ability to understand a system's internal state purely from its external
outputs (logs, metrics, traces, profiles).

**Example:** Production breaks at 3 AM — can you answer "why" without redeploying? That's
observability.

---

## 67. Secrets Management

**Definition:** Storing and accessing sensitive credentials (API keys, DB passwords, tokens)
securely with versioning and audit trail.

**Example:** HashiCorp Vault instead of `password="abc"` in a config file.

---

## 68. IAM

**Definition:** **Identity and Access Management** — controlling which principals (users,
services) can do what (actions) on which resources.

**Example:** AWS IAM lets a Lambda role `s3:GetObject` on a specific bucket only.

---

## 69. OAuth

**Definition:** Industry-standard delegated authorization protocol. Users grant limited access
to apps without sharing passwords.

**Example:** "Sign in with Google" — Google issues an access token scoped to the app.

---

## 70. JWT Rotation

**Definition:** Regularly issuing new JSON Web Tokens and invalidating old ones to limit blast
radius if a token is stolen.

**Example:** Access tokens expire in 15 min; refresh tokens rotate on each use.

---

## 71. TLS

**Definition:** **Transport Layer Security** — cryptographic protocol that encrypts data on the
wire (the "S" in HTTPS).

**Example:** Browser ↔ server all traffic is encrypted, preventing eavesdropping.

---

## 72. Encryption at Rest

**Definition:** Encrypting stored data on disk so a stolen drive is unreadable without the key.

**Example:** AWS S3 server-side encryption with KMS.

---

## 73. Encryption in Transit

**Definition:** Encrypting data while it moves across networks (often via TLS).

**Example:** Internal mTLS between microservices in a service mesh.

---

## 74. WAF

**Definition:** **Web Application Firewall** — filters HTTP traffic against rules for
SQLi/XSS/bad bots.

**Example:** AWS WAF blocks requests whose body contains `UNION SELECT`.

---

## 75. DDoS Protection

**Definition:** Defending against distributed denial-of-service attacks that overwhelm a
service with traffic.

**Example:** Cloudflare scrubs 10M rps attack traffic before it reaches your origin.

---

## 76. CORS

**Definition:** **Cross-Origin Resource Sharing** — browser-enforced rules that allow/block
cross-domain requests.

**Example:** Frontend at `app.com` cannot call `api.other.com` unless the API sends
`Access-Control-Allow-Origin`.

---

## 77. CSRF

**Definition:** **Cross-Site Request Forgery** — an attack where a hostile site makes the
victim's browser send a forged request to a logged-in site.

**Example:** Malicious page submits a hidden form to your bank. CSRF tokens prevent it.

---

## 78. SQL Injection

**Definition:** Injection of malicious SQL via user input to manipulate or dump a database.

**Example:** Login form accepts `' OR '1'='1` → bypasses auth. Parameterized queries prevent
this.

---

## 79. XSS

**Definition:** **Cross-Site Scripting** — injection of attacker-controlled JavaScript into a
page viewed by other users.

**Example:** Posting `<script>steal(document.cookie)</script>` in a comment. Sanitize + CSP
prevent it.

---

## 80. SSRF

**Definition:** **Server-Side Request Forgery** — tricking the server into making HTTP requests
on the attacker's behalf, often to a private network.

**Example:** A "fetch URL preview" feature hits `http://169.254.169.254/` and leaks cloud
credentials.

---

## 81. Database Migrations

**Definition:** Version-controlled, repeatable scripts that evolve the database schema over
time.

**Example:** Alembic migrates `V001_create_users` → `V002_add_email_column`.

---

## 82. Schema Versioning

**Definition:** Tracking the version of the database schema, often via a `schema_version` table.

**Example:** Migrations add rows to `flyway_schema_history`.

---

## 83. Disaster Recovery

**Definition:** Plan for recovering from catastrophic failures (data center loss, region
outage, ransomware).

**Example:** If AWS us-east-1 is gone, you can spin up in us-west-2 within 4 hours.

---

## 84. Backups

**Definition:** Periodic snapshots of data that can be restored if data is lost or corrupted.

**Example:** Daily Postgres snapshots to S3 with 30-day retention.

---

## 85. Failover

**Definition:** Automatically redirecting traffic to a redundant component when the primary
fails.

**Example:** Primary DB dies → replica is promoted and the load balancer switches in seconds.

---

## 86. Multi-Region Deployments

**Definition:** Deploying the same application to multiple geographic regions for lower
latency and disaster recovery.

**Example:** Deployed in us-east, eu-west and ap-south for global users.

---

## 87. Chaos Engineering

**Definition:** Proactively injecting failures into production-like environments to validate
resilience.

**Example:** Netflix's Chaos Monkey randomly kills production servers during business hours.

---

## 88. Cost Optimization

**Definition:** Continuously reducing cloud spending via right-sizing, spot instances,
lifecycle policies and reserved capacity.

**Example:** Run batch ML training on Spot instances at ~70% discount.

---

## 89. Cold Starts

**Definition:** Latency incurred the first time a serverless function runs (or after long
idle): container must be created and language runtime initialized.

**Example:** First AWS Lambda call after 10 min idle takes 1.5 s; the 1000th call takes 30 ms.

---

## 90. Serverless Limits

**Definition:** Constraints baked into serverless platforms: max execution time, max memory,
deployment package size, concurrent executions.

**Example:** AWS Lambda: max 15 min execution, 10 GB memory, 250 MB deployment package (zipped).

---

## 91. Latency

**Definition:** Time to complete a single request, end-to-end.

**Example:** API responds in 120 ms.

---

## 92. Throughput

**Definition:** Number of operations completed per unit of time.

**Example:** A server handles 5,000 requests/second.

---

## 93. P99 Latency

**Definition:** 99th percentile latency — the slowest 1% of requests.

**Example:** P99 = 800 ms means 99% of requests complete in <800 ms (but the slowest 1% take
longer).

---

## 94. Tail Latency

**Definition:** Latency at the extreme percentiles (P99, P99.9) — matters for distributed
systems where a single slow call stalls the whole request.

**Example:** Jeff Dean famously showed that a single request fan-out over 100 servers hits the
worst-case P99 of those 100.

---

## 95. Network Partitions

**Definition:** A failure mode where some nodes in a distributed system can't talk to others
(e.g., due to a network split).

**Example:** EU data center can't reach US data center for 30 seconds.

---

## 96. Clock Skew

**Definition:** Different machines' clocks drift apart, causing ordering and TTL bugs.

**Example:** Server A's clock is 200 ms ahead of Server B's — a "future" timestamp confuses
event ordering.

---

## 97. DNS

**Definition:** **Domain Name System** — translates human-friendly names to IP addresses.

**Example:** `google.com` → `142.250.80.46`.

---

## 98. TCP vs UDP

**Definition:** TCP = connection-oriented, reliable, ordered (web, email). UDP = connectionless,
fire-and-forget, low latency (video, gaming, DNS).

**Example:** Web traffic over TCP; live audio over UDP.

---

## 99. HTTP/2 & HTTP/3

**Definition:** Successors to HTTP/1.1. HTTP/2 multiplexes many requests over one connection.
HTTP/3 uses QUIC over UDP for faster, more resilient transport.

**Example:** A single TLS connection serves 100 image requests simultaneously over HTTP/2.

---

## 100. gRPC

**Definition:** High-performance RPC framework using HTTP/2 + Protocol Buffers for strongly-typed,
fast inter-service communication.

**Example:** Microservices at Google use gRPC instead of REST for internal calls.

---

## 101. Webhooks

**Definition:** User-defined HTTP callbacks triggered by events in another system.

**Example:** Stripe POSTs to `/webhooks/stripe` when a payment succeeds.

---

## 102. API Versioning

**Definition:** Explicitly versioning an API so breaking changes can be shipped without
breaking clients.

**Example:** `/v1/users` and `/v2/users` served simultaneously; clients migrate when ready.

---

## 103. Semantic Versioning

**Definition:** Versioning scheme `MAJOR.MINOR.PATCH` where MAJOR = breaking, MINOR =
features, PATCH = bug fixes.

**Example:** `2.5.1` → MAJOR=2 (breaking), MINOR=5 (feature), PATCH=1 (hotfix).

---

## 104. Infrastructure as Code

**Definition:** Managing and provisioning infrastructure via machine-readable definition files
instead of manual processes.

**Example:** A Terraform file deploys 10 EC2 instances, 2 load balancers and a database.

---

## 105. Terraform

**Definition:** A popular IaC tool; declarative `.tf` files describe the desired state of
multi-cloud resources (AWS, GCP, Azure, K8s).

**Example:** One `terraform apply` creates S3 + Lambda + DynamoDB.

---

## 106. Helm Charts

**Definition:** A package manager for Kubernetes — bundles all K8s manifests into a
versioned, parameterizable chart.

**Example:** `helm install postgres bitnami/postgres` deploys a full Postgres on K8s in
seconds.

---

## 107. Build Caching

**Definition:** Reusing build artifacts (compiled code, Docker layers, dependency downloads)
across builds.

**Example:** Docker caches unchanged layers so an unchanged rebuild takes seconds rather than
minutes.

---

## 108. Dependency Hell

**Definition:** The pain of conflicting transitive dependency versions across packages.

**Example:** Package A needs `numpy==1.20`; Package B needs `numpy==1.24` — they can't
coexist.

---

## 109. Production Incidents

**Definition:** Any unplanned event that degrades or interrupts service — usually classified
by severity (Sev-1, Sev-2…).

**Example:** Site down for 30 minutes during Black Friday — Sev-1 with executive
notification.

---

## 110. On-call

**Definition:** An engineering rotation where one or more engineers carry a pager and are
expected to respond to alerts and incidents, often outside business hours.

**Example:** You're on-call this week; a 3 AM page wakes you.

---

## 111. Postmortems

**Definition:** Blameless written analysis after an incident: timeline, root cause, impact,
action items.

**Example:** Documenting the 2-hour outage, why it happened, and 5 follow-ups to prevent
recurrence.

---

# Closing Note

You don't need deep expertise in all 111 concepts. The interview-winning skill is to be able
to say: **"I understand what X is, why it exists, and where I'd use it."** Pick the 15–20 most
relevant ones for your domain (data scientists: caching, Docker, model serving, monitoring,
latency) and you'll impress any interviewer.

Good luck!
