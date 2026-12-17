# React with Supabase

Use when: `package.json` lists `react` and either `@supabase/supabase-js` or a `supabase/config.toml` exists.

## Choices

### Single-page app or server-rendered framework?

- When it matters: before the first page is built. Routing, hosting, sessions and the Content-Security-Policy follow from it.
- What separates the options: whether pages need server HTML for search engines and link previews; whether you need server code beside the pages; where the session lives (local storage by default, cookies when a server renders); for a single-page app, which router, and whether routes load their own data.
- Options to compare: a Vite single-page app with React Router or TanStack Router; a framework such as Next.js, React Router in framework mode, or TanStack Start. Look for newer ones.
- Check: [Creating a React app](https://react.dev/learn/creating-a-react-app), [Build a React app from scratch](https://react.dev/learn/build-a-react-app-from-scratch), [React Router modes](https://reactrouter.com/start/modes), [Server-side rendering with Supabase Auth](https://supabase.com/docs/guides/auth/server-side)

### How do users sign in, if at all?

- When it matters: before any table holds data that belongs to one person. Row level security, privacy and abuse handling follow from it.
- What separates the options: what personal data you then hold, and how a user deletes it; whether visitors can use the app before signing up; how sign-up is kept from bots; whether sign-in sends email, and how it is sent in production (your own SMTP provider or a Send Email hook); whether users live in Supabase Auth or another provider.
- Options to compare: no accounts, anonymous sign-ins, email magic link or one-time code, OAuth providers, passwords, phone sign-in, SSO with SAML, a third-party auth provider. Look for newer ones.
- Check: [Auth](https://supabase.com/docs/guides/auth), [Anonymous sign-ins](https://supabase.com/docs/guides/auth/auth-anonymous), [Custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp)

### Does the browser query the database?

- When it matters: before the first page reads data. Every access rule hangs on it.
- What separates the options: whether data differs per user or is the same for everyone; whether the database should carry peak read traffic; how much the browser can reach if a policy is wrong; that the pre-request hook can rate-limit only writes, so reads through the Data API can't be throttled there; whether the site must keep working when the backend is down or gone.
- Options to compare: supabase-js against the Data API under row level security; static files that server code publishes to Storage or the host's CDN; your own API in Edge Functions or a server. Look for newer ones.
- Check: [Data API](https://supabase.com/docs/guides/api), [Storage CDN](https://supabase.com/docs/guides/storage/cdn/fundamentals), [Securing your API](https://supabase.com/docs/guides/api/securing-your-api)

### Where does code that needs a secret run?

- When it matters: the app calls a paid API, sends email, or writes data a user shouldn't be able to write directly.
- What separates the options: whether the code runs next to the database, at the edge, or on a server you host; how it gets the secret and who can call it; whether it reaches the database through the Data API with a secret key, or through a Postgres connection that needs the database password.
- Options to compare: Supabase Edge Functions, an Edge Function acting as the calling user under row level security, Postgres functions, a server of your own. Look for newer ones.
- Check: [Edge Functions](https://supabase.com/docs/guides/functions), [Database functions](https://supabase.com/docs/guides/database/functions), [Vault](https://supabase.com/docs/guides/database/vault), [Connecting to Postgres](https://supabase.com/docs/guides/database/connecting-to-postgres), [Securing Edge Functions](https://supabase.com/docs/guides/functions/auth)

### How do scheduled jobs run?

- When it matters: the app pulls data from another service on a schedule, sends digests, cleans up, or does work too slow for a request.
- What separates the options: whether one run fits inside an Edge Function's time limits or has to be split into batches; how two runs are kept from overlapping; where the scheduler keeps the secret it calls with; how you find out a run failed, hung or never started.
- Options to compare: Supabase Cron running SQL, Supabase Cron calling an Edge Function, Supabase Queues, a scheduler outside Supabase. Look for newer ones.
- Check: [Cron](https://supabase.com/docs/guides/cron), [Scheduling Edge Functions](https://supabase.com/docs/guides/functions/schedule-functions), [Edge Function limits](https://supabase.com/docs/guides/functions/limits), [Queues](https://supabase.com/docs/guides/queues)

### How do schema changes reach production?

- When it matters: before a second environment exists, or a second person changes the schema.
- What separates the options: who can change production, and how; whether each pull request gets its own database; how auth settings, secrets and seed data differ per environment; what each extra environment costs to keep running.
- Options to compare: separate Supabase projects with migrations pushed from CI, Supabase branching, a local stack plus one hosted project. Look for newer ones.
- Check: [Managing environments](https://supabase.com/docs/guides/deployment/managing-environments), [Branching](https://supabase.com/docs/guides/deployment/branching), [Local development](https://supabase.com/docs/guides/local-development)

### Where do database types come from?

- When it matters: before many features query the same tables. The type given to `createClient` is set once, and every query's types follow from it.
- What separates the options: whether types are generated from the local database built from the branch's migrations, or from the hosted project, which lags what a pull request changes; whether a script, a scheduled job or CI keeps them in sync, and what fails when they're stale; that generated view columns can show as nullable when they aren't, and need overrides; whether every feature and package imports the same generated file.
- Options to compare: no types, types written by hand, types generated by `supabase gen types` from the local stack, the same from the linked project. Look for newer ones.
- Check: [Generating TypeScript types](https://supabase.com/docs/guides/api/rest/generating-types)

### How does the client cache data?

- When it matters: more than one component reads the same data, or data changes while the page is open.
- What separates the options: caching and deduplicating requests; how a write updates what is on screen; refetching on a timer or when the tab regains focus; whether it works with server rendering and the router's loaders.
- Options to compare: TanStack Query, SWR, the router's loaders, the framework's own data loading. Look for newer ones.
- Check: [Fetching data with Effects](https://react.dev/reference/react/useEffect#fetching-data-with-effects), [TanStack Query](https://tanstack.com/query/latest/docs/framework/react/overview)

### Where does client state that several features share live?

- When it matters: before a second feature needs state another one holds, such as the selected team, a filter or a cart. Data from the database stays in the client cache above.
- What separates the options: whether each piece of state is lifted only as far as the closest parent of the components that use it; that a change to a context's value re-renders every component below its provider that reads it, and `memo` doesn't stop that, so a context many features read re-renders all of them; whether the state must survive a reload or a shared link, as the URL's search params do, which then need validating like any user input.
- Options to compare: state kept inside the feature, context with a reducer per feature, the router's search params, a store library such as Redux Toolkit, Zustand or Jotai. Look for newer ones.
- Check: [Sharing state between components](https://react.dev/learn/sharing-state-between-components), [Scaling up with a reducer and context](https://react.dev/learn/scaling-up-with-reducer-and-context), [useContext](https://react.dev/reference/react/useContext#optimizing-re-renders-when-passing-objects-and-functions), [Search params](https://tanstack.com/router/latest/docs/guide/search-params)

### Realtime or polling?

- When it matters: data changes while people watch, as in chat, dashboards, live scores or shared editing.
- What separates the options: how fresh the screen must be, and how many viewers watch the same data at once; whether every change must arrive or a regular snapshot is enough; how access rules apply to what is pushed, deletes included; whether a table has to join the Realtime publication.
- Options to compare: Realtime Postgres Changes, Realtime Broadcast, polling the Data API, polling files that server code republishes. Look for newer ones.
- Check: [Realtime](https://supabase.com/docs/guides/realtime), [Postgres Changes](https://supabase.com/docs/guides/realtime/postgres-changes), [Realtime authorization](https://supabase.com/docs/guides/realtime/authorization)

### Where do user files live?

- When it matters: users upload files, or the app serves files it generates.
- What separates the options: who may read each file (a public bucket serves any file to anyone with its path; a private bucket checks policies or a signed URL); how upload and read rules are written; whether images are resized on the fly; how files are cached.
- Options to compare: Supabase Storage, another S3-compatible object store, no uploads. Look for newer ones.
- Check: [Storage](https://supabase.com/docs/guides/storage), [Storage access control](https://supabase.com/docs/guides/storage/security/access-control)

### Where is the frontend hosted?

- When it matters: before launch. It follows from the rendering choice.
- What separates the options: whether it runs server code or serves static files only; whether you can set response headers, such as a Content-Security-Policy, on every path; how it sends unknown paths to the app for client routing; which files it caches, and for how long.
- Options to compare: a host that serves static files only, such as GitHub Pages; a host that can also run the framework's server, such as Netlify, Vercel or Cloudflare. Look for newer ones.
- Check: [Deploying a static site](https://vite.dev/guide/static-deploy)

### How do styles pass a strict Content-Security-Policy?

- When it matters: the app sets a Content-Security-Policy, or will. Changing styling later touches every component.
- What separates the options: whether the tool injects `<style>` tags at runtime, which a strict policy blocks unless you allow `'unsafe-inline'` or add a fresh nonce to each response; whether design values live in one place; how values from data, like a bar's width, get set.
- Options to compare: CSS Modules, Tailwind CSS, plain CSS files, zero-runtime CSS-in-JS, CSS-in-JS with a runtime. Look for newer ones.
- Check: [CSS Modules](https://vite.dev/guide/features#css-modules), [Content Security Policy](https://vite.dev/guide/features#content-security-policy-csp)

### Which plan, backups and end of life?

- When it matters: before launch; again when traffic or the data's value changes; and when the app has an end date.
- What separates the options: whether the project may pause when idle; the traffic you expect at the busiest moment; how much data you can afford to lose, and whether a restore has been rehearsed, for example into a new project; that database backups don't include files stored through the Storage API; for an app with an end date, whether it can be frozen as static files and the project deleted.
- Options to compare: your own scheduled exports, daily backups, point-in-time recovery. Look for newer ones.
- Check: [Backups](https://supabase.com/docs/guides/platform/backups), [Free project pausing](https://supabase.com/docs/guides/platform/free-project-pausing)

## Later, on a signal

### When does server code connect through the pooler, and in which mode?

- When it matters: Edge Functions, serverless routes or a server of your own connect to Postgres instead of going through the Data API.
- Signal: requests wait for, or fail to get, a database connection at the busiest hour, or connections near the database's limit.
- What separates the options: whether the code is a long-lived server or opens many short-lived connections, as serverless and edge code do; whether the host can reach the direct connection, which is IPv6 unless the project adds IPv4; whether its Postgres client uses prepared statements, which the shared pooler doesn't support in transaction mode and the dedicated pooler does; that the Data API, Auth and Storage share the database's connection limit, and pool size is set per role.
- Options to compare: a direct connection, the shared pooler in session mode, the shared pooler in transaction mode, a dedicated pooler. Look for newer ones.
- Check: [Connecting to Postgres](https://supabase.com/docs/guides/database/connecting-to-postgres), [Connection management](https://supabase.com/docs/guides/database/connection-management)

### When is the fix a bigger compute size?

- When it matters: the database is the bottleneck at the busiest hour.
- Signal: CPU, memory or disk IO stays at the compute size's limit at the busiest hour.
- What separates the options: whether a few statements cause most of the load (the Query Performance report and `pg_stat_statements` show which, and the index advisor suggests indexes for them); whether disk IO is the limit, since the compute size caps it whatever the disk is provisioned for; that a compute change brings downtime, so it never happens on its own; whether reads could move to replicas instead.
- Options to compare: indexes and query fixes, a bigger compute size, more provisioned disk IO, read replicas. Look for newer ones.
- Check: [Compute and disk](https://supabase.com/docs/guides/platform/compute-and-disk), [Inspecting your database](https://supabase.com/docs/guides/observability/inspect), [index_advisor](https://supabase.com/docs/guides/database/extensions/index_advisor)

### When do reads go to read replicas?

- When it matters: most traffic reads, or many users sit far from the database's region.
- Signal: reads at the busiest hour slow writes past the target, or users far from the database see reads slower than the target.
- What separates the options: the API load balancer sends Data API reads to the nearest database and writes to the primary; Auth always uses the primary; a read-only database function reaches a replica only when called with `get: true`; requests through a custom domain skip the load balancer; replication is asynchronous.
- Options to compare: the primary for everything, the API load balancer endpoint, a replica's own endpoint chosen in code. Look for newer ones.
- Check: [Read replicas](https://supabase.com/docs/guides/platform/read-replicas)

### When do live updates move from Postgres Changes to Broadcast?

- When it matters: the app uses Postgres Changes, and many people watch the same tables.
- Signal: changes reach screens later than the target as the number of viewers grows.
- What separates the options: Postgres Changes checks every change against every subscriber's access, in order on a single thread, so its cost grows with viewers, not writes; how far filters, column selection and indexed policies cut that cost; Broadcast from the database sends each change once from a trigger and fans it out, stores each message as a row, and sets access with policies on private channels.
- Options to compare: Postgres Changes with filters, Broadcast from the database through triggers, Broadcast sent by server code. Look for newer ones.
- Check: [Postgres Changes](https://supabase.com/docs/guides/realtime/postgres-changes), [Subscribing to database changes](https://supabase.com/docs/guides/realtime/subscribing-to-database-changes), [Broadcast](https://supabase.com/docs/guides/realtime/broadcast)

### When does each screen load only its own code?

- When it matters: screens keep being added, and the router doesn't already split code by route.
- Signal: the first page's load time misses the target because of code for other screens.
- What separates the options: whether the router already splits code per route, as some do in framework or file-based modes; otherwise a screen's code loads on demand only through the router's `lazy` routes or React's `lazy` inside a `Suspense` boundary; whether a route's data loading starts before its screen's code arrives; where the loading state shows while that code downloads.
- Options to compare: React Router's `lazy` route property, TanStack Router's automatic code splitting, React's `lazy` with `Suspense`, a framework that splits by route. Look for newer ones.
- Check: [lazy](https://react.dev/reference/react/lazy), [Route object: lazy](https://reactrouter.com/start/data/route-object#lazy), [Automatic code splitting](https://reactrouter.com/explanation/code-splitting), [TanStack Router code splitting](https://tanstack.com/router/latest/docs/guide/code-splitting)

### When do features become workspace packages?

- When it matters: several teams work in the same frontend, or a second app shares its code.
- Signal: a change in one feature keeps breaking another.
- What separates the options: whether a lint rule checks imports, such as ESLint's `no-restricted-imports` patterns against another feature's internals; whether each package's `exports` field blocks imports of files it doesn't list; which package manager's workspaces the repository uses.
- Options to compare: a single package with lint rules on imports; npm, pnpm or Yarn workspaces, with an `exports` field in each package. Look for newer ones.
- Check: [no-restricted-imports](https://eslint.org/docs/latest/rules/no-restricted-imports), [Package exports](https://nodejs.org/api/packages.html#exports), [pnpm workspaces](https://pnpm.io/workspaces)

### When do migrations from many people need rules for order and review?

- When it matters: several people or teams add migrations to the same Supabase project.
- Signal: migrations from parallel branches collide, or one created early but merged late sorts before migrations production already ran.
- What separates the options: migrations apply in timestamp order, so one created before another but merged after it sorts before migrations production already ran, and `db push` has an `--include-all` flag for migrations missing from the remote history; whether CI is the only thing that pushes, since pushes from several machines conflict; declarative schema files in `supabase/schemas/` can be split by table or feature, with migrations generated from them, but data changes, buckets included, and objects you create inside `auth` or `storage`, such as functions and indexes, still need hand-written migrations; who reviews a change to a table more than one feature reads.
- Options to compare: hand-written migrations, declarative schema files split by feature, a branch database per pull request. Look for newer ones.
- Check: [Database migrations](https://supabase.com/docs/guides/deployment/database-migrations), [Declarative database schemas](https://supabase.com/docs/guides/local-development/declarative-database-schemas), [supabase db push](https://supabase.com/docs/reference/cli/supabase-db-push)

## Rules worth recording

### Every exposed table has row level security on

- When it matters: always, because the browser holds a key that can reach the database.
- Why: grants decide whether a role reaches a table, and row level security decides which rows. A table the API can reach without it is readable and writable by every role granted on it, and anyone with the publishable key can act as one of them. Views skip row level security by default, since they are usually created by the `postgres` user: set `security_invoker = true` on each view, or keep it out of exposed schemas.
- Check: [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security), [Securing your API](https://supabase.com/docs/guides/api/securing-your-api)

### Secret keys never reach the browser

- When it matters: always. A secret key bypasses every policy.
- Why: anything in a `VITE_` variable, or your framework's public prefix, is bundled into the code every visitor downloads. Secret keys live in Edge Function secrets or Vault, never in the repo or a migration.
- Check: [API keys](https://supabase.com/docs/guides/getting-started/api-keys), [Env variables](https://vite.dev/guide/env-and-mode), [Function secrets](https://supabase.com/docs/guides/functions/secrets)

### Private tables stay out of exposed schemas

- When it matters: the app keeps job runs, raw imports, audit logs or anything else only server code should touch.
- Why: a table in an exposed schema is reachable from the browser as soon as it's created or after one grant, depending on the project's default privileges. Server code reaches private tables through functions only it may execute.
- Check: [Securing your API](https://supabase.com/docs/guides/api/securing-your-api), [Using custom schemas](https://supabase.com/docs/guides/api/using-custom-schemas)

### Database functions run with the caller's rights

- When it matters: you write a Postgres function the API can call.
- Why: a `security definer` function runs with the privileges of the role that owns it and can return rows the caller isn't allowed to read. Where one can't be avoided, give it an empty `search_path`, keep it out of exposed schemas, and revoke execute from the `public` role, which holds it by default, and from every other role that doesn't need it.
- Check: [Database functions](https://supabase.com/docs/guides/database/functions), [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security), [`CREATE FUNCTION`](https://www.postgresql.org/docs/current/sql-createfunction.html)

### Policies never trust user-editable metadata

- When it matters: a policy checks a role, a plan or a team.
- Why: users can update their own `raw_user_meta_data`, so a policy that reads it lets them grant themselves access. Keep authorization data in app metadata or a table they can't write.
- Check: [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)

### Policies stay fast on big tables

- When it matters: any table under row level security that will grow.
- Why: a policy is a `where` clause on every query. Index each column it reads, and wrap auth functions as `(select auth.uid())` so they run once per statement, not once per row. Name the role with `to`, and repeat the policy's filter in the query; the performance advisor flags policies that call auth functions per row.
- Check: [RLS performance](https://supabase.com/docs/guides/database/postgres/row-level-security-performance), [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security), [Database advisors](https://supabase.com/docs/guides/observability/advisors)

### Server-only functions check their caller

- When it matters: an Edge Function runs a job, holds a secret key, or answers a scheduler or webhook.
- Why: its URL is public, and the platform's token check also accepts the project's publishable key, which every browser holds. Check a shared secret or the webhook's signature in code before doing anything.
- Check: [Securing Edge Functions](https://supabase.com/docs/guides/functions/auth), [Auth headers](https://supabase.com/docs/guides/functions/auth-headers)

### Data checks run in the database

- When it matters: a value has to stay valid whoever writes it: the browser, a job, or a bug in either.
- Why: the browser can call the Data API directly, so a check that lives only in React is a suggestion. Constraints, triggers and the database clock hold for every writer; a timestamp sent by a client can be anything.
- Check: [Constraints](https://www.postgresql.org/docs/current/ddl-constraints.html), [Current date and time](https://www.postgresql.org/docs/current/functions-datetime.html#FUNCTIONS-DATETIME-CURRENT)

### Every Data API read is bounded in rows and in time

- When it matters: the browser or server code reads through the Data API.
- Why: each request returns at most the project's max rows, so a read that expects every row comes back short as the table grows; when paging with `range()`, order the query, or pages can shift. A request that hangs never fails, so supabase-js never retries it: give it an abort signal. The client retries only failed reads, and many retries at once can exhaust the Data API's connection pool.
- Check: [Supabase CLI config](https://supabase.com/docs/guides/local-development/cli/config), [Update a project's PostgREST config](https://supabase.com/docs/reference/api/v1-update-postgrest-service-config), [range()](https://supabase.com/docs/reference/javascript/range), [Automatic retries in supabase-js](https://supabase.com/docs/guides/api/automatic-retries-in-supabase-js)

### Schema changes and grants are migrations

- When it matters: from the first table.
- Why: grants written in git beside each table mean no environment depends on the project's defaults. Changes made in the dashboard bypass the migration history and make later pushes fail.
- Check: [Database migrations](https://supabase.com/docs/guides/deployment/database-migrations), [Securing your API](https://supabase.com/docs/guides/api/securing-your-api)

### Server code never trusts `getSession()`

- When it matters: pages, routes or middleware run on a server with Supabase Auth.
- Why: `supabase.auth.getSession()` reads the session from the cookie without revalidating it, so its user can't be trusted. Server code checks the user with `getClaims()` or `getUser()` before acting on it.
- Check: [Creating a Supabase client for SSR](https://supabase.com/docs/guides/auth/server-side/creating-a-client)

### Every secured table has policy tests

- When it matters: any table under row level security.
- Why: a policy that filters a row out raises no error; the query matches zero rows. A test of an allowed write can then pass on a write that changed nothing, so each test checks that the write changed what it should. `supabase test db` runs the tests.
- Check: [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
