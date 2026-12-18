# Rails

Use when: `Gemfile` lists `rails`.

## Choices

### Which database holds the data?

- When it matters: always. The job queue, the cache and Action Cable can all live in it, so the store choices below lean on this one.
- What separates the options: whether more than one server will write to it (SQLite is a file on one machine's disk); which features the app will lean on, such as JSON columns, full-text search or schemas; who runs, upgrades and backs it up.
- Pick: PostgreSQL. App servers on many machines write to it at once, and each migration runs in a transaction unless it opts out, so a failed one leaves nothing half-done; MySQL commits each schema change as it runs.
- Leave it when: the app runs on one server for its whole target. Then SQLite.
- Others: MySQL or MariaDB, SQLite. Look for newer ones.
- Check: [Configuring a database](https://guides.rubyonrails.org/configuring.html#configuring-a-database), [Appropriate uses for SQLite](https://www.sqlite.org/whentouse.html), [Migration transactions](https://guides.rubyonrails.org/active_record_migrations.html#transactions), [PostgreSQLAdapter](https://api.rubyonrails.org/classes/ActiveRecord/ConnectionAdapters/PostgreSQLAdapter.html), [Statements that cause an implicit commit](https://dev.mysql.com/doc/refman/en/implicit-commit.html)

### What type are primary keys?

- When it matters: before the first migration. Every reference takes the same type as the key it points to, so a change later reaches the whole schema. The pick is `scale.md`'s; this decision adds how Rails does it.
- What separates the options: Rails makes auto-incrementing integer keys unless the generator config says otherwise; Rails' UUID setup makes random keys with `gen_random_uuid()`, so a time-ordered default needs `uuidv7()` where the PostgreSQL version has it, or `SecureRandom.uuid_v7` where the Ruby version has it; UUID keys are larger than integers and slower to write and read; with UUID keys, each `t.references` needs `type: :uuid` to match; `first`, `last` and other ordered finders sort by the primary key unless `implicit_order_column` names another column, so set it to `created_at`.
- Pick: time-ordered UUID keys. Keys made on any server or database never clash, so data can be split or merged later without rekeying, and they sort by the millisecond they were made, so new rows land at the end of the index.
- Leave it when: the database splits rows into ranges by key, such as Spanner. Then random UUID keys.
- Others: integer keys, random UUID keys. Look for newer ones.
- Check: [Using UUIDs instead of IDs for primary keys](https://guides.rubyonrails.org/active_record_migrations.html#using-uuids-instead-of-ids-for-primary-keys), [implicit_order_column](https://api.rubyonrails.org/classes/ActiveRecord/ModelSchema.html#method-c-implicit_order_column), [UUID type](https://www.postgresql.org/docs/current/datatype-uuid.html), [UUID functions](https://www.postgresql.org/docs/current/functions-uuid.html), [uuid_v7 in Ruby](https://docs.ruby-lang.org/en/master/Random/Formatter.html)

### How are tenants kept apart?

- When it matters: several customers or organizations share one deploy and must never see each other's data.
- What separates the options: what a query that forgets the tenant returns (another tenant's rows, or nothing); how a new tenant gets its schema or database; how a migration runs across every tenant; how one tenant's data is exported, restored or deleted; Active Storage's tables have no tenant column, so its files rest on signed IDs, and with `require_tenant` its previews and variants need `without_tenant`.
- Pick: a tenant column on every table, scoped by acts_as_tenant. One schema holds every tenant, so a migration runs once, and with `require_tenant` set, a query through a tenant model made without a tenant raises; raw SQL and `unscoped` stay unchecked.
- Leave it when: a contract or law requires each tenant's data in a database of its own. Then a database per tenant.
- Others: a schema per tenant (ros-apartment), a database per tenant (horizontal sharding, activerecord-tenanted), row-level security in PostgreSQL. Look for newer ones.
- Check: [Horizontal sharding](https://guides.rubyonrails.org/active_record_multiple_databases.html#horizontal-sharding), [acts_as_tenant](https://github.com/ErwinM/acts_as_tenant), [Row security policies](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)

### Does Rails render the pages, serve an API, or both?

- When it matters: before the first controller.
- What separates the options: whether pages are built on the server or in the browser; whether clients sign in with a cookie, which brings CSRF protection, or with a token; how many codebases and deploys the team keeps.
- Pick: server-rendered HTML with Hotwire. The server builds every page from Rails views and Turbo swaps in the changes without a full reload, so screens need no client-side rendering and no JSON API to keep in step.
- Leave it when: the screens are built in a separate client, such as a Flutter or React app. Then an API-only app.
- Others: an API-only app with a separate front end, Hotwire Native, Inertia, HTML and a JSON API from one app. Look for newer ones.
- Check: [Using Rails for API-only applications](https://guides.rubyonrails.org/api_app.html), [Working with JavaScript in Rails](https://guides.rubyonrails.org/working_with_javascript_in_rails.html), [Turbo handbook](https://turbo.hotwired.dev/handbook/introduction), [Hotwire Native](https://native.hotwired.dev/)

### Where does it run?

- When it matters: before the first deploy. It decides whether a second store is one more thing to run, and who answers for the server.
- What separates the options: who patches the server and runs the database and its backups; whether the disk survives a deploy, which files on local disk need; an app on SQLite runs one instance with a disk that survives deploys, which some platform services offer, such as Render's disks and Fly's volumes, each attached to one instance, and a Render service with a disk gives up zero-downtime deploys; how long a deploy lets a running job finish before it stops the worker; how secrets reach the app.
- Pick: a platform service with its managed PostgreSQL. It runs the servers, the database and its continuous backups, and since files, jobs, cache and cable all live outside the app servers, it can run as many servers as the load needs.
- Leave it when: the team already runs apps in a cloud provider's account, with its networking, permissions and databases. Then that provider's container service.
- Others: Kamal on servers you rent, a cloud provider's container service. Look for newer ones.
- Check: [Deploying to production](https://guides.rubyonrails.org/getting_started.html#deploying-to-production), [Heroku Postgres continuous protection](https://devcenter.heroku.com/articles/heroku-postgres-data-safety-and-continuous-protection), [Render PostgreSQL backups](https://render.com/docs/postgresql-backups), [Render scaling](https://render.com/docs/scaling), [Heroku autoscaling](https://devcenter.heroku.com/articles/autoscaling), [Cloud Run instance autoscaling](https://docs.cloud.google.com/run/docs/about-instance-autoscaling), [Kamal configuration](https://kamal-deploy.org/docs/configuration/overview/), [Kamal servers](https://kamal-deploy.org/docs/configuration/servers/), [Render persistent disks](https://render.com/docs/disks), [Fly Volumes overview](https://docs.fly.io/volumes/overview)

### Where do background jobs run?

- When it matters: the app sends email, calls slow services, or does work a request shouldn't wait for.
- What separates the options: whether jobs wait in a database or in a second kind of store; how a failed job is retried and seen; how workers claim a job: GoodJob, also on PostgreSQL, claims with session advisory locks and LISTEN by default, and its `skiplocked` mode with LISTEN and its lock heartbeat off works behind a transaction-mode pooler; Solid Queue's `limits_concurrency` with a tenant key caps how many of a tenant's jobs run at once, scale.md's limit on work in flight, and holds the rest blocked until one finishes or the limit's duration runs out.
- Pick: Solid Queue. Jobs wait in tables in a database of their own, which workers claim with `FOR UPDATE SKIP LOCKED` on PostgreSQL, so there is no second kind of store to run.
- Leave it when: the team already runs Sidekiq with Redis in production. Then Sidekiq.
- Others: Sidekiq, GoodJob. Look for newer ones.
- Check: [Active Job basics](https://guides.rubyonrails.org/active_job_basics.html), [Solid Queue](https://github.com/rails/solid_queue), [Row-level locks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS), [GoodJob](https://github.com/bensheldon/good_job), [Sidekiq](https://github.com/sidekiq/sidekiq), [PgBouncer features](https://www.pgbouncer.org/features.html)

### What backs the cache?

- When it matters: the app caches fragments or queries, or uses `rate_limit`, which counts in the cache store unless given another, where the Rails version has it.
- What separates the options: whether every process and server shares one cache; whether entries live in a database on disk or in memory; whether a second service has to run. A cache that stores nothing, or one per process, weakens rate limits. Rails expires an entry when its record's cache version moves, such as through `touch`, and writes over it, rather than deleting it on a write as scale.md does.
- Pick: Solid Cache. Entries live in a database table on disk, so one cache that every server shares holds far more than memory would, with no second service to run.
- Leave it when: the team already runs a Redis set up as a cache in production. Then Redis.
- Others: Redis, Memcached, a memory store in each process. Look for newer ones.
- Check: [Caching with Rails](https://guides.rubyonrails.org/caching_with_rails.html), [Redis cache store](https://guides.rubyonrails.org/caching_with_rails.html#activesupport-cache-rediscachestore), [rate_limit](https://api.rubyonrails.org/classes/ActionController/RateLimiting/ClassMethods.html), [Solid Cache](https://github.com/rails/solid_cache)

### What carries Action Cable?

- When it matters: the app pushes live updates, such as Turbo Stream broadcasts, chat or a live board.
- What separates the options: whether messages pass through the app's database or through a second store; how large one message may be; how many open sockets the Ruby processes must hold; whether pages could refresh on a timer instead.
- Pick: Solid Cable. Messages sit in a table that each server polls, so there is no second store, no NOTIFY size cap, and no LISTEN, which a transaction-mode pooler breaks.
- Leave it when: the target holds a socket open for every signed-in visitor. Then AnyCable.
- Others: the Redis adapter, the PostgreSQL adapter, AnyCable. Look for newer ones.
- Check: [Action Cable subscription adapter](https://guides.rubyonrails.org/action_cable_overview.html#subscription-adapter), [Solid Cable](https://github.com/rails/solid_cable), [PgBouncer features](https://www.pgbouncer.org/features.html), [AnyCable for Rails](https://docs.anycable.io/rails/getting_started), [AnyCable architecture](https://docs.anycable.io/architecture)

### How do people sign in?

- When it matters: the app has accounts.
- What separates the options: how much of the code you own and can read; what comes included, such as password reset, email confirmation, lockout, two-factor and sign-in through another provider; what each token is bound to, and whether it is stored.
- Pick: Rodauth. Two-factor, passkeys, lockout, account verification and signing out every session are features it turns on, each with a JSON API, not code the app writes and secures itself.
- Leave it when: people sign in with one account they also use for the company's other apps. Then an outside identity provider.
- Others: the Rails authentication generator (where the Rails version has it), Devise, an outside identity provider. Look for newer ones.
- Check: [Securing Rails applications: authentication](https://guides.rubyonrails.org/security.html#authentication), [Devise](https://github.com/heartcombo/devise), [rodauth-rails](https://github.com/janko/rodauth-rails), [Why Rodauth](https://rodauth.jeremyevans.net/why.html)

### How does an API client stay signed in?

- When it matters: a mobile app or a front end on another site calls the API.
- What separates the options: whether a password change ends every session without a denylist; whether one device can be signed out on its own; whether the server stores a row per token; whether other apps act for a user; that a deleted session row stops nothing unless the app calls `check_active_session` on each request.
- Pick: a row per device through Rodauth's `active_sessions`, checked on every request with `check_active_session`, with `jwt` and `jwt_refresh` for clients that can't hold a cookie. Signing out one device deletes its row and signing out everywhere deletes them all, so their tokens stop at once, with no denylist and no second session store.
- Leave it when: other companies' apps act for your users. Then OAuth with Doorkeeper.
- Others: a token table of the app's own, signed tokens from `generates_token_for` (where the Rails version has it), OAuth with Doorkeeper. Look for newer ones.
- Check: [generates_token_for](https://api.rubyonrails.org/classes/ActiveRecord/TokenFor/ClassMethods.html), [Doorkeeper](https://github.com/doorkeeper-gem/doorkeeper), [Token authentication](https://api.rubyonrails.org/classes/ActionController/HttpAuthentication/Token.html), [Rodauth active sessions](https://rodauth.jeremyevans.net/rdoc/files/doc/active_sessions_rdoc.html), [Rodauth JWT refresh](https://rodauth.jeremyevans.net/rdoc/files/doc/jwt_refresh_rdoc.html)

### How are permissions checked?

- When it matters: users have roles, or records belong to someone.
- What separates the options: where the rules live (a policy class per model, one ability file, or the controllers); whether an action that skips its check fails a test or a request; whether list queries are scoped by the same rules.
- Pick: Action Policy. A policy's contexts, such as the user and the account, are required and raise when missing, and a rule's result is kept on its policy, so a page that checks one record many times runs the rule once.
- Leave it when: the only rule is that people see and change their own records. Then checks written by hand in base controllers.
- Others: Pundit, CanCanCan, checks written by hand in base controllers. Look for newer ones.
- Check: [Pundit](https://github.com/varvet/pundit), [Action Policy](https://actionpolicy.evilmartians.io/), [CanCanCan](https://github.com/coorasse/cancancan), [Authorization context](https://actionpolicy.evilmartians.io/guide/authorization_context), [Action Policy caching](https://actionpolicy.evilmartians.io/guide/caching)

### How does JavaScript reach the browser?

- When it matters: only when Rails renders the pages.
- What separates the options: whether development and deploys need a Node build step; whether the app needs npm packages that must be bundled, TypeScript or JSX; which browsers must work.
- Pick: import maps. The browser loads each module from the app as written, so neither development nor a deploy needs Node or a bundler.
- Leave it when: the code or a package needs a build step: TypeScript, JSX, packages that import CSS or need loaders. Then jsbundling-rails.
- Others: jsbundling-rails, Vite Ruby. Look for newer ones.
- Check: [Choosing between import maps and a bundler](https://guides.rubyonrails.org/working_with_javascript_in_rails.html#choosing-between-import-maps-and-a-javascript-bundler), [The asset pipeline](https://guides.rubyonrails.org/asset_pipeline.html)

### How are screens built from shared parts?

- When it matters: only when Rails renders the pages. New screens copy whatever the first ones were built from, so moving later means rewriting each shared part.
- What separates the options: a partial's inputs are implicit unless it declares strict locals, where the Rails version has them, which raise on a missing or unknown local; a component is a Ruby class that names its inputs in its initializer and is tested by rendering it on its own; whether markup lives in ERB templates or in Ruby methods; whether each shared part has a preview of its states.
- Pick: ViewComponent, rendering the component set app-size.md picks. Each shared part's logic lives in its own Ruby class, not spread across helpers, and its initializer names what it needs.
- Leave it when: shared parts are markup with no logic of their own. Then partials, with strict locals.
- Others: partials, partials with strict locals, Phlex. Look for newer ones.
- Check: [Strict locals](https://guides.rubyonrails.org/action_view_overview.html#strict-locals), [Testing view partials](https://guides.rubyonrails.org/testing.html#testing-view-partials), [ViewComponent](https://viewcomponent.org/), [Testing ViewComponents](https://viewcomponent.org/guide/testing.html), [Testing Phlex components](https://www.phlex.fun/components/testing)

### Where do uploaded files live?

- When it matters: users or staff upload files.
- What separates the options: whether files survive a deploy and every server can read them; whether browsers upload straight to storage, and who may; whether files must stay private, since Active Storage's own routes are public unless you change them; whether backups include the files.
- Pick: Active Storage with a cloud object store. Files live outside the app servers, so every server reads the same files and a deploy loses none, and browsers upload straight to the store.
- Leave it when: uploads must resume where they stopped after a dropped connection. Then Shrine.
- Others: Active Storage on the server's disk, Shrine, CarrierWave. Look for newer ones.
- Check: [Active Storage overview](https://guides.rubyonrails.org/active_storage_overview.html), [Authenticated controllers](https://guides.rubyonrails.org/active_storage_overview.html#authenticated-controllers), [Direct uploads](https://guides.rubyonrails.org/active_storage_overview.html#direct-uploads), [Shrine](https://github.com/shrinerb/shrine)

## Later, on a signal

### When do servers run more Puma processes or threads?

- When it matters: Puma serves the app.
- Signal: the CPU stays busy while requests wait for a thread, and the database has room.
- What separates the options: a process runs Ruby code on one thread at a time, so more threads help only while requests wait on the database or other services, and they raise throughput at the cost of latency; more processes use more cores and more memory; every thread that queries takes a database connection; requests that wait while the CPU sits idle mean threads blocked on I/O or fewer processes than cores, which more processes fix, not more servers.
- Pick: one process per core, on servers with more cores before more servers. Processes run Ruby in parallel across cores, and fewer servers with more processes each use less memory per core.
- Others: more threads per process, more servers of the same size. Look for newer ones.
- Check: [Tuning performance for deployment](https://guides.rubyonrails.org/tuning_performance_for_deployment.html), [Ruby's concurrency and parallelism](https://guides.rubyonrails.org/tuning_performance_for_deployment.html#understanding-ruby-s-concurrency-and-parallelism), [Puma](https://guides.rubyonrails.org/tuning_performance_for_deployment.html#puma), [Database pooling](https://guides.rubyonrails.org/configuring.html#database-pooling)

### When does the app need a connection pooler?

- When it matters: several servers, or web and job processes, share one database.
- Signal: the database refuses new connections after servers are added.
- What separates the options: each process keeps its own pool for each database, and the pool must cover every thread that queries, whether web, job or async query threads, so connections grow with every process and server; transaction mode passes no session state: no SET, LISTEN, session advisory locks or SQL PREPARE, so a statement timeout goes on the database role, not in a SET from the app; Active Record's prepared statements need the pooler's prepared-statement tracking on, or `prepared_statements: false`; `advisory_locks: false` is required on connections through the pooler, so migrations that run through it need another way to run one at a time.
- Pick: a shared PgBouncer in transaction mode, run as more than one instance. A database connection serves a client only for one transaction, so every process on every server shares a small set of connections.
- Others: fewer threads or processes, a database that accepts more connections. Look for newer ones.
- Check: [Database pooling](https://guides.rubyonrails.org/configuring.html#database-pooling), [global_executor_concurrency](https://guides.rubyonrails.org/configuring.html#config-active-record-global-executor-concurrency), [Configuring a PostgreSQL database](https://guides.rubyonrails.org/configuring.html#configuring-a-postgresql-database), [PgBouncer features](https://www.pgbouncer.org/features.html), [pool_mode](https://www.pgbouncer.org/config.html#pool_mode), [max_prepared_statements](https://www.pgbouncer.org/config.html#max_prepared_statements)

### When do Solid Queue, Solid Cache and Solid Cable move to a server of their own?

- When it matters: their databases share the app database's server.
- Signal: job polling, cache writes or cable polling show among the busiest queries on the app database's server, or hold connections that requests wait for.
- What separates the options: Solid Queue and Solid Cable poll their tables all the time; Solid Cache on the app's connection takes part in any transaction around it; each points at its database through `connects_to`, so moving one later means moving its tables and any jobs still waiting.
- Pick: a database server of their own. Polling and cache writes then spend that server's CPU, disk and connections instead of the ones the app's requests wait for.
- Others: databases of their own on the app database's server. Look for newer ones.
- Check: [Solid Queue: single database configuration](https://github.com/rails/solid_queue#single-database-configuration), [Solid Cache](https://github.com/rails/solid_cache), [Solid Cable](https://github.com/rails/solid_cable)

### When do jobs move off the database?

- When it matters: jobs run on Solid Queue.
- Signal: queue writes are among the busiest on the queue's own database server.
- What separates the options: whether jobs wait in database tables that workers poll, or in Redis; who runs, backs up and watches Redis; Sidekiq's Redis must keep every key, so it can't also serve as the cache, which needs a Redis that evicts.
- Pick: Sidekiq. Jobs wait in Redis, so enqueuing and running them no longer writes to a database.
- Others: a larger server for the queue's database. Look for newer ones.
- Check: [Sidekiq](https://github.com/sidekiq/sidekiq), [Using Redis with Sidekiq](https://github.com/sidekiq/sidekiq/wiki/Using-Redis), [Solid Queue](https://github.com/rails/solid_queue)

### When do reads move to read copies of the database?

- When it matters: most traffic reads, and the target is more than one database can serve.
- Signal: reads at the busiest hour push write times past the target.
- What separates the options: Rails' automatic switching picks the copy by HTTP verb, unless the same visitor wrote within a delay you set, and other visitors can still read older data in that window; `connected_to` picks the role for a block, and `prevent_writes` blocks queries that look like writes; Rails doesn't spread reads across several copies, so that work sits outside it.
- Pick: choosing the role in code. A read moves to a copy, inside `connected_to(role: :reading)`, only once its screen is known to tolerate older data, so a screen that must be fresh never reads a copy.
- Others: the primary for everything, Rails' automatic role switching, spreading reads across copies outside Rails. Look for newer ones.
- Check: [Activating automatic role switching](https://guides.rubyonrails.org/active_record_multiple_databases.html#activating-automatic-role-switching), [Using manual connection switching](https://guides.rubyonrails.org/active_record_multiple_databases.html#using-manual-connection-switching), [Load balancing replicas](https://guides.rubyonrails.org/active_record_multiple_databases.html#load-balancing-replicas)

### When do counter caches and `touch` stop writing to busy parent rows?

- When it matters: models use `counter_cache` or `touch: true`, and many records share one parent, such as a busy account.
- Signal: writes wait on locks for the same parent rows, and those waits show among the slowest writes.
- What separates the options: creating or destroying a child updates the parent's count, and `touch` updates the parent on every child save or destroy; the database holds that row's lock until the writing transaction ends, so writers to one parent wait in line; whether a count must be exact at once; `touch` is also what expires the parent's cached fragments when a child changes, so dropping it needs another key for them; a relation's `cache_version` is its row count and newest `updated_at`, so it moves on adds, edits and deletes, and each check of a fragment keyed on it costs one count query over the children.
- Pick: counting with a query and caching the result, and keying the parent's fragments on the children relation's `cache_version` in place of `touch`. Child writes stop updating the parent row, so they no longer wait in line for its lock.
- Others: `counter_cache` and `touch` as they are, updating counts in a background job. Look for newer ones.
- Check: [Counter cache](https://guides.rubyonrails.org/association_basics.html#counter-cache), [touch](https://guides.rubyonrails.org/association_basics.html#touch), [Row-level locks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS), [Low-level caching](https://guides.rubyonrails.org/caching_with_rails.html#low-level-caching), [Russian doll caching](https://guides.rubyonrails.org/caching_with_rails.html#russian-doll-caching), [cache_version](https://api.rubyonrails.org/classes/ActiveRecord/Relation.html#method-i-cache_version)

### When do uploaded files go through a CDN?

- When it matters: Active Storage serves files that need no check per request, to many visitors or far from the storage service. Rails' CDN covers these files only, on a host of its own, where scale.md puts one in front of the whole site; both cache only public files.
- Signal: file downloads slow pages past the target, or take app server time that requests need.
- What separates the options: redirect mode sends each visitor through the app to a storage URL that expires; proxy mode streams each file through the app servers and marks the response for a CDN to cache, behind a route that points at the CDN's host; a public service makes files publicly readable instead of using signed URLs; a file the CDN keeps goes to anyone with its URL, so files that need a check stay behind an authenticated controller and off the CDN.
- Pick: proxy mode behind a CDN. The CDN keeps each file after its first request, so repeat downloads reach neither the app servers nor the storage service.
- Others: redirect mode, a public storage service. Look for newer ones.
- Check: [Serving files](https://guides.rubyonrails.org/active_storage_overview.html#serving-files), [Putting a CDN in front of Active Storage](https://guides.rubyonrails.org/active_storage_overview.html#putting-a-cdn-in-front-of-active-storage), [Public access](https://guides.rubyonrails.org/active_storage_overview.html#public-access), [Authenticated controllers](https://guides.rubyonrails.org/active_storage_overview.html#authenticated-controllers)

### When do feature packs load as engines?

- When it matters: many people change one Rails app. Packwerk's privacy check waits for packs: a feature spread across layer folders is several packages, so its own layers would cross its privacy boundary.
- Signal: features use each other's internals, two features need models of the same name, or one feature's changes keep touching its packages in several layer folders.
- What separates the options: the autoloader makes each folder a namespace, but nothing stops one namespace using another's classes; a module doesn't change a model's table name, so same-named models in two features point at one table unless given a prefix; an engine with `isolate_namespace` gets its own namespace and a prefix on its tables, and loads from a path in the app's Gemfile; Packwerk sees only static constant references the autoloader can resolve, so method calls and objects passed around go unchecked; it checks declared dependencies, which must not form a cycle, and privacy checks come from extension gems; existing violations go in a todo file per package to be worked off, and strict mode stops new ones.
- Pick: packs loaded as engines with `isolate_namespace` in the app's repository, each checked by Packwerk and its privacy checker. Each feature's code sits in one folder, so the privacy checker keeps its internals private, and its tables carry its prefix.
- Others: namespace folders inside the layer folders, each a package, packs loaded by packs-rails, packs checked by Packwerk alone. Look for newer ones.
- Check: [Project structure](https://guides.rubyonrails.org/autoloading_and_reloading_constants.html#project-structure), [table_name](https://api.rubyonrails.org/classes/ActiveRecord/ModelSchema/ClassMethods.html#method-i-table_name), [Packwerk](https://github.com/Shopify/packwerk), [Packwerk usage](https://github.com/Shopify/packwerk/blob/main/USAGE.md), [packs-rails](https://github.com/rubyatscale/packs-rails), [packwerk-extensions](https://github.com/rubyatscale/packwerk-extensions), [Getting started with engines](https://guides.rubyonrails.org/engines.html)

## Rules worth recording

### Admin access fails closed

- When it matters: the app has an admin area or roles.
- Why: a missing check should refuse, not allow. Call `verify_authorized` in the base controller, so an action that never calls `authorize!` raises; it runs after the action, so a write has already happened, and tests are where it catches the gap. A policy whose `manage?` allows also allows every rule it doesn't define, so keep `manage?` denying, or set `default_rule nil` so unknown rules raise.
- Check: [Action Policy in Rails](https://actionpolicy.evilmartians.io/guide/rails), [Aliases and the default rule](https://actionpolicy.evilmartians.io/guide/aliases), [Permitted lists versus restricted lists](https://guides.rubyonrails.org/security.html#permitted-lists-versus-restricted-lists)

### Side effects wait for the commit

- When it matters: saving a record sends mail, enqueues a job, broadcasts, or takes a payment.
- Why: a record that rolls back must leave nothing outside the database: no email, no job, no charge without its order. Solid Queue sits in a database of its own, so a job enqueued inside a transaction doesn't roll back with it. Work that must happen is written to a table in the same transaction as the data, and a recurring job sends it. Work that can be lost in a crash may use `after_commit`, or `enqueue_after_transaction_commit` where the Rails version has it. Jobs are safe to run twice, since a sender that crashes after sending sends again. A charge can't join the database transaction, so the app needs a way to find a charge whose order failed, and settle it.
- Check: [Transaction callbacks](https://guides.rubyonrails.org/active_record_callbacks.html#transaction-callbacks), [Transactional integrity on jobs](https://guides.rubyonrails.org/active_job_basics.html#transactional-integrity-on-jobs), [Solid Queue: jobs and transactional integrity](https://github.com/rails/solid_queue#jobs-and-transactional-integrity), [Solid Queue: recurring tasks](https://github.com/rails/solid_queue#recurring-tasks), [Transactional outbox pattern](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

### A password change ends every session and reset link

- When it matters: people sign in with a password.
- Why: a token that embeds part of the password's salt or digest stops verifying once the password changes, so such tokens need no denylist. Test it: a bound value that never changes revokes nothing. Turn on Rodauth's `active_sessions` and call `check_active_session` on each request: a password change or reset then deletes every other session's row, and each of those sessions stops at its next request. Without that call, a deleted row stops nothing. Rodauth also drops any open reset link, and the remember key with `remember` on.
- Check: [generates_token_for](https://api.rubyonrails.org/classes/ActiveRecord/TokenFor/ClassMethods.html), [Rodauth active sessions](https://rodauth.jeremyevans.net/rdoc/files/doc/active_sessions_rdoc.html), [Rodauth active_sessions source](https://github.com/jeremyevans/rodauth/blob/master/lib/rodauth/features/active_sessions.rb), [Rodauth change_password](https://github.com/jeremyevans/rodauth/blob/master/lib/rodauth/features/change_password.rb), [Rodauth reset_password](https://github.com/jeremyevans/rodauth/blob/master/lib/rodauth/features/reset_password.rb), [Rodauth remember](https://github.com/jeremyevans/rodauth/blob/master/lib/rodauth/features/remember.rb)

### Opening a link changes nothing

- When it matters: the app emails links that reset a password, confirm an address or unsubscribe.
- Why: mail scanners and link previews open every link in an email, so the GET only shows a form and the POST acts; Rodauth's reset, verify and unlock links work this way. Its reset and unlock request forms answer an unknown address with an error and a known one with a notice, so they list accounts: make the no-match path redirect with the same notice as a match.
- Check: [Use GET and POST appropriately](https://guides.rubyonrails.org/security.html#use-get-and-post-appropriately), [Brute-forcing accounts](https://guides.rubyonrails.org/security.html#brute-forcing-accounts), [Rodauth reset_password](https://github.com/jeremyevans/rodauth/blob/master/lib/rodauth/features/reset_password.rb), [Rodauth verify_account](https://github.com/jeremyevans/rodauth/blob/master/lib/rodauth/features/verify_account.rb), [Rodauth lockout](https://github.com/jeremyevans/rodauth/blob/master/lib/rodauth/features/lockout.rb)

### Action Cable authenticates each connection and checks the subscriber

- When it matters: the app uses Action Cable or Turbo Stream broadcasts.
- Why: Action Cable accepts pages on its own host without listing them, so its list has to name every other origin whose pages connect. It refuses a socket whose Origin is missing or unlisted, so a native client has to send a listed Origin. Only a browser stops a script from setting the Origin; a native client sends whatever Origin it likes, so an allowed Origin proves nothing about who connects. The connection authenticates in `connect`, and calls `reject_unauthorized_connection` when it finds no verified user. A signed stream name proves the name was issued, not who holds it, and Turbo's own channel checks only the signature, so a private stream passes `channel:` to `turbo_stream_from` with a channel that checks the connection's user.
- Check: [Allowed request origins](https://guides.rubyonrails.org/action_cable_overview.html#allowed-request-origins), [Connection setup](https://guides.rubyonrails.org/action_cable_overview.html#connection-setup), [Forbidden request header](https://developer.mozilla.org/en-US/docs/Glossary/Forbidden_request_header), [Action Cable origin check](https://github.com/rails/rails/blob/main/actioncable/lib/action_cable/server/base.rb), [Turbo::StreamsChannel](https://github.com/hotwired/turbo-rails/blob/main/app/channels/turbo/streams_channel.rb)

### Conditional GET sees deletes

- When it matters: a list, or a page built from many rows, answers Not Modified through `fresh_when` or `stale?`.
- Why: the newest `updated_at` alone does not move when a row is deleted, so clients keep showing it. Pass the relation, whose cache version counts its rows, or add its row count to the newest `updated_at`.
- Check: [Conditional GETs](https://guides.rubyonrails.org/caching_with_rails.html#conditional-gets), [cache_version](https://api.rubyonrails.org/classes/ActiveRecord/Relation.html#method-i-cache_version)

### Errors from jobs reach the error reporter

- When it matters: the app runs background jobs.
- Why: an error that lands only in a container log is never seen. Rails reports errors from requests and jobs through `Rails.error`, so confirm the reporter subscribes there and raise one test error from a job.
- Check: [Error reporting in Rails applications](https://guides.rubyonrails.org/error_reporting.html)

### Live services answer only to production

- When it matters: the app charges cards, sends email or texts, or calls any outside service with real effects.
- Why: a staging deploy that runs as production reaches live services, so key the guard on the live endpoint or give staging its own environment.
- Check: [Creating Rails environments](https://guides.rubyonrails.org/configuring.html#creating-rails-environments)

### Queries in a loop fail in tests

- When it matters: pages, serializers or jobs walk associations across many records.
- Why: an association loaded lazily inside a loop runs a query per record, and the count grows with the data. `strict_loading` raises on lazy loads, for the whole app with `strict_loading_by_default` or per query, record or association; `strict_loading!` with `mode: :n_plus_one_only` raises only on loads that would repeat per record. Raise in tests, and set `action_on_strict_loading_violation` to `:log` in production.
- Check: [Strict loading](https://guides.rubyonrails.org/active_record_querying.html#strict-loading), [action_on_strict_loading_violation](https://guides.rubyonrails.org/configuring.html#config-active-record-action-on-strict-loading-violation)

### Indexes on busy tables don't block writes

- When it matters: the app runs PostgreSQL and a migration adds an index to a table that takes writes while it runs.
- Why: a plain index build blocks inserts, updates and deletes until it finishes. `add_index` with `algorithm: :concurrently` doesn't, but it can't run inside a transaction, so that migration calls `disable_ddl_transaction!`. A failed concurrent build leaves an invalid index that still slows writes: drop it and build it again.
- Check: [add_index](https://api.rubyonrails.org/classes/ActiveRecord/ConnectionAdapters/SchemaStatements.html#method-i-add_index), [Migration transactions](https://guides.rubyonrails.org/active_record_migrations.html#transactions), [Building indexes concurrently](https://www.postgresql.org/docs/current/sql-createindex.html#SQL-CREATEINDEX-CONCURRENTLY)

### A column is ignored before it is dropped

- When it matters: a migration drops a column while the app runs.
- Why: running processes cache each table's columns, so code still running when the column goes can raise errors. Add the column to `ignored_columns` and deploy, then drop it in a later deploy.
- Check: [ignored_columns](https://api.rubyonrails.org/classes/ActiveRecord/ModelSchema/ClassMethods.html#method-i-ignored_columns-3D)

### Features reach each other only through declared dependencies

- When it matters: from the first code that features share.
- Why: this is Rails' form of app-size.md's dependency check. A `package.yml` with `enforce_dependencies: strict` on each feature's namespace folders makes them packages, and `bin/packwerk check` in CI fails on a reference to another feature that its package doesn't declare. Packwerk resolves constants through the autoloader, so it sees a reference that no import names. Features start as namespaces inside the layer folders, such as `app/models/billing`, over shared models: each folder directly under `app` is an autoload root, so a feature folder there names no namespace. It holds declared dependencies only: a declared feature's internals stay reachable until its pack gets a privacy check, under When do feature packs load as engines?
- Check: [Packwerk usage](https://github.com/Shopify/packwerk/blob/main/USAGE.md), [Project structure](https://guides.rubyonrails.org/autoloading_and_reloading_constants.html#project-structure), [config.autoload_paths](https://guides.rubyonrails.org/autoloading_and_reloading_constants.html#config-autoload-paths)
