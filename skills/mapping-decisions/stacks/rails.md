# Rails

Use when: `Gemfile` lists `rails`.

## Choices

### Which database holds the data?

- When it matters: always. The job queue, the cache and Action Cable can all live in it, so the store choices below lean on this one.
- What separates the options: whether more than one server will write to it (SQLite is a file on one machine's disk); which features the app will lean on, such as JSON columns, full-text search or schemas; who runs, upgrades and backs it up.
- Options to compare: PostgreSQL, MySQL or MariaDB, SQLite. Look for newer ones.
- Check: [Configuring a database](https://guides.rubyonrails.org/configuring.html#configuring-a-database), [Appropriate uses for SQLite](https://www.sqlite.org/whentouse.html)

### What type are primary keys?

- When it matters: before the first migration. Every reference takes the same type as the key it points to, so a change later reaches the whole schema.
- What separates the options: Rails makes auto-incrementing integer keys unless the generator config says otherwise; with UUID keys, each `t.references` needs `type: :uuid` to match; `first`, `last` and other ordered finders sort by the primary key unless `implicit_order_column` names another column, and random UUIDs don't follow insert order.
- Options to compare: integer keys, random UUID keys, time-ordered UUID keys. Look for newer ones.
- Check: [Using UUIDs instead of IDs for primary keys](https://guides.rubyonrails.org/active_record_migrations.html#using-uuids-instead-of-ids-for-primary-keys), [implicit_order_column](https://api.rubyonrails.org/classes/ActiveRecord/ModelSchema.html#method-c-implicit_order_column)

### How are tenants kept apart?

- When it matters: several customers or organizations share one deploy and must never see each other's data.
- What separates the options: what a query that forgets the tenant returns (another tenant's rows, or nothing); how a new tenant gets its schema or database; how a migration runs across every tenant; how one tenant's data is exported, restored or deleted.
- Options to compare: a tenant column on every table (acts_as_tenant), a schema per tenant (ros-apartment), a database per tenant (horizontal sharding, activerecord-tenanted). Look for newer ones.
- Check: [Horizontal sharding](https://guides.rubyonrails.org/active_record_multiple_databases.html#horizontal-sharding), [acts_as_tenant](https://github.com/ErwinM/acts_as_tenant)

### Does Rails render the pages, serve an API, or both?

- When it matters: before the first controller. A mobile app or a front end built elsewhere needs an API either way.
- What separates the options: whether pages are built on the server or in the browser; whether clients sign in with a cookie, which brings CSRF protection, or with a token; how many codebases and deploys the team keeps.
- Options to compare: server-rendered HTML with Hotwire, an API-only app with a separate front end, Inertia, HTML and a JSON API from one app. Look for newer ones.
- Check: [Using Rails for API-only applications](https://guides.rubyonrails.org/api_app.html), [Working with JavaScript in Rails](https://guides.rubyonrails.org/working_with_javascript_in_rails.html)

### Where does it run?

- When it matters: before the first deploy. It decides whether a second store is one more thing to run, and who answers for the server.
- What separates the options: who patches the server and runs the database and its backups; whether the disk survives a deploy, which SQLite and files on local disk need; how long a deploy lets a running job finish before it stops the worker; how secrets reach the app.
- Options to compare: Kamal on servers you rent, a platform service such as Heroku or Render, a cloud provider's container service. Look for newer ones.
- Check: [Deploying to production](https://guides.rubyonrails.org/getting_started.html#deploying-to-production), [Kamal configuration](https://kamal-deploy.org/docs/configuration/overview/)

### Where do background jobs run?

- When it matters: the app sends email, calls slow services, or does work a request shouldn't wait for.
- What separates the options: whether jobs wait in the database the app already runs or in a second store; how a failed job is retried and seen.
- Options to compare: Solid Queue, Sidekiq, GoodJob. Look for newer ones.
- Check: [Active Job basics](https://guides.rubyonrails.org/active_job_basics.html)

### What backs the cache?

- When it matters: the app caches fragments or queries, or uses `rate_limit`, which counts in the cache store unless given another.
- What separates the options: whether every process and server shares one cache; whether entries live in a database on disk or in memory; whether a second service has to run. A cache that stores nothing, or one per process, weakens rate limits.
- Options to compare: Solid Cache, Redis, Memcached, a memory store in each process. Look for newer ones.
- Check: [Caching with Rails](https://guides.rubyonrails.org/caching_with_rails.html), [rate_limit](https://api.rubyonrails.org/classes/ActionController/RateLimiting/ClassMethods.html)

### What carries Action Cable?

- When it matters: the app pushes live updates, such as Turbo Stream broadcasts, chat or a live board.
- What separates the options: whether messages pass through the app's database or through a second store; how large one message may be; how many open sockets the Ruby processes must hold; whether pages could refresh on a timer instead.
- Options to compare: Solid Cable, the Redis adapter, the PostgreSQL adapter, AnyCable. Look for newer ones.
- Check: [Action Cable subscription adapter](https://guides.rubyonrails.org/action_cable_overview.html#subscription-adapter), [Solid Cable](https://github.com/rails/solid_cable)

### How do people sign in?

- When it matters: the app has accounts.
- What separates the options: how much of the code you own and can read; what comes included, such as password reset, email confirmation, lockout, two-factor and sign-in through another provider; what each token is bound to, and whether it is stored.
- Options to compare: the Rails authentication generator, Devise, Rodauth, an outside identity provider. Look for newer ones.
- Check: [Securing Rails applications: authentication](https://guides.rubyonrails.org/security.html#authentication), [Devise](https://github.com/heartcombo/devise), [rodauth-rails](https://github.com/janko/rodauth-rails)

### How does an API client stay signed in?

- When it matters: a mobile app or a front end on another site calls the API.
- What separates the options: whether a password change ends every session without a denylist; whether one device can be signed out on its own; whether the server stores a row per token; whether other apps act for a user.
- Options to compare: signed tokens from `generates_token_for`, a token table with a row per device, JWT, OAuth with Doorkeeper. Look for newer ones.
- Check: [generates_token_for](https://api.rubyonrails.org/classes/ActiveRecord/TokenFor/ClassMethods.html), [Doorkeeper](https://github.com/doorkeeper-gem/doorkeeper)

### How are permissions checked?

- When it matters: users have roles, or records belong to someone.
- What separates the options: where the rules live (a policy class per model, one ability file, or the controllers); whether an action that skips its check fails a test or a request; whether list queries are scoped by the same rules.
- Options to compare: Pundit, Action Policy, CanCanCan, checks written by hand in base controllers. Look for newer ones.
- Check: [Pundit](https://github.com/varvet/pundit), [Action Policy](https://actionpolicy.evilmartians.io/), [CanCanCan](https://github.com/coorasse/cancancan)

### How do JavaScript and CSS reach the browser?

- When it matters: Rails serves pages.
- What separates the options: whether development and deploys need a Node build step; whether the app needs npm packages that must be bundled, TypeScript or JSX; which browsers must work.
- Options to compare: import maps, jsbundling-rails, Vite Ruby, tailwindcss-rails, cssbundling-rails. Look for newer ones.
- Check: [Choosing between import maps and a bundler](https://guides.rubyonrails.org/working_with_javascript_in_rails.html#choosing-between-import-maps-and-a-javascript-bundler), [The asset pipeline](https://guides.rubyonrails.org/asset_pipeline.html)

### How are screens built from shared parts?

- When it matters: Rails renders the pages. New screens copy whatever the first ones were built from, so moving later means rewriting each shared part.
- What separates the options: a partial's inputs are implicit unless it declares strict locals, which raise on a missing or unknown local; a component is a Ruby class that names its inputs in its initializer and is tested by rendering it on its own; whether markup lives in ERB templates or in Ruby methods; whether each shared part has a preview of its states.
- Options to compare: partials, partials with strict locals, ViewComponent, Phlex. Look for newer ones.
- Check: [Strict locals](https://guides.rubyonrails.org/action_view_overview.html#strict-locals), [ViewComponent](https://viewcomponent.org/), [Testing ViewComponents](https://viewcomponent.org/guide/testing.html), [Testing Phlex components](https://www.phlex.fun/components/testing)

### Where do uploaded files live?

- When it matters: users or staff upload files.
- What separates the options: whether files survive a deploy and every server can read them; whether browsers upload straight to storage, and who may; whether files must stay private, since Active Storage's own routes are public unless you change them; whether backups include the files.
- Options to compare: Active Storage on the server's disk, Active Storage with a cloud object store, Shrine, CarrierWave. Look for newer ones.
- Check: [Active Storage overview](https://guides.rubyonrails.org/active_storage_overview.html), [Authenticated controllers](https://guides.rubyonrails.org/active_storage_overview.html#authenticated-controllers)

## Later, on a signal

### When do servers run more Puma processes or threads?

- When it matters: Puma serves the app.
- Signal: requests wait for a free Puma thread, or the CPU stays busy, while the database has room.
- What separates the options: a process runs Ruby code on one thread at a time, so more threads help only while requests wait on the database or other services, and they raise throughput at the cost of latency; more processes use more cores and more memory; every thread that queries takes a database connection.
- Options to compare: more processes per server, more threads per process, more servers.
- Check: [Ruby's concurrency and parallelism](https://guides.rubyonrails.org/tuning_performance_for_deployment.html#understanding-ruby-s-concurrency-and-parallelism), [Puma](https://guides.rubyonrails.org/tuning_performance_for_deployment.html#puma), [Database pooling](https://guides.rubyonrails.org/configuring.html#database-pooling)

### When does the app need a connection pooler?

- When it matters: several servers, or web and job processes, share one database.
- Signal: the database refuses new connections after servers are added.
- What separates the options: each process keeps its own pool for each database, and the pool must cover every thread that queries, whether web, job or async query threads, so connections grow with every process and server; Active Record's advisory locks, which keep two migrations from running at once, may need turning off behind a pooler.
- Options to compare: fewer threads or processes, a connection pooler such as PgBouncer, a database that accepts more connections. Look for newer ones.
- Check: [Database pooling](https://guides.rubyonrails.org/configuring.html#database-pooling), [global_executor_concurrency](https://guides.rubyonrails.org/configuring.html#config-active-record-global-executor-concurrency), [Configuring a PostgreSQL database](https://guides.rubyonrails.org/configuring.html#configuring-a-postgresql-database)

### When do Solid Queue, Solid Cache and Solid Cable get their own database?

- When it matters: any of them keeps its tables in the app's own database.
- Signal: job polling, cache writes or cable polling show among the database's busiest queries, or hold connections that requests wait for.
- What separates the options: Solid Queue and Solid Cable poll their tables all the time; Solid Cache on the app's connection takes part in any transaction around it; each points at its database through `connects_to`, so moving one later means moving its tables and any jobs still waiting; a job enqueued inside a transaction commits or rolls back with it only while Solid Queue shares the app's database, unless jobs are set to `enqueue_after_transaction_commit`, so code that counts on sharing loses that without warning once the queue moves.
- Options to compare: the app's database, a database of its own on the same server, a database on its own server. Look for newer ones.
- Check: [Solid Queue: single database configuration](https://github.com/rails/solid_queue#single-database-configuration), [Transactional integrity on jobs](https://guides.rubyonrails.org/active_job_basics.html#transactional-integrity-on-jobs), [Solid Cache](https://github.com/rails/solid_cache), [Solid Cable](https://github.com/rails/solid_cable)

### When do reads move to read copies of the database?

- When it matters: most traffic reads, and the target is more than one database can serve.
- Signal: reads at the busiest hour push write times past the target.
- What separates the options: Rails' automatic switching picks the copy by HTTP verb, unless the same visitor wrote within a delay you set, and other visitors can still read older data in that window; `connected_to` picks the role for a block, and `prevent_writes` blocks queries that look like writes; Rails doesn't spread reads across several copies, so that work sits outside it.
- Options to compare: the primary for everything, Rails' automatic role switching, choosing the role in code, spreading reads across copies outside Rails. Look for newer ones.
- Check: [Activating automatic role switching](https://guides.rubyonrails.org/active_record_multiple_databases.html#activating-automatic-role-switching), [Using manual connection switching](https://guides.rubyonrails.org/active_record_multiple_databases.html#using-manual-connection-switching), [Load balancing replicas](https://guides.rubyonrails.org/active_record_multiple_databases.html#load-balancing-replicas)

### When do counter caches and `touch` stop writing to busy parent rows?

- When it matters: models use `counter_cache` or `touch: true`, and many records share one parent, such as a busy account.
- Signal: writes wait on locks for the same parent rows, and those waits show among the slowest writes.
- What separates the options: creating or destroying a child updates the parent's count, and `touch` updates the parent on every child save or destroy; the database holds that row's lock until the writing transaction ends, so writers to one parent wait in line; whether a count must be exact at once.
- Options to compare: `counter_cache` and `touch` as they are, counting with a query and caching the result, updating counts in a background job. Look for newer ones.
- Check: [Counter cache](https://guides.rubyonrails.org/association_basics.html#counter-cache), [touch](https://guides.rubyonrails.org/association_basics.html#touch), [Row-level locks](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS)

### When do uploaded files go through a CDN?

- When it matters: Active Storage serves files to many visitors, or to visitors far from the storage service.
- Signal: file downloads slow pages past the target, or take app server time that requests need.
- What separates the options: redirect mode sends each visitor through the app to a storage URL that expires; proxy mode streams each file through the app servers and marks the response for a CDN to cache, behind a route that points at the CDN's host; a public service makes files publicly readable instead of using signed URLs.
- Options to compare: redirect mode, proxy mode behind a CDN, a public storage service. Look for newer ones.
- Check: [Serving files](https://guides.rubyonrails.org/active_storage_overview.html#serving-files), [Putting a CDN in front of Active Storage](https://guides.rubyonrails.org/active_storage_overview.html#putting-a-cdn-in-front-of-active-storage), [Public access](https://guides.rubyonrails.org/active_storage_overview.html#public-access)

### When are boundaries between features checked by a tool?

- When it matters: many people change one Rails app, and its features live in namespaces or packs.
- Signal: a change in one feature keeps breaking another, or features use each other's models directly.
- What separates the options: the autoloader makes each folder a namespace, but nothing stops one namespace using another's classes; a module doesn't change a model's table name, so same-named models in two features point at one table unless given a prefix; Packwerk sees only static constant references the autoloader can resolve, so method calls and objects passed around go unchecked, and custom autoloader setup can give false positives; it checks declared dependencies, which must not form a cycle, and privacy checks come from extension gems; existing violations go in a todo file per package to be worked off, and strict mode stops new ones.
- Options to compare: namespaces under `app` with no checks, packs (packs-rails) checked by Packwerk, Packwerk with packwerk-extensions for privacy. Look for newer ones.
- Check: [Project structure](https://guides.rubyonrails.org/autoloading_and_reloading_constants.html#project-structure), [table_name](https://api.rubyonrails.org/classes/ActiveRecord/ModelSchema/ClassMethods.html#method-i-table_name), [Packwerk](https://github.com/Shopify/packwerk), [Packwerk usage](https://github.com/Shopify/packwerk/blob/main/USAGE.md), [packs-rails](https://github.com/rubyatscale/packs-rails)

### When does a part become an engine?

- When it matters: a part of the app has its own models, routes and screens, such as an admin area or billing.
- Signal: the same feature is being copied into a second app, or building and testing a part takes longer than the team's target.
- What separates the options: `isolate_namespace` gives an engine its own namespace for models, controllers and routes, and a prefix on its tables; an install task copies its migrations into the host, so the host's schema holds them; it should not name host classes, such as the user, in its code, so the host sets the class name in configuration; it is tested against a small app of its own; it is mounted in the host's routes and listed in its Gemfile, from a path in the same repository or as a published gem, so it ships inside the host app, not as a separate deploy.
- Options to compare: a namespace or pack in the app, an engine in the app's repository, an engine shipped as a gem to several apps. Look for newer ones.
- Check: [Critical files](https://guides.rubyonrails.org/engines.html#critical-files), [Engine setup](https://guides.rubyonrails.org/engines.html#engine-setup), [Using a class provided by the application](https://guides.rubyonrails.org/engines.html#using-a-class-provided-by-the-application), [Test directory](https://guides.rubyonrails.org/engines.html#test-directory), [Mounting the engine](https://guides.rubyonrails.org/engines.html#mounting-the-engine)

## Rules worth recording

### Admin access fails closed

- When it matters: the app has an admin area or roles.
- Why: a missing check should refuse, not allow. A new admin page that forgets its check is then locked, not open.
- Check: [Permitted lists versus restricted lists](https://guides.rubyonrails.org/security.html#permitted-lists-versus-restricted-lists)

### Side effects wait for the commit

- When it matters: saving a record sends mail, enqueues a job, broadcasts, or takes a payment.
- Why: a record that rolls back must leave nothing outside the database: no email, no job, no charge without its order. Side effects run after commit, through `after_commit` callbacks or jobs set to `enqueue_after_transaction_commit`. A charge can't join the database transaction, so the app needs a way to find a charge whose order failed, and settle it.
- Check: [Transaction callbacks](https://guides.rubyonrails.org/active_record_callbacks.html#transaction-callbacks), [Transactional integrity on jobs](https://guides.rubyonrails.org/active_job_basics.html#transactional-integrity-on-jobs)

### A password change ends every session and reset link

- When it matters: people sign in with a password.
- Why: a token that embeds part of the password's salt or digest stops verifying once the password changes, so such tokens need no denylist. Test it: a bound value that never changes revokes nothing. The authentication generator stores each session as a row and deletes a user's sessions only in its password reset action, so any other code that changes a password has to delete them as well.
- Check: [generates_token_for](https://api.rubyonrails.org/classes/ActiveRecord/TokenFor/ClassMethods.html), [Generated passwords controller](https://github.com/rails/rails/blob/main/railties/lib/rails/generators/rails/authentication/templates/app/controllers/passwords_controller.rb.tt)

### Opening a link changes nothing

- When it matters: the app emails links that reset a password, confirm an address or unsubscribe.
- Why: mail scanners and link previews open every link in an email, so the GET only shows a form and the POST acts. The forgot-password form gives the same answer for every address, so it cannot list accounts. Devise's confirmation and unlock links act on the GET, so override those actions to show a form first.
- Check: [Use GET and POST appropriately](https://guides.rubyonrails.org/security.html#use-get-and-post-appropriately), [Brute-forcing accounts](https://guides.rubyonrails.org/security.html#brute-forcing-accounts), [Devise confirmations controller](https://github.com/heartcombo/devise/blob/main/app/controllers/devise/confirmations_controller.rb), [Devise unlocks controller](https://github.com/heartcombo/devise/blob/main/app/controllers/devise/unlocks_controller.rb)

### Action Cable checks the origin and the subscriber

- When it matters: the app uses Action Cable or Turbo Stream broadcasts.
- Why: Action Cable accepts pages on its own host without listing them, so its list has to name every other origin whose pages connect. A signed stream name proves the name was issued, not who holds it, and Turbo's own channel checks only the signature, so a private stream passes `channel:` to `turbo_stream_from` with a channel that checks the connection's user.
- Check: [Allowed request origins](https://guides.rubyonrails.org/action_cable_overview.html#allowed-request-origins), [Action Cable origin check](https://github.com/rails/rails/blob/main/actioncable/lib/action_cable/server/base.rb), [Turbo::StreamsChannel](https://github.com/hotwired/turbo-rails/blob/main/app/channels/turbo/streams_channel.rb)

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
- Why: a staging deploy often runs as production, so key the guard on the live endpoint or give staging its own environment.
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
