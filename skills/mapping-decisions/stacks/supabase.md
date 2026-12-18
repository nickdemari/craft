# Supabase

Use when: `supabase/config.toml` exists, or the app depends on `supabase_flutter` or `@supabase/supabase-js`.

Offline: no pick. Supabase's client libraries keep only the session on the device, so an app that must work offline chooses its local store and sync with the user, and makes each new row's ID on the device.

## Choices

### How do users sign in, if at all?

- When it matters: before any table holds data that belongs to one person. Row level security, privacy and abuse handling follow from it.
- What separates the options: what personal data you then hold, and how a user deletes it; whether visitors can use the app before signing up; how sign-up is kept from bots; whether sign-in sends email, and how it is sent in production (your own SMTP provider or a Send Email hook); whether users live in Supabase Auth or another provider; that OAuth providers added later link to the same user by email; that the same sign-in call sends a typed code when the email template carries `{{ .Token }}`, which Firebase Auth, for one, doesn't offer.
- Pick: email one-time codes from Supabase Auth, with only the code in the sign-in and sign-up emails, sent through your own SMTP provider. No password is stored, reset or leaked. The user types the code into the app, so a mail scanner that opens links can't use up the sign-in first.
- Leave it when: the app's customers require their staff to sign in through the company's own identity provider. Then SSO with SAML.
- Others: no accounts, anonymous sign-ins, email magic links, OAuth providers, passwords, phone sign-in, SSO with SAML, a third-party auth provider. Look for newer ones.
- Check: [Auth](https://supabase.com/docs/guides/auth), [Anonymous sign-ins](https://supabase.com/docs/guides/auth/auth-anonymous), [Custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp), [Passwordless email logins](https://supabase.com/docs/guides/auth/auth-email-passwordless), [Email templates](https://supabase.com/docs/guides/auth/auth-email-templates), [Identity linking](https://supabase.com/docs/guides/auth/auth-identity-linking), [SAML SSO](https://supabase.com/docs/guides/auth/enterprise-sso/auth-sso-saml)

### Does the client query the database?

- When it matters: before the first screen reads data. Every access rule hangs on it.
- What separates the options: whether data differs per user or is the same for everyone; whether the database should carry peak read traffic; how much the client can reach if a policy is wrong; whether the site must keep working when the backend is down or gone; that a mobile app's installed builds keep sending the queries they shipped with until people update, so exposed tables, columns, views and functions are a contract with the oldest build still in use.
- Pick: Supabase's client library against the Data API under row level security. Each query runs as the signed-in user, so one set of policies guards every client, and there is no API layer of your own to write, deploy and scale.
- Leave it when: every visitor sees the same data. Then static files that server code publishes to Storage or the host's CDN.
- Others: static files that server code publishes to Storage or the host's CDN, your own API in Edge Functions or a server. Look for newer ones.
- Check: [Data API](https://supabase.com/docs/guides/api), [Storage CDN](https://supabase.com/docs/guides/storage/cdn/fundamentals), [Securing your API](https://supabase.com/docs/guides/api/securing-your-api)

### Where does code that needs a secret run?

- When it matters: the app calls a paid API, sends email, or writes data a user shouldn't be able to write directly.
- What separates the options: whether the code runs next to the database, at the edge, or on a server you host; how it gets the secret and who can call it; whether it reaches the database through the Data API with a secret key, or through a Postgres connection that needs the database password. Queries the client sends straight to the Data API never pass through the app's own server, so scale.md's OpenTelemetry pick covers only the app's own server code.
- Pick: an Edge Function acting as the calling user under row level security. It holds the outside service's secret, while its reads and writes still pass the caller's policies, so a bug in it can't touch rows that user couldn't.
- Leave it when: the function needs rights the caller doesn't have, as a webhook, a scheduler or granting a credit does. Then a Supabase Edge Function with the secret key, which checks its caller in code.
- Others: Supabase Edge Functions with the secret key, Postgres functions, a server of your own. Look for newer ones.
- Check: [Edge Functions](https://supabase.com/docs/guides/functions), [Database functions](https://supabase.com/docs/guides/database/functions), [Vault](https://supabase.com/docs/guides/database/vault), [Connecting to Postgres](https://supabase.com/docs/guides/database/connecting-to-postgres), [Securing Edge Functions](https://supabase.com/docs/guides/functions/auth)

### How is one tenant kept from slowing the rest?

- When it matters: before many tenants share the project, if some reads through the Data API are costly. Limits added later move those reads behind something that counts them, on every screen that makes them.
- What separates the options: that the pre-request hook can count and refuse only POST, PUT, PATCH and DELETE, since GET and HEAD run read-only; that a read sent as POST runs on the primary, never a replica, and the client doesn't retry it; that an Edge Function can count each caller's requests in a store every instance shares, such as Redis; that until the project has a replica the function reads the primary, and a costly read whose screen must be fresh still reads the primary; that the function limits only reads the client can't also send straight to the Data API; that role statement timeouts and max rows bound each read but don't count them.
- Pick: an Edge Function in front of the costly reads that counts them per tenant, and reads the primary until the read replica decision's signal shows. A tenant over its share is refused before its read reaches the database.
- Leave it when: a customer's contract promises capacity no other customer shares. Then a separate Supabase project for that customer.
- Others: statement timeouts and max rows alone, the costly reads moved into database functions called with POST and counted by a pre-request hook, a separate Supabase project for that customer. Look for newer ones.
- Check: [Rate limiting Edge Functions](https://supabase.com/docs/guides/functions/examples/rate-limiting), [Read replicas](https://supabase.com/docs/guides/platform/read-replicas), [Securing your API](https://supabase.com/docs/guides/api/securing-your-api), [Timeouts](https://supabase.com/docs/guides/database/postgres/timeouts), [Automatic retries in supabase-js](https://supabase.com/docs/guides/api/automatic-retries-in-supabase-js), [Database](https://supabase.com/docs/guides/database/overview)

### How do scheduled jobs run?

- When it matters: the app pulls data from another service on a schedule, sends digests, cleans up, or does work too slow for a request.
- What separates the options: whether one run fits inside an Edge Function's time limits or has to be split into batches; how two runs are kept from overlapping; where the scheduler keeps the secret it calls with; how you find out a run failed, hung or never started; whether a job is sent in the same transaction as the write that causes it: each queue is a table, so a send in SQL, from a trigger on the written table or in the same database function as the write, commits or rolls back with the write, while a separate client call to send is its own request and can succeed or fail apart from it; that a trigger runs with the writer's rights, so grant insert on that one queue's table only, or follow the rule on `security definer` functions below; that the visibility timeout has to outlast the function's wall-clock limit, or a message still being worked returns to another run; that the consumer archives a message whose read count passes a limit and raises an alarm, so one that always fails stops cycling.
- Pick: Supabase Queues, worked through by an Edge Function that Supabase Cron starts. A message one run reads stays hidden from other runs until its visibility timeout passes and is deleted only when done, so work splits into batches that fit the function's limits and a failed piece returns for a later run.
- Leave it when: every scheduled job is SQL that reads and writes only the database. Then Supabase Cron running SQL.
- Others: Supabase Cron running SQL, Supabase Cron calling an Edge Function directly, a scheduler outside Supabase. Look for newer ones.
- Check: [Cron](https://supabase.com/docs/guides/cron), [Scheduling Edge Functions](https://supabase.com/docs/guides/functions/schedule-functions), [Edge Function limits](https://supabase.com/docs/guides/functions/limits), [Queues](https://supabase.com/docs/guides/queues), [Queues quickstart](https://supabase.com/docs/guides/queues/quickstart), [Consuming messages with Edge Functions](https://supabase.com/docs/guides/queues/consuming-messages-with-edge-functions), [pgmq functions](https://supabase.com/docs/guides/queues/pgmq), [pgmq](https://github.com/pgmq/pgmq), [Transactions](https://www.postgresql.org/docs/current/tutorial-transactions.html)

### How do schema changes reach production?

- When it matters: before a second environment exists, or a second person changes the schema.
- What separates the options: who can change production, and how; whether each pull request gets its own database; how auth settings, secrets and seed data differ per environment, given that merging applies migrations to production but applies Auth and API settings only when a `remotes` entry in the config names production; that a branch starts without data unless seeded, and each branch is its own Supabase instance; what each extra environment costs to keep running; that on merge the migration and the frontend deploy separately, so each expand migration merges in its own pull request before the code that uses it; for a mobile client, removing a column, view or function waits until no build still in use reads it.
- Pick: Supabase branching, with a persistent branch as staging. Each pull request gets a database built from its migrations that its frontend preview uses, the staging branch keeps its own settings and secrets, and merging to the production branch runs the migrations on production.
- Leave it when: pull requests aren't reviewed on preview deploys. Then separate projects for staging and production, with migrations pushed from CI.
- Others: separate projects for staging and production with migrations pushed from CI, a local stack plus one hosted project. Look for newer ones.
- Check: [Branching](https://supabase.com/docs/guides/deployment/branching), [Branching configuration](https://supabase.com/docs/guides/deployment/branching/configuration), [Branching with GitHub](https://supabase.com/docs/guides/deployment/branching/github-integration), [Branching integrations](https://supabase.com/docs/guides/deployment/branching/integrations), [Managing environments](https://supabase.com/docs/guides/deployment/managing-environments), [Local development](https://supabase.com/docs/guides/local-development)

### Where do database types come from?

- When it matters: before many features query the same tables.
- What separates the options: whether the client checks queries against the types: supabase-js does through the type given to `createClient`; `supabase_flutter` only for queries written with `table()`, where the pinned release has it, since `from()` takes column names as strings; whether types are generated from the local database built from the branch's migrations, or from the hosted project, which lags what a pull request changes; whether a script, a scheduled job or CI keeps them in sync, and what fails when they're stale; that generated view columns can show as nullable when they aren't, and need overrides; whether every feature and package imports the same generated file.
- Pick: `supabase gen types` from the local stack, rebuilt from the branch's migrations, with CI failing when the committed file differs. The types change in the same pull request as the migration that changes the schema, so a typed query that no longer fits fails the type check before it merges.
- Leave it when: another repository owns the schema and its migrations. Then types generated from the hosted project.
- Others: no types, types written by hand, types generated from the hosted project. Look for newer ones.
- Check: [Generating TypeScript types](https://supabase.com/docs/guides/api/rest/generating-types), [supabase gen types](https://supabase.com/docs/reference/cli/supabase-gen-types), [Database migrations](https://supabase.com/docs/guides/deployment/database-migrations), [supabase-flutter](https://github.com/supabase/supabase-flutter)

### Realtime or polling?

- When it matters: data changes while people watch, as in chat, dashboards, live scores or shared editing.
- What separates the options: how fresh the screen must be, and how many viewers watch the same data at once; that Postgres Changes authorizes every event against each subscriber, on one thread, so its cost grows with viewers; whether every change must arrive or a regular snapshot is enough, since Broadcast delivers a message to connected clients and then drops it, and replay is opt-in on private channels only, so a client that was away refetches each screen when it reconnects; how access rules apply to what is pushed, deletes included, and that channel access is checked when a client joins, then cached for the connection; whether a table has to join the Realtime publication.
- Pick: Realtime Broadcast from the database, sent by triggers to private channels. A trigger sends each change once and Realtime fans it out, so cost grows with writes rather than with viewers, and a policy on `realtime.messages` decides who can join each channel.
- Leave it when: a refresh on a timer is fresh enough for every screen people watch. Then polling the Data API.
- Others: Realtime Postgres Changes, polling the Data API, polling files that server code republishes. Look for newer ones.
- Check: [Realtime](https://supabase.com/docs/guides/realtime), [Postgres Changes](https://supabase.com/docs/guides/realtime/postgres-changes), [Realtime authorization](https://supabase.com/docs/guides/realtime/authorization), [Subscribing to database changes](https://supabase.com/docs/guides/realtime/subscribing-to-database-changes), [Broadcast](https://supabase.com/docs/guides/realtime/broadcast)

### Where do user files live?

- When it matters: users upload files, or the app serves files it generates.
- What separates the options: who may read each file (a public bucket serves any file to anyone with its path; a private bucket checks policies or a signed URL); how upload and read rules are written; whether images are resized on the fly; how files are cached; whether the client uploads through the resumable endpoint: supabase-js through a TUS client such as `tus-js-client` or Uppy, `supabase_flutter` only where the pinned release has `resumableUpload`.
- Pick: Supabase Storage with private buckets. Every file operation is refused until a policy on `storage.objects` allows it, so files answer to the same users and policies as the tables.
- Leave it when: a contract or law requires the files to stay in a cloud account the company controls. Then an object store in that account.
- Others: Supabase Storage with public buckets, another S3-compatible object store, no uploads. Look for newer ones.
- Check: [Storage](https://supabase.com/docs/guides/storage), [Storage access control](https://supabase.com/docs/guides/storage/security/access-control), [Resumable uploads](https://supabase.com/docs/guides/storage/uploads/resumable-uploads), [What is Amazon S3?](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html)

### How much recent data can a restore lose?

- When it matters: before launch; again when traffic or the data's value changes; and when the app has an end date.
- What separates the options: whether the project may pause when idle; the traffic you expect at the busiest moment; how much data you can afford to lose, and whether a restore has been rehearsed, for example into a new project; that database backups don't include files stored through the Storage API; for an app with an end date, whether it can be frozen as static files and the project deleted.
- Pick: point-in-time recovery. A restore can reach any moment, so a bad migration or a mass delete loses only what came after it, where a daily backup can lose a day of writes.
- Leave it when: all the data can be rebuilt from another source. Then daily backups.
- Others: your own scheduled exports, daily backups. Look for newer ones.
- Check: [Backups](https://supabase.com/docs/guides/platform/backups), [Free project pausing](https://supabase.com/docs/guides/platform/free-project-pausing)

## Later, on a signal

### When does server code connect through the pooler, and in which mode?

- When it matters: Edge Functions, serverless routes or a server of your own connect to Postgres instead of going through the Data API.
- Signal: requests wait for, or fail to get, a database connection at the busiest hour, or connections near the database's limit.
- What separates the options: whether the code is a long-lived server or opens many short-lived connections, as serverless and edge code do; whether the host can reach IPv6, since the direct connection and the dedicated pooler use IPv6 unless the project buys the IPv4 add-on, while the shared pooler always uses IPv4; whether its Postgres client uses prepared statements, which the shared pooler doesn't support in transaction mode; that the Data API, Auth and Storage share the database's connection limit, and pool size is set per role and applies to both poolers.
- Pick: the shared pooler in transaction mode, with prepared statements off. It is reachable over IPv4 from any host on every plan, and lends each connection for one transaction, so every short-lived client shares a small set of connections.
- Others: a direct connection, the shared pooler in session mode, the dedicated pooler. Look for newer ones.
- Check: [Connecting to Postgres](https://supabase.com/docs/guides/database/connecting-to-postgres), [Connection management](https://supabase.com/docs/guides/database/connection-management), [IPv4 address](https://supabase.com/docs/guides/platform/ipv4-address)

### What changes first when the database is the bottleneck?

- When it matters: the database is the bottleneck at the busiest hour.
- Signal: CPU, memory or disk IO stays at the compute size's limit at the busiest hour.
- What separates the options: whether a few statements cause most of the load (the Query Performance report and `pg_stat_statements` show which, and the index advisor suggests indexes for them); whether disk IO is the limit, since the compute size caps it whatever the disk is provisioned for; that a compute change brings downtime, so it never happens on its own; whether reads could move to replicas instead.
- Pick: indexes and query fixes, starting with the statements `pg_stat_statements` shows taking the most total time. Fixing where the time goes lowers the load without the downtime a compute change brings.
- Others: a bigger compute size, more provisioned disk IO, read replicas. Look for newer ones.
- Check: [Compute and disk](https://supabase.com/docs/guides/platform/compute-and-disk), [Inspecting your database](https://supabase.com/docs/guides/observability/inspect), [index_advisor](https://supabase.com/docs/guides/database/extensions/index_advisor), [pg_stat_statements](https://www.postgresql.org/docs/current/pgstatstatements.html)

### When do reads go to read replicas?

- When it matters: most traffic reads, or many users sit far from the database's region.
- Signal: reads at the busiest hour slow writes past the target, or users far from the database see reads slower than the target.
- What separates the options: the API load balancer sends Data API reads to the nearest database and writes to the primary; Auth always uses the primary; a read-only database function reaches a replica only when called with `get: true`; requests through a custom domain skip the load balancer; replication is asynchronous, and the Data API can't wait for a replica to catch up, so far users still read the primary for screens that must be fresh; that the read replica docs describe no promotion of a replica to take writes, so scale.md's failover half has no documented path.
- Pick: a replica's own endpoint, nearest the user, chosen in code for screens that tolerate older data. A screen that must be fresh never reads a copy, where the load balancer sends every GET to the nearest database whatever its screen needs.
- Others: the primary for everything, the API load balancer endpoint. Look for newer ones.
- Check: [Read replicas](https://supabase.com/docs/guides/platform/read-replicas)

### When do migrations from many people need rules for order and review?

- When it matters: several people or teams add migrations to the same Supabase project.
- Signal: migrations from parallel branches collide, or one created early but merged late sorts before migrations production already ran.
- What separates the options: migrations apply in timestamp order, so one created before another but merged after it sorts before migrations production already ran, and `db push` has an `--include-all` flag for migrations missing from the remote history; whether CI is the only thing that pushes, since pushes from several machines conflict; declarative schema files in `supabase/schemas/` can be split by table or feature, with migrations generated from them, but data changes, buckets included, and objects you create inside `auth` or `storage`, such as functions and indexes, still need hand-written migrations, while policies on tables in `auth` and on `storage.objects` are captured; who reviews a change to a table more than one feature reads.
- Pick: declarative schema files split by feature, with each branch's migration generated again after a rebase on main. The new migration comes from comparing the merged schema files with the migration history, so it sorts after every migration production has run and holds only that branch's change.
- Others: hand-written migrations, a branch database per pull request. Look for newer ones.
- Check: [Database migrations](https://supabase.com/docs/guides/deployment/database-migrations), [Declarative database schemas](https://supabase.com/docs/guides/local-development/declarative-database-schemas), [supabase db push](https://supabase.com/docs/reference/cli/supabase-db-push)

## Rules worth recording

### Every exposed table has row level security on

- When it matters: always, because the client holds a key that can reach the database.
- Why: grants decide whether a role reaches a table, and row level security decides which rows. A table the API can reach without it is readable and writable by every role granted on it, and anyone with the publishable key can act as one of them. Views skip row level security by default, since they are usually created by the `postgres` user: set `security_invoker = true` on each view, or keep it out of exposed schemas.
- Check: [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security), [Securing your API](https://supabase.com/docs/guides/api/securing-your-api)

### Secret keys never reach the client

- When it matters: always. A secret key bypasses every policy.
- Why: anything built into the client, such as a `VITE_` variable, your framework's public prefix or a Dart define, is bundled into the code every user downloads. Secret keys live in Edge Function secrets or Vault, never in the repo or a migration.
- Check: [API keys](https://supabase.com/docs/guides/getting-started/api-keys), [Env variables](https://vite.dev/guide/env-and-mode), [Compilation environment declarations](https://dart.dev/libraries/core/environment-declarations), [Function secrets](https://supabase.com/docs/guides/functions/secrets)

### Private tables stay out of exposed schemas

- When it matters: the app keeps job runs, raw imports, audit logs or anything else only server code should touch.
- Why: a table in an exposed schema is reachable from the client as soon as it's created or after one grant, depending on the project's default privileges. Server code reaches private tables through functions only it may execute. If queues are exposed through `pgmq_public`, grant its functions to `service_role` only, or have the consumer read `pgmq` over a pooler connection.
- Check: [Securing your API](https://supabase.com/docs/guides/api/securing-your-api), [Using custom schemas](https://supabase.com/docs/guides/api/using-custom-schemas), [Queues quickstart](https://supabase.com/docs/guides/queues/quickstart)

### Database functions run with the caller's rights

- When it matters: you write a Postgres function the API can call.
- Why: a `security definer` function runs with the privileges of the role that owns it and can return rows the caller isn't allowed to read. Where one can't be avoided, give it an empty `search_path`, keep it out of exposed schemas, and revoke execute from the `public` role, which holds it by default, and from every other role that doesn't need it.
- Check: [Database functions](https://supabase.com/docs/guides/database/functions), [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security), [`CREATE FUNCTION`](https://www.postgresql.org/docs/current/sql-createfunction.html)

### Policies never trust user-editable metadata

- When it matters: a policy checks a role, a plan or a team.
- Why: users can update their own `raw_user_meta_data`, so a policy that reads it lets them grant themselves access. Keep authorization data in app metadata or a table they can't write. The tenant or the user, as scale.md picks, is a column on each row, and every policy filters on it.
- Check: [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)

### Policies stay fast on big tables

- When it matters: any table under row level security that will grow.
- Why: a policy is a `where` clause on every query. Index each column it reads, and wrap auth functions as `(select auth.uid())` so they run once per statement, not once per row. Name the role with `to`, and repeat the policy's filter in the query; the performance advisor flags policies that call auth functions per row.
- Check: [RLS performance](https://supabase.com/docs/guides/database/postgres/row-level-security-performance), [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security), [Database advisors](https://supabase.com/docs/guides/observability/advisors)

### Server code checks its caller

- When it matters: server code acts for a signed-in user, or an Edge Function runs a job, holds a secret key, or answers a scheduler or webhook.
- Why: an Edge Function's URL is public, and the platform's token check also accepts the project's publishable key, which every client holds, so check a shared secret or the webhook's signature in code before doing anything. `supabase.auth.getSession()` reads the session from the cookie without revalidating it, so its user can't be trusted: check the user with `getClaims()` or `getUser()` before acting on it.
- Check: [Securing Edge Functions](https://supabase.com/docs/guides/functions/auth), [Auth headers](https://supabase.com/docs/guides/functions/auth-headers), [Creating a Supabase client for SSR](https://supabase.com/docs/guides/auth/server-side/creating-a-client)

### Data checks run in the database

- When it matters: a value has to stay valid whoever writes it: the client, a job, or a bug in either.
- Why: the client can call the Data API directly, so a check that lives only in the client's code is a suggestion. Constraints, triggers and the database clock hold for every writer; a timestamp sent by a client can be anything. The ID column's default is `uuidv7()` where the project's Postgres has it, and `gen_random_uuid()` otherwise. A client that resends a write, or writes offline, makes the new row's ID itself as a UUIDv7, as scale.md picks, so a resent insert meets the primary key instead of adding a row, and the insert policy still decides whether the row is accepted. Order still comes from a column the database sets, never from that ID.
- Check: [Constraints](https://www.postgresql.org/docs/current/ddl-constraints.html), [Current date and time](https://www.postgresql.org/docs/current/functions-datetime.html#FUNCTIONS-DATETIME-CURRENT), [Default values](https://www.postgresql.org/docs/current/ddl-default.html), [UUID type](https://www.postgresql.org/docs/current/datatype-uuid.html), [UUID functions](https://www.postgresql.org/docs/current/functions-uuid.html)

### Every Data API read is bounded in rows and in time

- When it matters: the client or server code reads through the Data API.
- Why: each request returns at most the project's max rows, so a read that expects every row comes back short as the table grows. Page by keyset: order on a unique column and filter past the last row with `.gt()` or `.lt()` and `.limit()`; `range()` is offset paging, for numbered pages only. The cursor is the last row's key, not an opaque one, because the client builds the query and there is no server of your own whose paging could change behind it. A request that hangs never fails, so nothing retries it: give it a timeout. Retry at one layer, since many retries at once can exhaust the Data API's connection pool. Where the pinned release has them, Supabase's client libraries retry Data API GET and HEAD reads, `.from()` selects and `.rpc()` with `get: true`, on temporary server errors and network errors, supabase-js and supabase_flutter alike: turn retries off for those queries in a React data cache, and add none in a Flutter repository. Other reads retry at one layer above.
- Check: [Supabase CLI config](https://supabase.com/docs/guides/local-development/cli/config), [Update a project's PostgREST config](https://supabase.com/docs/reference/api/v1-update-postgrest-service-config), [range()](https://supabase.com/docs/reference/javascript/range), [gt()](https://supabase.com/docs/reference/javascript/gt), [limit()](https://supabase.com/docs/reference/javascript/limit), [Automatic retries in supabase-js](https://supabase.com/docs/guides/api/automatic-retries-in-supabase-js), [postgrest changelog](https://pub.dev/packages/postgrest/changelog)

### Schema changes and grants are migrations

- When it matters: from the first table.
- Why: grants written in git beside each table mean no environment depends on the project's defaults. Changes made in the dashboard bypass the migration history and make later pushes fail.
- Check: [Database migrations](https://supabase.com/docs/guides/deployment/database-migrations), [Securing your API](https://supabase.com/docs/guides/api/securing-your-api)

### Every secured table has policy tests

- When it matters: any table under row level security.
- Why: a policy that filters a row out raises no error; the query matches zero rows. A test of an allowed write can then pass on a write that changed nothing, so each test checks that the write changed what it should. `supabase test db` runs the tests.
- Check: [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
