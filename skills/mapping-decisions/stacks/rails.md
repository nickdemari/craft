# Rails

Use when: `Gemfile` lists `rails`.

## Choices

### Which database holds the data?

- When it matters: always. The job queue, the cache and Action Cable can all live in it, so the store choices below lean on this one.
- What separates the options: whether more than one server will write to it (SQLite is a file on one machine's disk); which features the app will lean on, such as JSON columns, full-text search or schemas; who runs, upgrades and backs it up.
- Options to compare: PostgreSQL, MySQL or MariaDB, SQLite. Look for newer ones.
- Check: [Configuring a database](https://guides.rubyonrails.org/configuring.html#configuring-a-database), [Appropriate uses for SQLite](https://www.sqlite.org/whentouse.html)

### How are tenants kept apart?

- When it matters: several customers or organizations share one deploy and must never see each other's data.
- What separates the options: what a query that forgets the tenant returns (another tenant's rows, or nothing); how a migration runs across every tenant; how one tenant's data is exported, restored or deleted.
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
- Check: [Pundit](https://github.com/varvet/pundit), [Action Policy](https://actionpolicy.evilmartians.io/), [CanCanCan](https://github.com/CanCanCommunity/cancancan)

### How do JavaScript and CSS reach the browser?

- When it matters: Rails serves pages.
- What separates the options: whether development and deploys need a Node build step; whether the app needs npm packages that must be bundled, TypeScript or JSX; which browsers must work.
- Options to compare: import maps, jsbundling-rails, Vite Ruby, tailwindcss-rails, cssbundling-rails. Look for newer ones.
- Check: [Choosing between import maps and a bundler](https://guides.rubyonrails.org/working_with_javascript_in_rails.html#choosing-between-import-maps-and-a-javascript-bundler), [The asset pipeline](https://guides.rubyonrails.org/asset_pipeline.html)

### Where do uploaded files live?

- When it matters: users or staff upload files.
- What separates the options: whether files survive a deploy and every server can read them; whether browsers upload straight to storage, and who may; whether files must stay private, since Active Storage's own routes are public unless you change them; whether backups include the files.
- Options to compare: Active Storage on the server's disk, Active Storage with a cloud object store, Shrine, CarrierWave. Look for newer ones.
- Check: [Active Storage overview](https://guides.rubyonrails.org/active_storage_overview.html), [Authenticated controllers](https://guides.rubyonrails.org/active_storage_overview.html#authenticated-controllers)

## Rules worth recording

### Admin access fails closed

- When it matters: the app has an admin area or roles.
- Why: a missing check should refuse, not allow. A new admin page that forgets its check is then locked, not open.
- Check: [Permitted lists versus restricted lists](https://guides.rubyonrails.org/security.html#permitted-lists-versus-restricted-lists)

### Side effects wait for the commit

- When it matters: saving a record sends mail, enqueues a job, broadcasts, or takes a payment.
- Why: a record that rolls back must leave nothing outside the database: no email, no job, no charge without its order. Side effects run after commit, and a payment and the record it pays for succeed or fail together.
- Check: [Transaction callbacks](https://guides.rubyonrails.org/active_record_callbacks.html#transaction-callbacks), [Transactional integrity on jobs](https://guides.rubyonrails.org/active_job_basics.html#transactional-integrity-on-jobs)

### A password change ends every session and reset link

- When it matters: people sign in with a password.
- Why: a token that embeds part of the password's salt or digest stops verifying once the password changes, so no denylist is needed. Test it: a bound value that never changes revokes nothing.
- Check: [generates_token_for](https://api.rubyonrails.org/classes/ActiveRecord/TokenFor/ClassMethods.html)

### Opening a link changes nothing

- When it matters: the app emails links that reset a password, confirm an address or unsubscribe.
- Why: mail scanners and link previews open every link in an email, so the GET only shows a form and the POST acts. The forgot-password form gives the same answer for every address, so it cannot list accounts.
- Check: [Use GET and POST appropriately](https://guides.rubyonrails.org/security.html#use-get-and-post-appropriately), [Brute-forcing accounts](https://guides.rubyonrails.org/security.html#brute-forcing-accounts)

### Action Cable checks the origin and the subscriber

- When it matters: the app uses Action Cable or Turbo Stream broadcasts.
- Why: Action Cable accepts connections only from the origins on its own list, so the list has to name every domain the app serves. A signed stream name proves the name was issued, not who holds it, so a channel checks the connection's user.
- Check: [Allowed request origins](https://guides.rubyonrails.org/action_cable_overview.html#allowed-request-origins), [Turbo::StreamsChannel](https://github.com/hotwired/turbo-rails/blob/main/app/channels/turbo/streams_channel.rb)

### Conditional GET sees deletes

- When it matters: a list, or a page built from many rows, answers Not Modified through `fresh_when` or `stale?`.
- Why: the newest `updated_at` does not move when a row is deleted, so clients keep showing it. Build the ETag from each table's row count as well as its newest `updated_at`.
- Check: [Conditional GETs](https://guides.rubyonrails.org/caching_with_rails.html#conditional-gets)

### Errors from jobs reach the error reporter

- When it matters: the app runs background jobs.
- Why: an error that lands only in a container log is never seen. Rails reports errors from requests and jobs through `Rails.error`, so confirm the reporter subscribes there and raise one test error from a job.
- Check: [Error reporting in Rails applications](https://guides.rubyonrails.org/error_reporting.html)

### Live services answer only to production

- When it matters: the app charges cards, sends email or texts, or calls any outside service with real effects.
- Why: a staging deploy often runs as production, so key the guard on the live endpoint or give staging its own environment.
- Check: [Creating Rails environments](https://guides.rubyonrails.org/configuring.html#creating-rails-environments)
