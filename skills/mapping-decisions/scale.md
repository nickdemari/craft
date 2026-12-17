# Scale

Use when: every app.

## Choices

### How are records identified?

- When it matters: always. IDs end up in URLs, other tables, logs and other systems, so changing them later touches all of those.
- What separates the options: whether IDs can be made on more than one server or database without clashing, which decides whether data can later be merged or split (a sequence is unique only within one database); whether new IDs sort by creation time, which keeps index inserts close together but tells anyone who sees the IDs which came first; whether knowing one ID helps guess the next. No ID is a permission check: every lookup still checks who is asking.
- Options to compare: database sequences, random UUIDs, time-ordered UUIDs, ULIDs, a sequence for joins inside the database with a random ID for anything public. Look for newer ones.
- Check: [Universally Unique IDentifiers (UUIDs)](https://www.rfc-editor.org/rfc/rfc9562.html), [UUID type](https://www.postgresql.org/docs/current/datatype-uuid.html), [Sharding pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/sharding)

### What does the data divide on?

- When it matters: the target is more than one database can hold or write, each customer's data must be kept, moved or deleted as a unit, or old data is deleted in bulk by age, which partitions inside one database can do. Then decide it early: adding the key to every table and query on a live system is the expensive part. If none of these holds, it can wait.
- What separates the options: which key most queries already carry, since a query without it has to ask every part; whether the key ever changes, since a changed key moves the row; whether it spreads writes or piles new ones on one part, as a key that only grows does; whether uniqueness rules and transactions stay inside one key, since a partitioned table can enforce a unique rule only when the rule includes the key, and transactions across parts are slower, weaker or not offered, depending on the system. Changing the key later means moving all the data.
- Options to compare: tenant or account, user, region, time, a hash of one of these, several of these combined.
- Check: [Sharding pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/sharding), [Data partitioning](https://learn.microsoft.com/en-us/azure/well-architected/design-guides/partition-data), [Table partitioning](https://www.postgresql.org/docs/current/ddl-partitioning.html)

### Which work leaves the request?

- When it matters: the app sends email, calls slow or outside services, builds files, or does anything the user doesn't need finished before the page answers.
- What separates the options: what the user must see done before the answer, such as a payment taken, and what can finish after, such as its receipt; how the user learns the result (a status they check, a push, an email); whether the work may run again or out of order, since most queues deliver at least once and don't keep order across workers; how a job is recorded so it commits with the write that causes it, since a crash between the two loses the job, or runs one for a write that was rolled back; whether a spike should slow the queue or the pages.
- Options to compare: work done inside the request, a queue with workers, jobs written to a table in the same transaction (an outbox), a status the client polls, a push to the client when the work is done, scheduled jobs. Look for newer ones.
- Check: [Queue-Based Load Leveling pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling), [Asynchronous Request-Reply pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply), [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

### How fresh must each read be?

- When it matters: any read may come from a copy, now or later: a read copy of the database, a cache, a search index or a CDN.
- What separates the options: which screens must show users their own change at once, such as a saved setting or a cart, and which can trail, such as counts and feeds; how a read that must be fresh gets fresh data (go to the primary, make the write wait until copies have applied it, make the read wait until its copy catches up, or carry a token from the write). Making every read fresh slows writes or costs availability.
- Options to compare: every read from the primary, read-your-writes within a session, reads from copies that trail by a set bound, reads from copies that catch up eventually.
- Check: [Hot standby](https://www.postgresql.org/docs/current/hot-standby.html), [Log-shipping standby servers](https://www.postgresql.org/docs/current/warm-standby.html), [Consistency levels](https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels)

### How are lists paged?

- When it matters: any screen or API returns a list that grows with the data. The paging style is part of the API contract.
- What separates the options: whether a page costs more the deeper it is, since rows skipped by an offset are still read; whether rows added or deleted between requests make pages skip or repeat; whether clients can jump to a page number or only move to the next one; a sort order that is unique, without which pages aren't stable.
- Options to compare: for how a page is found, offset and limit or keyset paging on a unique sort; for what the client sends, a page number, a cursor or continuation token, or a next-page link in each response.
- Check: [LIMIT and OFFSET](https://www.postgresql.org/docs/current/queries-limit.html), [Support pagination](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-implementation#support-pagination-for-requests-that-might-return-large-numbers-of-objects)

### How is one tenant or user kept from slowing the rest?

- When it matters: customers, users or API clients share servers, a database or a queue. Limits shape the whole system, and adding them later is expensive.
- What separates the options: what a limit counts against (a user, a tenant, an API key, an address) and what it counts (requests, work in flight, costly operations, stored data); what callers see when over it (a refusal that says when to retry, a slower queue, fewer features); whether the largest customers get their own capacity; whether one tenant's background jobs can fill a shared queue; where the counter lives when the app runs on several servers.
- Options to compare: per-caller rate limits, quotas on stored resources, separate queues or worker pools per tier, separate databases or deployments for the largest tenants, priority for interactive work over batch work. Look for newer ones.
- Check: [Noisy Neighbor antipattern](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/noisy-neighbor/noisy-neighbor), [Throttling pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/throttling), [Fairness in multi-tenant systems](https://builder.aws.com/content/3Eupj3d2bo4fEvlzYbICMZNhQ3B/fairness-in-multi-tenant-systems)

### How do schema changes ship while traffic runs?

- When it matters: the app will change its tables after launch without taking the site down.
- What separates the options: whether old and new code can both run against the schema during a deploy, with code that reads a new shape shipping before code that writes it; which changes your database makes without blocking writes, and which lock or rewrite the whole table, since some locks block reads too, even for a change that is quick; how long a change may wait for its lock; how a constraint check or index build on a large table runs without blocking writes; whether a deploy can still roll back once the schema has moved.
- Options to compare: expand and contract across several deploys, the database's own online change features, a tool that builds a copy of the table and swaps it in, a maintenance window. Look for newer ones.
- Check: [ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html), [Table-level locks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-TABLES), [lock_timeout](https://www.postgresql.org/docs/current/runtime-config-client.html#GUC-LOCK-TIMEOUT), [Building indexes concurrently](https://www.postgresql.org/docs/current/sql-createindex.html#SQL-CREATEINDEX-CONCURRENTLY), [Online DDL operations](https://dev.mysql.com/doc/refman/en/innodb-online-ddl-operations.html), [Ensure backwards compatibility for data store and schema changes](https://docs.aws.amazon.com/wellarchitected/latest/devops-guidance/dl.ads.5-ensure-backwards-compatibility-for-data-store-and-schema-changes.html), [Ensuring rollback safety during deployments](https://builder.aws.com/content/3F04j2yRAAMBuPSPs50xwXZqg01/ensuring-rollback-safety-during-deployments)

### How will you see what is slow?

- When it matters: always. Without it, the decisions under Later have no signal to wait for.
- What separates the options: whether instrumentation follows an open standard that many backends accept, or one vendor's own format; whether one request can be followed across services and into its database calls; whether latency is kept as a distribution, since an average hides the slowest requests; whether each dependency's time and errors are recorded; which targets are written down as objectives to alert on.
- Options to compare: OpenTelemetry sent to a backend you choose, a vendor's own agent, the cloud provider's built-in tools. Look for newer ones.
- Check: [What is OpenTelemetry?](https://opentelemetry.io/docs/what-is-opentelemetry/), [Observability primer](https://opentelemetry.io/docs/concepts/observability-primer/), [Instrumenting distributed systems for operational visibility](https://builder.aws.com/content/3EuxPBdIiiUhB5IK47p3O3fxhy7/instrumenting-distributed-systems-for-operational-visibility)

## Later, on a signal

### When do reads move to read copies of the database?

- When it matters: most traffic reads, and the target is more than one database can serve.
- Signal: reads at the busiest hour push write times past the target.
- What separates the options: how the app picks a copy for each query; which screens may show a copy's data, as settled under How fresh must each read be?; whether long queries on a copy can be cancelled by changes replaying from the primary; that copies take reads only, so they don't help with writes.
- Options to compare: the primary for everything, choosing a copy in app code, a proxy that routes reads, a cache instead. Look for newer ones.
- Check: [Hot standby](https://www.postgresql.org/docs/current/hot-standby.html), [Using replication for scale-out](https://dev.mysql.com/doc/refman/en/replication-solutions-scaleout.html)

### When does a connection pooler go in front of the database?

- When it matters: many app servers, workers or short-lived functions open their own database connections.
- Signal: connections near the database's limit at the busiest hour or during a deploy, or the database refuses new ones.
- What separates the options: where the pool lives (inside each app process, beside each server, one shared service, or built into a managed database), since a pool beside every instance can still add up to too many connections; whether a database connection is held for a client's whole session or only one transaction, and what happens to session state, such as settings, under the shorter hold; what the pooler does when the pool is full: wait, or refuse.
- Options to compare: a pool in each app process, a pooler beside each app server, one shared pooler service, the managed database's own pooler or proxy. Look for newer ones.
- Check: [How connections are established](https://www.postgresql.org/docs/current/connect-estab.html), [Connection pooling strategy](https://learn.microsoft.com/en-us/azure/postgresql/connectivity/concepts-connection-pooling-best-practices), [Amazon RDS Proxy](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy.html), [Avoiding pinning an RDS Proxy](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy-pinning.html)

### When does the app need a cache in front of the database?

- When it matters: many requests read the same data, and that data can be a little old.
- Signal: the same reads repeat at the busiest hour, and database time pushes pages past the target.
- What separates the options: how old each item may be and how a write clears it, since readers can see the old value in between; whether each server keeps its own copy, which can disagree with the others, or all share one; what happens when the cache starts empty or goes down, since a database that has come to lean on it may not carry the load alone; whether private data belongs in a shared cache.
- Options to compare: a cache in each app process, a shared cache service such as Redis, Valkey or Memcached, HTTP caching in front of the app, results precomputed in the database. Look for newer ones.
- Check: [Cache-Aside pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside), [Caching challenges and strategies](https://builder.aws.com/content/3K9TeXp6strMiJ4vhakpRD7BQWO/caching-challenges-and-strategies)

### When does the app need a CDN for files and pages?

- When it matters: the app serves images, scripts, downloads or pages that are the same for many users.
- Signal: users far from the servers load pages or files slower than the target, or serving files takes server capacity from requests that need the app.
- What separates the options: which responses are public and may be shared, and which belong to one user and must not be stored in a shared cache; how a new version reaches users, through new file names or a purge, since a purge does not clear browsers' caches; how private files are served, such as links that expire.
- Options to compare: files served by the app, object storage behind a CDN, a CDN in front of the whole site, signed links for private files. Look for newer ones.
- Check: [Static Content Hosting pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/static-content-hosting), [HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html)

### When is splitting data across databases needed?

- When it matters: the data or the writes could outgrow the largest database you can run.
- Signal: write times stay past the target after a larger server, read copies and a cache have been tried, or the data nears what one database can hold after a larger server, partitioning and archiving old data have been tried.
- What separates the options: the key chosen under What does the data divide on?; how queries that span parts run, since the slowest part sets their speed; whether any transaction must cross parts; how data moves when parts grow uneven (a lookup map, ranges, a hash, or region); how backups, restores and schema changes run on every part.
- Options to compare: separate databases per feature, rows split by key using a lookup, ranges, a hash or region, a database that splits data for you, such as Citus, Vitess, CockroachDB or Spanner. Look for newer ones.
- Check: [Sharding pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/sharding), [Data partitioning](https://learn.microsoft.com/en-us/azure/well-architected/design-guides/partition-data)

### When is search outside the database needed?

- When it matters: users search text, filter on many fields at once, or expect results ranked by relevance.
- Signal: search takes database time that pushes other pages past the target, or search itself misses the target.
- What separates the options: what the database's own full-text search already does, such as matching word forms, ranking and indexing; how a separate index is fed from the database it copies, and which screens may show its results, as settled under How fresh must each read be?; whether results must respect each user's permissions, which a separate index has to enforce itself; who runs and scales it.
- Options to compare: the database's own full-text search, a search engine you run such as Elasticsearch or OpenSearch, a managed search service. Look for newer ones.
- Check: [Full text search introduction](https://www.postgresql.org/docs/current/textsearch-intro.html), [Choose a search data store](https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/search-options)

### When are more workers added, scaled on how long work waits in the queue?

- When it matters: the app runs background jobs from a queue.
- Signal: the oldest job in the queue waits longer than the time promised for that work.
- What separates the options: whether to scale on the age of the oldest job, on queue length, or on CPU, since a long queue of quick jobs can be fine and a short queue of slow ones not; a ceiling on workers, since more workers move the load onto the database and the services they call; how long a new worker takes to start.
- Options to compare: a fixed number of workers, scaling on queue age or length, scaling to zero when idle, separate pools per job type. Look for newer ones.
- Check: [Competing Consumers pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/competing-consumers), [Avoiding insurmountable queue backlogs](https://builder.aws.com/content/3EuRcgkTP1MI0c7zM8W6HL3WIqA/avoiding-insurmountable-queue-backlogs), [Autoscaling guidance](https://learn.microsoft.com/en-us/azure/architecture/best-practices/auto-scaling)

### When does the app run in a second region?

- When it matters: users are spread far apart, the app must stay up through a region outage, or a law says where data lives.
- Signal: users far from the region miss the latency target, or the recovery time and data loss targets can't be met from one region.
- What separates the options: whether every region serves every user, or each user or tenant lives in a home region; which region takes writes, and how data copies between regions; how much recent data a failover may lose, since a copy that lags loses what it hadn't received; how traffic finds the right region; the cost of running and changing every region.
- Options to compare: one region with backups kept elsewhere, a standby region, users pinned to a home region, every region serving every user.
- Check: [Multi-regional deployment archetype](https://docs.cloud.google.com/architecture/deployment-archetypes/multiregional), [Deployment Stamps pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/deployment-stamp), [Geode pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/geodes), [Log-shipping standby servers](https://www.postgresql.org/docs/current/warm-standby.html)

## Rules worth recording

### Every write that can be retried is safe to repeat

- When it matters: a client, worker or queue can send the same write again, which is nearly always.
- Why: a request can succeed and its answer still be lost, so the retry runs it again: a duplicate charge, a duplicate email. The caller sends a unique ID with the write, the server returns the first result for a repeat, and it refuses a repeat whose details differ. Queues deliver at least once, so job handlers follow the same rule.
- Check: [Making retries safe with idempotent APIs](https://builder.aws.com/content/3Ev0BENTyBr0XxzRk5FDZzgNYos/making-retries-safe-with-idempotent-apis), [HTTP Semantics: idempotent methods](https://www.rfc-editor.org/rfc/rfc9110.html#name-idempotent-methods), [Queue-Based Load Leveling pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling)

### Every call to another service has a timeout, and retries back off

- When it matters: the app calls a database, another service or an outside API.
- Why: a call with no timeout holds a worker for as long as the other side hangs. Retries that come back at once, from every client together, add load to a service that is already struggling, so each waits longer than the last, with some randomness. Retry at one layer: retries stacked at several layers add long delays and extra load.
- Check: [Timeouts, retries, and backoff with jitter](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter), [Retry pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/retry)

### Every query and list is bounded

- When it matters: an endpoint or job reads a list, or runs a query, whose size grows with the data.
- Why: a query that returns every row is quick at launch and slow once the data grows. The server caps page size whatever the client asks, filters in the database rather than after loading everything, and a time limit on statements stops one query from holding the database.
- Check: [Extraneous Fetching antipattern](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/extraneous-fetching/), [Support pagination](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-implementation#support-pagination-for-requests-that-might-return-large-numbers-of-objects), [statement_timeout](https://www.postgresql.org/docs/current/runtime-config-client.html#GUC-STATEMENT-TIMEOUT)

### Queue backlogs are watched, and work that keeps failing is set aside

- When it matters: the app uses a queue or background jobs.
- Why: when work arrives faster than it finishes, the backlog grows and every job waits longer, so intake slows or sheds work before the backlog is too big to recover from. A job that always fails moves to a dead-letter queue instead of cycling, and anything that lands there raises an alarm.
- Check: [Queue-Based Load Leveling pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling), [Avoiding insurmountable queue backlogs](https://builder.aws.com/content/3EuRcgkTP1MI0c7zM8W6HL3WIqA/avoiding-insurmountable-queue-backlogs)

### Load tested against the target before launch

- When it matters: the app has a scale target.
- Why: a load test finds where the app breaks and which measure warns first, so you know what to watch. It runs on an environment shaped like production, with a realistic mix of requests and the real outside services, and the target sets pass or fail. A service that advises against load tests on it is replaced by a stand-in that waits as long as its live calls take.
- Check: [Performance testing](https://learn.microsoft.com/en-us/azure/well-architected/performance-efficiency/performance-test), [Load testing](https://docs.stripe.com/rate-limits#load-testing)

### Each request and job carries one ID through logs and traces

- When it matters: a request touches more than one service, worker or queue.
- Why: with one trace ID passed along, the logs from every service line up for a single request. A message put on a queue carries the context of the request that created it, so the job that handles it links back. Pass it in the standard header, so tools from different vendors read the same ID.
- Check: [Context propagation](https://opentelemetry.io/docs/concepts/context-propagation/), [Messaging spans](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/), [Trace Context](https://www.w3.org/TR/trace-context/), [Instrumenting distributed systems for operational visibility](https://builder.aws.com/content/3EuxPBdIiiUhB5IK47p3O3fxhy7/instrumenting-distributed-systems-for-operational-visibility)

### Any server can take any request

- When it matters: the app runs on more than one server, or its target needs it to.
- Why: a later request may reach a different server, and any server can be replaced. Sessions, uploads and scheduled work live in shared stores, not in one server's memory or disk, so no request or job depends on the server that handled an earlier one.
- Check: [Ensure that each request is stateless](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-implementation#ensure-that-each-request-is-stateless)
