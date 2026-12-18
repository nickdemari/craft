# Scale

Use when: every app. Every app is built to scale with its traffic: the Choices are made for every app they apply to,
and each Later decision waits for a signal the app's own monitoring shows.

## Choices

### How are records identified?

- When it matters: always. IDs end up in URLs, other tables, logs and other systems, so changing them later touches all of those.
- What separates the options: whether IDs can be made on more than one server or database without clashing, which decides whether data can later be merged or split (a sequence is unique only within one database); whether new IDs sort by creation time, which keeps index inserts close together but tells anyone who sees the IDs which came first, and on a database that splits rows into ranges by key sends every new row to the same range; whether knowing one ID helps guess the next. No ID is a permission check: every lookup still checks who is asking.
- Pick: UUIDv7. Any server or database can make one without clashing with another's, and new IDs sort by the time they were made, so index inserts stay close together.
- Leave it when: the database splits rows into ranges by key, such as Spanner or Firestore. Then random IDs, such as random UUIDs or Firestore's automatic IDs.
- Others: database sequences, random UUIDs, ULIDs, a sequence for joins inside the database with a random ID for anything public. Look for newer ones.
- Check: [Universally Unique IDentifiers (UUIDs)](https://www.rfc-editor.org/rfc/rfc9562.html), [UUID type](https://www.postgresql.org/docs/current/datatype-uuid.html), [Sharding pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/sharding), [Identity columns](https://www.postgresql.org/docs/current/ddl-identity-columns.html), [Spanner schema design](https://docs.cloud.google.com/spanner/docs/schema-design), [Firestore best practices](https://firebase.google.com/docs/firestore/best-practices)

### What does the data divide on?

- When it matters: the app stores data owned by an organization or a user. The app is built so its data can later split across databases on one key, and an owner's data can be kept, moved or deleted as a unit, as when a user deletes their account, which the App Store and Google Play require of apps that let users create one. Adding the key to every table and query on a live system is the expensive part.
- What separates the options: which key most queries already carry, since a query without it has to ask every part; whether the key ever changes, since a changed key moves the row; whether it spreads writes or piles new ones on one part, as a key that only grows does; whether uniqueness rules and transactions stay inside one key, since a partitioned table can enforce a unique rule only when the rule includes the key, and transactions across parts are slower, weaker or not offered; whether one tenant can outgrow a part: the largest tenants get a part of their own, and one bigger than a whole database needs a second key; where a record belongs to two owners at once, such as a conversation or an order between a buyer and a seller, since the other owner's reads of it cross parts unless it is copied to both. Changing the key later means moving all the data.
- Pick: the tenant, the organization that owns a group of users' data. Most queries, transactions and unique rules stay inside one tenant, and a tenant's data is kept, moved or deleted as a unit.
- Leave it when: users don't belong to an organization that shares their data. Then the user.
- Others: user, region, time (for partitions inside one database), a hash of one of these, several of these combined.
- Check: [Sharding pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/sharding), [Data partitioning](https://learn.microsoft.com/en-us/azure/well-architected/design-guides/partition-data), [Table partitioning](https://www.postgresql.org/docs/current/ddl-partitioning.html), [Choosing the distribution column](https://docs.citusdata.com/en/stable/sharding/data_modeling.html), [Citus cluster management](https://docs.citusdata.com/en/stable/admin_guide/cluster_management.html), [Storage and data in multitenant solutions](https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/approaches/storage-data), [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/#data-collection-and-storage), [Understanding Google Play's app account deletion requirements](https://support.google.com/googleplay/android-developer/answer/13327111)

### Where must each customer's data live?

- When it matters: a law or contract says where data lives.
- What separates the options: whether one place meets every customer's rules or different customers need different places; how each request finds the region that holds its data, since a router has to map each tenant to its deployment; whether a tenant ever moves, since moving one between deployments takes custom work; how reports that span customers run, since they have to query every region.
- Pick: each tenant in a home region, on deployment stamps. Each tenant's data and traffic stay in the region its rules name, and stamps run independently, so an outage in one leaves the others running.
- Leave it when: every customer's rules allow the same one country or area. Then one write region inside it.
- Others: one write region inside the one allowed area, rows placed by region in one database that spans regions.
- Check: [Deployment Stamps pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/deployment-stamp), [Geode pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/geodes), [Sharding pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/sharding), [Multi-regional deployment archetype](https://docs.cloud.google.com/architecture/deployment-archetypes/multiregional), [Disaster recovery options in the cloud](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html)

### Which work leaves the request?

- When it matters: the app sends email, calls slow or outside services, builds files, or does anything the user doesn't need finished before the page answers.
- What separates the options: what the user must see done before the answer, such as a payment taken, and what can finish after, such as its receipt; how the user learns the result (a status they check, a push, an email); whether the work may run again or out of order, since most queues deliver at least once and don't keep order across workers; how a job is recorded so it commits with the write that causes it, since a crash between the two loses the job, or runs one for a write that was rolled back; whether a spike should slow the queue or the pages.
- Pick: a queue with workers, fed by jobs written to a table in the same transaction (an outbox). A job commits or rolls back with the change that causes it, so a crash neither loses the job nor runs one for a change that was rolled back.
- Leave it when: the user must see the work finished in the answer, such as a payment taken, and its slowest run fits inside the host's limit on a request. Then work done inside the request, with a timeout shorter than that limit.
- Others: work done inside the request, jobs enqueued after the commit, a status the client polls, a push to the client when the work is done, scheduled jobs. Look for newer ones.
- Check: [Queue-Based Load Leveling pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling), [Asynchronous Request-Reply pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/asynchronous-request-reply), [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

### How fresh must each read be?

- When it matters: any read may come from a copy, now or later: a read copy of the database, a cache, a search index or a CDN.
- What separates the options: which screens must show users their own change at once, such as a saved setting or a cart, and which can trail, such as counts and feeds; how a read that must be fresh gets fresh data (go to the primary, make the write wait until copies have applied it, make the read wait until its copy catches up, or carry a token from the write). Each way has a cost: reading the primary spends its capacity, and its distance for far users; making writes wait for copies slows every commit and stalls commits while a copy is down; making reads wait slows those reads.
- Pick: every read from the primary. A screen nobody has checked reads fresh data, so a missed check costs speed, not a wrong answer.
- Leave it when: the app answers users from a region that doesn't take writes. Then read-your-writes within a session.
- Others: read-your-writes within a session, reads from copies that trail by a set bound, reads from copies that catch up eventually.
- Check: [Hot standby](https://www.postgresql.org/docs/current/hot-standby.html), [Log-shipping standby servers](https://www.postgresql.org/docs/current/warm-standby.html), [Consistency levels](https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels)

### How are lists paged?

- When it matters: any screen or API returns a list that grows with the data. The paging style is part of the API contract.
- What separates the options: whether a page costs more the deeper it is, since rows skipped by an offset are still read; whether rows added or deleted between requests make pages skip or repeat; whether clients can jump to a page number or only move to the next one; a sort order that is unique, without which pages aren't stable.
- Pick: keyset paging on a unique sort, sent as an opaque cursor. Each page costs the same however deep it is, rows added or deleted between requests don't make pages skip or repeat, and the server can change how it pages without breaking clients.
- Leave it when: users must jump straight to a numbered page. Then offset and limit with page numbers.
- Others: offset and limit, a page number, a next-page link in each response.
- Check: [LIMIT and OFFSET](https://www.postgresql.org/docs/current/queries-limit.html), [Support pagination](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-implementation#support-pagination-for-requests-that-might-return-large-numbers-of-objects), [Pagination (AIP-158)](https://google.aip.dev/158)

### How is one tenant or user kept from slowing the rest?

- When it matters: customers, users or API clients share servers, a database or a queue. Limits shape the whole system, and adding them later is expensive.
- What separates the options: what a limit counts against (a user, a tenant, an API key, an address) and what it counts (requests, work in flight, costly operations, stored data); what callers see when over it (a refusal that says when to retry, a slower queue, fewer features); whether the largest customers get their own capacity; whether one tenant's background jobs can fill a shared queue; where the counter lives when the app runs on several servers.
- Pick: per-tenant limits on requests weighted by cost and on work in flight, including queued jobs, counted in a store every server shares, with a refusal that says when to retry. Limits on cost and work in flight catch a cheap request that starts costly work, which a plain count lets through.
- Leave it when: a customer's contract promises capacity no other customer shares. Then a separate deployment for that customer.
- Others: quotas on stored resources, separate queues or worker pools per tier, separate databases or deployments for the largest tenants, priority for interactive work over batch work. Look for newer ones.
- Check: [Noisy Neighbor antipattern](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/noisy-neighbor/noisy-neighbor), [Throttling pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/throttling), [429 Too Many Requests](https://www.rfc-editor.org/rfc/rfc6585.html#section-4), [Deployment Stamps pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/deployment-stamp)

### How do schema changes ship while traffic runs?

- When it matters: the app will change the shape of its stored data after launch, in tables or in documents.
- What separates the options: whether old and new code can both run against the schema during a deploy, with code that reads a new shape shipping before code that writes it; which changes your database makes without blocking writes, and which lock or rewrite the whole table, since some locks block reads too, even for a change that is quick; how long a change may wait for its lock; how a constraint check or index build on a large table runs without blocking writes; whether a deploy can still roll back once the schema has moved; for documents, whether code reads both the old and the new shape for as long as documents of both shapes exist.
- Pick: expand and contract across several deploys. Each step leaves a schema that both the running code and the next release work with, so old and new code run side by side during a deploy and the deploy can still roll back.
- Leave it when: no one uses the app for a stretch of each day, such as an internal tool used only in working hours, and each change finishes inside that stretch. Then a maintenance window.
- Others: the database's own online change features, a tool that builds a copy of the table and swaps it in, a maintenance window. Look for newer ones.
- Check: [ALTER TABLE](https://www.postgresql.org/docs/current/sql-altertable.html), [Table-level locks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-TABLES), [lock_timeout](https://www.postgresql.org/docs/current/runtime-config-client.html#GUC-LOCK-TIMEOUT), [Building indexes concurrently](https://www.postgresql.org/docs/current/sql-createindex.html#SQL-CREATEINDEX-CONCURRENTLY), [Online DDL operations](https://dev.mysql.com/doc/refman/en/innodb-online-ddl-operations.html), [Ensure backwards compatibility for data store and schema changes](https://docs.aws.amazon.com/wellarchitected/latest/devops-guidance/dl.ads.5-ensure-backwards-compatibility-for-data-store-and-schema-changes.html), [Maintain different schema versions](https://www.mongodb.com/docs/manual/data-modeling/design-patterns/data-versioning/schema-versioning/), [Defining reliability targets](https://learn.microsoft.com/en-us/azure/well-architected/reliability/metrics)

### How will you see what is slow?

- When it matters: always. Without it, the decisions under Later have no signal to wait for.
- What separates the options: whether instrumentation follows an open standard that many backends accept, or one vendor's own format; whether one request can be followed across services and into its database calls; whether latency is kept as a distribution, since an average hides the slowest requests; whether each dependency's time and errors are recorded; which objectives are written down to alert on.
- Pick: OpenTelemetry, sent to any backend that accepts it. Traces follow one open standard that many backends accept, so changing the backend doesn't mean instrumenting its tracing again.
- Leave it when: the app's language has no official OpenTelemetry SDK with stable tracing. Then a vendor's own agent.
- Others: a vendor's own agent, the cloud provider's built-in tools. Look for newer ones.
- Check: [What is OpenTelemetry?](https://opentelemetry.io/docs/what-is-opentelemetry/), [Observability primer](https://opentelemetry.io/docs/concepts/observability-primer/), [Monitor end-to-end tracing of requests](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel06-bp07.html), [Language APIs and SDKs](https://opentelemetry.io/docs/languages/)

## Later, on a signal

### When do reads move to read copies of the database?

- When it matters: most traffic reads.
- Signal: at the busiest hour the primary runs near the limit of its CPU or disk, and reads are most of that load.
- What separates the options: how the app picks a copy for each query; which screens may show a copy's data, as settled under How fresh must each read be?; whether long queries on a copy can be cancelled by changes replaying from the primary; that copies take reads only, so they don't help with writes.
- Pick: choosing a copy in app code. A read moves to a copy only once its screen is known to tolerate older data, so a screen that must be fresh never reads a copy.
- Others: the primary for everything, a proxy that routes reads, a cache instead. Look for newer ones.
- Check: [Hot standby](https://www.postgresql.org/docs/current/hot-standby.html), [Using replication for scale-out](https://dev.mysql.com/doc/refman/en/replication-solutions-scaleout.html)

### When does a connection pooler go in front of the database?

- When it matters: many app servers, workers or short-lived functions open their own database connections.
- Signal: connections near the database's limit at the busiest hour or during a deploy, or the database refuses new ones.
- What separates the options: where the pool lives (inside each app process, beside each server, one shared service, or built into a managed database), since a pool beside every instance can still add up to too many connections; whether a database connection is held for a client's whole session or only one transaction, and what happens to session state, such as settings, under the shorter hold; what the pooler does when the pool is full: wait, or refuse.
- Pick: one pooling service that every server shares, run as more than one instance or by the database provider, lending each database connection for one transaction at a time. Every process on every server draws on one small set of connections.
- Others: a pool in each app process, a pooler beside each app server. Look for newer ones.
- Check: [How connections are established](https://www.postgresql.org/docs/current/connect-estab.html), [Connection pooling strategy](https://learn.microsoft.com/en-us/azure/postgresql/connectivity/concepts-connection-pooling-best-practices), [Amazon RDS Proxy](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy.html), [Avoiding pinning an RDS Proxy](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy-pinning.html), [PgBouncer features](https://www.pgbouncer.org/features.html)

### When does the app need a cache in front of the database?

- When it matters: many requests read the same data, and that data can be a little old.
- Signal: the same reads repeat at the busiest hour, and time in the database is most of a slow page's time.
- What separates the options: how old each item may be and how a write clears it, since readers can see the old value in between; whether each server keeps its own copy, which can disagree with the others, or all share one; what happens when the cache starts empty or goes down, since a database that has come to lean on it may not carry the load alone; whether private data belongs in a shared cache.
- Pick: one cache that every server shares, filled on a miss and cleared on a write. Every server reads the same entry and a write clears one copy, so servers don't disagree.
- Others: a cache in each app process, HTTP caching in front of the app, results precomputed in the database. Look for newer ones.
- Check: [Cache-Aside pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/cache-aside), [Caching guidance](https://learn.microsoft.com/en-us/azure/architecture/best-practices/caching)

### When does the app need a CDN for files and pages?

- When it matters: the app serves images, scripts, downloads or pages that are the same for many users.
- Signal: for users far from the servers, waiting on files is most of a page's load time, or serving files takes server capacity from requests that need the app.
- What separates the options: which responses are public and may be shared, and which belong to one user and must not be stored in a shared cache; what the CDN does with a response that has no caching header, since some store it anyway by default; how a new version reaches users, through new file names or a purge, since a purge does not clear browsers' caches; how private files are served, such as links that expire.
- Pick: a CDN in front of the whole site, with caching on only for routes that serve public files, which the app marks public. Repeat requests for those files are answered near the user, and a per-user page sits on a route the CDN never stores, so a missing or wrong header can't leak it.
- Others: files served by the app, object storage behind a CDN, signed links for private files. Look for newer ones.
- Check: [Static Content Hosting pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/static-content-hosting), [HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html), [CDN guidance](https://learn.microsoft.com/en-us/azure/architecture/best-practices/cdn), [Azure Front Door overview](https://learn.microsoft.com/en-us/azure/frontdoor/front-door-overview), [Caching in Azure Front Door](https://learn.microsoft.com/en-us/azure/frontdoor/front-door-caching), [CloudFront managed cache policies](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-cache-policies.html)

### When is splitting data across databases needed?

- When it matters: the app stores data owned by an organization or a user. Every such app is built so its data can split across databases once one database can't hold it or keep up with its writes.
- Signal: with features that don't join the rest already moved into their own databases, write times keep climbing at the busiest hour after a larger server, read copies and a cache have been tried, or the data nears what one database can hold after a larger server, partitioning and archiving old data have been tried.
- What separates the options: the key chosen under What does the data divide on?; how queries that span parts run, since the slowest part sets their speed; whether any transaction must cross parts; how data moves when parts grow uneven (a lookup map, ranges, a hash, or region); how backups, restores and schema changes run on every part.
- Pick: a database that splits data for you, such as Vitess or Citus. It routes each query to the part that holds its key and has its own commands to move data between parts, work a hand-built split leaves to app code.
- Others: separate databases per feature, rows split in app code by key using a lookup, ranges, a hash or region. Look for newer ones.
- Check: [Sharding pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/sharding), [Data partitioning](https://learn.microsoft.com/en-us/azure/well-architected/design-guides/partition-data), [What is Vitess](https://vitess.io/docs/overview/whatisvitess/), [Choosing the distribution column](https://docs.citusdata.com/en/stable/sharding/data_modeling.html), [Citus cluster management](https://docs.citusdata.com/en/stable/admin_guide/cluster_management.html)

### When is search outside the database needed?

- When it matters: users search text, filter on many fields at once, or expect results ranked by relevance.
- Signal: at the busiest hour the database runs near the limit of its CPU or disk and search queries are most of that load, or the database's own search can't match or rank what users search for.
- What separates the options: what the database's own full-text search already does, such as matching word forms, ranking and indexing; how a separate index is fed from the database it copies, and which screens may show its results, as settled under How fresh must each read be?; whether results must respect each user's permissions, which a separate index has to enforce itself; who runs and scales it.
- Pick: a managed search service, fed from the database. A search engine spreads its index across nodes, which the database's own search can't, and the provider runs the cluster, replaces failed nodes and scales it, so the team runs no search servers.
- Others: the database's own full-text search on the primary or on a read copy, a search engine you run such as Elasticsearch or OpenSearch. Look for newer ones.
- Check: [Full text search introduction](https://www.postgresql.org/docs/current/textsearch-intro.html), [Choose a search data store](https://learn.microsoft.com/en-us/azure/architecture/data-guide/technology-choices/search-options), [What is Amazon OpenSearch Service?](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/what-is.html)

### When are more workers added, and on what measure?

- When it matters: the app runs background jobs from a queue.
- Signal: the age of the oldest job keeps rising through the busiest hour instead of falling back between bursts.
- What separates the options: whether to scale on the age of the oldest job, on queue length, or on CPU, since a long queue of quick jobs can be fine and a short queue of slow ones not; whether quick and slow jobs share a queue, since a queue's workers scale on one setting for all its jobs; a ceiling on workers, since more workers move the load onto the database and the services they call; how long a new worker takes to start.
- Pick: scaling each queue's workers on the backlog per worker, up to a ceiling, with the backlog allowed per worker set from the time that queue's jobs take, so each queue drains between its bursts. Workers grow in step with the work waiting, so a long queue of quick jobs adds none, while a short queue of slow jobs adds them.
- Others: a fixed number of workers, scaling on the age of the oldest job, scaling on queue length alone, scaling to zero when idle, separate pools per job type. Look for newer ones.
- Check: [Competing Consumers pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/competing-consumers), [Fail fast and limit queues](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp04.html), [Autoscaling guidance](https://learn.microsoft.com/en-us/azure/architecture/best-practices/auto-scaling), [Scaling policy based on Amazon SQS](https://docs.aws.amazon.com/autoscaling/ec2/userguide/as-using-sqs-queue.html), [Background jobs: scaling and performance](https://learn.microsoft.com/en-us/azure/architecture/best-practices/background-jobs#scaling-and-performance-considerations)

### When does the app run in a second region?

- When it matters: users are spread far apart. For tenants pinned to a home region, this applies inside each tenant's allowed area.
- Signal: for users far from the region, network time on responses a CDN can't store, such as per-user pages and API calls, is most of each page's time.
- What separates the options: whether every region serves every user, or each user or tenant lives in a home region; which region takes writes, and how data copies between regions, since with one write region every write still crosses to it; whether recovery is the only need, since a standby region meets that and serves no users until a failover; how much recent data a failover may lose, since a copy that lags loses what it hadn't received; how traffic finds the right region; the cost of running and changing every region.
- Pick: every region serving every user, with writes sent to one region. Reads answer from the region nearest each user, and if the write region fails another is promoted to take writes, with no conflicting writes to reconcile.
- Others: one region with backups kept elsewhere, a standby region, users pinned to a home region, every region taking writes.
- Check: [Multi-regional deployment archetype](https://docs.cloud.google.com/architecture/deployment-archetypes/multiregional), [Deployment Stamps pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/deployment-stamp), [Geode pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/geodes), [Log-shipping standby servers](https://www.postgresql.org/docs/current/warm-standby.html), [Disaster recovery options in the cloud](https://docs.aws.amazon.com/whitepapers/latest/disaster-recovery-workloads-on-aws/disaster-recovery-options-in-the-cloud.html)

## Rules worth recording

### Every write that can be retried is safe to repeat

- When it matters: a client, worker or queue can send the same write again, which is nearly always.
- Why: a request can succeed and its answer still be lost, so the retry runs it again: a duplicate charge, a duplicate email. The caller sends a unique ID with the write, and the server returns the first result for a repeat. Queues deliver at least once, so job handlers follow the same rule.
- Check: [Make mutating operations idempotent](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel04-bp04.html), [HTTP Semantics: idempotent methods](https://www.rfc-editor.org/rfc/rfc9110.html#name-idempotent-methods), [Queue-Based Load Leveling pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling)

### Every call to another service has a timeout, and retries back off

- When it matters: the app calls a database, another service or an outside API.
- Why: a call with no timeout holds a worker for as long as the other side hangs. Retries that come back at once, from every client together, add load to a service that is already struggling, so each waits longer than the last, with some randomness. Retry at one layer: retries stacked at several layers add long delays and extra load.
- Check: [Control and limit retry calls](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp03.html), [Set client timeouts](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp05.html), [Retry pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/retry)

### Every query and list is bounded

- When it matters: an endpoint or job reads a list, or runs a query, whose size grows with the data.
- Why: a query that returns every row is quick at launch and slow once the data grows. The server caps page size whatever the client asks, filters in the database rather than after loading everything, and a time limit on statements stops one query from holding the database.
- Check: [Extraneous Fetching antipattern](https://learn.microsoft.com/en-us/azure/architecture/antipatterns/extraneous-fetching/), [Support pagination](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-implementation#support-pagination-for-requests-that-might-return-large-numbers-of-objects), [statement_timeout](https://www.postgresql.org/docs/current/runtime-config-client.html#GUC-STATEMENT-TIMEOUT)

### Queue backlogs are watched, and work that keeps failing is set aside

- When it matters: the app uses a queue or background jobs.
- Why: when work arrives faster than it finishes, the backlog grows and every job waits longer, so intake slows or sheds work before the backlog is too big to recover from. A job that always fails moves to a dead-letter queue instead of cycling, and anything that lands there raises an alarm. With an outbox, the backlog also sits in the outbox table on the primary, so watch the age of its oldest row too.
- Check: [Queue-Based Load Leveling pattern](https://learn.microsoft.com/en-us/azure/architecture/patterns/queue-based-load-leveling), [Fail fast and limit queues](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp04.html), [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

### Load tested to where it breaks, before launch

- When it matters: before launch, and before a change to how the app stores or serves its data.
- Why: adding load until something gives finds where the app breaks and which measure warns first, so an alert sits on that measure and each Later signal is known on this app. After launch, the test fails a release that breaks below the busiest load production has carried. It runs on an environment shaped like production, with a realistic mix of requests and the real outside services, except one whose test mode has lower limits than live or that advises against load tests, which gets a stand-in that waits as long as its live calls take.
- Check: [Performance testing](https://learn.microsoft.com/en-us/azure/well-architected/performance-efficiency/performance-test), [Load testing](https://docs.stripe.com/rate-limits#load-testing)

### Each request and job carries one ID through logs and traces

- When it matters: a request touches more than one service, worker or queue.
- Why: with one trace ID passed along, the logs from every service line up for a single request. A message put on a queue carries the context of the request that created it, so the job that handles it links back. With an outbox, the relay puts the message on the queue, not the request, so the trace context is stored with the outbox row. Pass it in the standard header, so tools from different vendors read the same ID.
- Check: [Context propagation](https://opentelemetry.io/docs/concepts/context-propagation/), [Messaging spans](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/), [Trace Context](https://www.w3.org/TR/trace-context/), [Monitor end-to-end tracing of requests](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel06-bp07.html), [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

### Any server can take any request

- When it matters: the app runs its own server code. Every app is built to add servers as its traffic grows.
- Why: a later request can reach a different server, and any server can be replaced. Sessions and uploads live in shared stores, not in one server's memory or disk; scheduled work runs once across all servers, not once on each; a message for users connected to another server goes through a shared channel. Apart from an open connection, no request or job depends on the server that handled an earlier one.
- Check: [Ensure that each request is stateless](https://learn.microsoft.com/en-us/azure/architecture/best-practices/api-implementation#ensure-that-each-request-is-stateless), [Make systems stateless where possible](https://docs.aws.amazon.com/wellarchitected/latest/framework/rel05-bp06.html), [Background jobs: schedule-driven triggers](https://learn.microsoft.com/en-us/azure/architecture/best-practices/background-jobs#schedule-driven-triggers), [SignalR hosting and scaling](https://learn.microsoft.com/en-us/aspnet/core/signalr/scale)

### Code keeps no state on a database connection

- When it matters: the app talks to its database over connections it holds open.
- Why: each added server opens its own connections, and the pooler that fixes that lends a connection for one transaction at a time, so settings, temporary tables, session locks and listeners left on a connection are lost, reach another request, or pin the connection to one client and undo the pooling. Code that keeps such state inside one transaction, and gives a listener a connection of its own outside the pool, lets the pooler go in later as a change of address. Setup that is the same on every connection, such as a time zone, goes in the pooler's query for new connections.
- Check: [PgBouncer features](https://www.pgbouncer.org/features.html), [PgBouncer configuration](https://www.pgbouncer.org/config.html), [Avoiding pinning an RDS Proxy](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/rds-proxy-pinning.html)
