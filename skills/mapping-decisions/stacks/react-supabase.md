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
- Options to compare: no accounts, anonymous sign-ins, email magic link or one-time code, OAuth providers, passwords, a third-party auth provider. Look for newer ones.
- Check: [Auth](https://supabase.com/docs/guides/auth), [Anonymous sign-ins](https://supabase.com/docs/guides/auth/auth-anonymous), [Custom SMTP](https://supabase.com/docs/guides/auth/auth-smtp)

### Does the browser query the database?

- When it matters: before the first page reads data. Every access rule hangs on it.
- What separates the options: whether data differs per user or is the same for everyone; whether the database should carry peak read traffic; how much the browser can reach if a policy is wrong; whether the site must keep working when the backend is down or gone.
- Options to compare: supabase-js against the Data API under row level security; static files that server code publishes to Storage or the host's CDN; your own API in Edge Functions or a server. Look for newer ones.
- Check: [Data API](https://supabase.com/docs/guides/api), [Storage CDN](https://supabase.com/docs/guides/storage/cdn/fundamentals)

### Where does code that needs a secret run?

- When it matters: the app calls a paid API, sends email, or writes data a user shouldn't be able to write directly.
- What separates the options: whether the code runs next to the database, at the edge, or on a server you host; how it gets the secret and who can call it; whether it reaches the database through the Data API with a secret key, or through a Postgres connection that needs the database password.
- Options to compare: Supabase Edge Functions, Postgres functions, a server of your own. Look for newer ones.
- Check: [Edge Functions](https://supabase.com/docs/guides/functions), [Database functions](https://supabase.com/docs/guides/database/functions), [Vault](https://supabase.com/docs/guides/database/vault), [Connecting to Postgres](https://supabase.com/docs/guides/database/connecting-to-postgres)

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

### How does the client cache data?

- When it matters: more than one component reads the same data, or data changes while the page is open.
- What separates the options: caching and deduplicating requests; how a write updates what is on screen; refetching on a timer or when the tab regains focus; whether it works with server rendering and the router's loaders.
- Options to compare: TanStack Query, SWR, the router's loaders, the framework's own data loading. Look for newer ones.
- Check: [Fetching data with Effects](https://react.dev/reference/react/useEffect#fetching-data-with-effects), [TanStack Query](https://tanstack.com/query/latest/docs/framework/react/overview)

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
- What separates the options: whether the project may pause when idle; the traffic you expect at the busiest moment; how much data you can afford to lose, and whether a restore has been rehearsed, for example into a new project; for an app with an end date, whether it can be frozen as static files and the project deleted.
- Options to compare: your own scheduled exports, daily backups, point-in-time recovery. Look for newer ones.
- Check: [Backups](https://supabase.com/docs/guides/platform/backups), [Free project pausing](https://supabase.com/docs/guides/platform/free-project-pausing)

## Rules worth recording

### Every exposed table has row level security on

- When it matters: always, because the browser holds a key that can reach the database.
- Why: grants decide whether a role reaches a table, and row level security decides which rows. A table the API can reach without it is readable and writable by every role granted on it, and anyone with the publishable key can act as one of them.
- Check: [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security), [Securing your API](https://supabase.com/docs/guides/api/securing-your-api)

### Secret keys never reach the browser

- When it matters: always. A secret key bypasses every policy.
- Why: anything in a `VITE_` variable, or your framework's public prefix, is bundled into the code every visitor downloads. Secret keys live in Edge Function secrets or Vault, never in the repo or a migration.
- Check: [API keys](https://supabase.com/docs/guides/api/api-keys), [Env variables](https://vite.dev/guide/env-and-mode), [Function secrets](https://supabase.com/docs/guides/functions/secrets)

### Private tables stay out of exposed schemas

- When it matters: the app keeps job runs, raw imports, audit logs or anything else only server code should touch.
- Why: a table in an exposed schema is one grant away from the browser. Server code reaches private tables through functions only it may execute.
- Check: [Securing your API](https://supabase.com/docs/guides/api/securing-your-api), [Using custom schemas](https://supabase.com/docs/guides/api/using-custom-schemas)

### Database functions run with the caller's rights

- When it matters: you write a Postgres function the API can call.
- Why: a `security definer` function runs as the role that created it and can return rows the caller isn't allowed to read. Where one can't be avoided, give it an empty `search_path`, keep it out of exposed schemas, and revoke execute from every role that doesn't need it.
- Check: [Database functions](https://supabase.com/docs/guides/database/functions), [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)

### Policies never trust user-editable metadata

- When it matters: a policy checks a role, a plan or a team.
- Why: users can update their own `raw_user_meta_data`, so a policy that reads it lets them grant themselves access. Keep authorization data in app metadata or a table they can't write.
- Check: [Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)

### Server-only functions check their caller

- When it matters: an Edge Function runs a job, holds a secret key, or answers a scheduler or webhook.
- Why: its URL is public, and the platform's token check also accepts the project's publishable key, which every browser holds. Check a shared secret or the webhook's signature in code before doing anything.
- Check: [Securing Edge Functions](https://supabase.com/docs/guides/functions/auth), [Auth headers](https://supabase.com/docs/guides/functions/auth-headers)

### Data checks run in the database

- When it matters: a value has to stay valid whoever writes it: the browser, a job, or a bug in either.
- Why: the browser can call the Data API directly, so a check that lives only in React is a suggestion. Constraints, triggers and the database clock hold for every writer; a timestamp sent by a client can be anything.
- Check: [Constraints](https://www.postgresql.org/docs/current/ddl-constraints.html), [Current date and time](https://www.postgresql.org/docs/current/functions-datetime.html#FUNCTIONS-DATETIME-CURRENT)

### Schema changes and grants are migrations

- When it matters: from the first table.
- Why: grants written in git beside each table mean no environment depends on the project's defaults. Changes made in the dashboard bypass the migration history and make later pushes fail.
- Check: [Database migrations](https://supabase.com/docs/guides/deployment/database-migrations), [Securing your API](https://supabase.com/docs/guides/api/securing-your-api)
