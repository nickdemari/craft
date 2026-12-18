# Firebase

Use when: the app uses Firestore or Firebase Auth: it depends on `cloud_firestore` or `firebase_auth`, imports `firebase/firestore` or `firebase/auth` or their `firebase/compat/` forms, or `firebase.json` has a `firestore`, `database` or `functions` entry.

## Choices

### Which database holds the app's data?

- When it matters: before the first screen that saves anything. Moving data and rewriting queries later touches most of the app.
- What separates the options: the shape of the data and the queries it needs (documents, one large JSON tree, or related tables); how access is checked for each; how each behaves without a connection; what each one bills for; what each one indexes by default; whether the database spreads load itself, as Cloud Firestore does by splitting busy key ranges itself; that Firestore's text search needs an Enterprise edition database, so an app with a search box decides search with the database.
- Pick: Cloud Firestore in Standard edition. It scales without sharding, indexes every field so a query's speed follows its results rather than the size of the data, and its SDKs keep an offline cache on mobile and web.
- Leave it when: the main screens need joins across related records. Then SQL Connect.
- Others: Cloud Firestore in Enterprise edition, Realtime Database, SQL Connect. Look for newer ones.
- Check: [Choose a database](https://firebase.google.com/docs/database/rtdb-vs-firestore), [Firebase SQL Connect](https://firebase.google.com/docs/sql-connect), [Compare Cloud Firestore editions](https://firebase.google.com/docs/firestore/compare-editions-for-native-mode), [SQL Connect schemas](https://firebase.google.com/docs/sql-connect/schemas-guide), [Understand reads and writes at scale](https://firebase.google.com/docs/firestore/understand-reads-writes-scale), [Use text search](https://firebase.google.com/docs/firestore/enterprise/text-search)

### Where does the database live?

- When it matters: before a Cloud Firestore database is created. Its location can't be changed afterwards.
- What separates the options: whether the data keeps being served if a whole region is lost; write latency and cost, which a single region keeps lower; how close the location is to the users and to the functions and servers that call it; the location is fixed when the database is created; that scale.md's second-region pick, reads served near each user with one write region, isn't available on Firestore: each multi-region location on the locations page keeps all its regions in one continent, so a second region means a multi-region location inside one continent, or one database per location with users pinned to a home region.
- Pick: a regional location. Writes are faster and cost less than in a multi-region location, and the database can sit in the same region as the functions and servers that call it.
- Leave it when: the app must keep serving its data through the loss of a whole region. Then a multi-region location.
- Others: a multi-region location. Look for newer ones.
- Check: [Cloud Firestore locations](https://firebase.google.com/docs/firestore/locations), [Manage databases](https://firebase.google.com/docs/firestore/manage-databases)

### Where does privileged code run?

- When it matters: the app does anything a client can't be trusted with, such as taking payments, sending messages, admin actions, using secret keys, or writing across users.
- What separates the options: which languages each runs, and whether it runs the client's language for every trigger the app needs, such as Dart for a Flutter app, so server and app share code; whether it can react to database and sign-in events directly; how secrets reach it; how it starts after sitting idle; that scale.md's per-tenant limits apply to callable and HTTP functions, while reads and writes the app sends straight to Firestore pass no function, so security rules bound what each request may touch and how many documents it reads, not how often it comes. Reads and writes the client sends straight to Firestore never pass through the app's own server, so scale.md's OpenTelemetry pick covers only the app's own server code.
- Pick: Cloud Functions for Firebase. Functions run on database, sign-in and storage events as well as on HTTP and callable requests, and deploy from the Firebase CLI with the rest of the project.
- Leave it when: the server is written in Dart to share code with a Flutter app, or needs a language, binary or framework that Cloud Functions doesn't run. Then a container on Cloud Run behind Firebase Hosting.
- Others: a container on Cloud Run behind Firebase Hosting, a server you host elsewhere. Look for newer ones.
- Check: [Cloud Functions for Firebase](https://firebase.google.com/docs/functions), [Cloud Functions in Dart](https://firebase.google.com/docs/functions/start-dart), [Serve dynamic content with Cloud Run](https://firebase.google.com/docs/hosting/cloud-run), [Securely query data](https://firebase.google.com/docs/firestore/security/rules-query)

### How do users sign in?

- When it matters: before any data is tied to a user. Changing providers later means migrating or linking accounts that already hold data.
- What separates the options: how much a new user has to do before first use; whether a guest account can be upgraded later without losing its data; whether a guest's data survives linking to an account that already exists, which fails with `credential-already-in-use` and leaves moving the data to the app; what each provider needs on each target (on the web, a popup, or a redirect that needs sign-in served from the app's own domain; on mobile, a native plugin); that Apple's reason on iOS is App Review's login rule, while on the web, Sign in with Apple needs an Apple Developer Program membership and a Services ID whose return URL is on the auth domain, a domain verified with Apple again when the auth domain moves, and it can't use a self-hosted sign-in helper; that Firebase Auth has no typed email code: its only emailed sign-in is a link, which on iOS and Android needs a custom Firebase Hosting link domain now that Dynamic Links are gone, and asks for the email again on another device.
- Pick: Google sign-in, plus Sign in with Apple on apps that ship to iOS, which meets App Review's login rule. A new user signs in with an account they already hold, with no password to create, remember or reset.
- Leave it when: people must use the app before they create an account. Then anonymous accounts, linked to Google or Apple when the person signs up.
- Others: email and password, email link, phone, other federated providers, anonymous accounts linked to Google or Apple on sign-up. Look for newer ones.
- Check: [Get started with Firebase Authentication](https://firebase.google.com/docs/auth/flutter/start), [Federated identity and social sign-in](https://firebase.google.com/docs/auth/flutter/federated-auth), [Link multiple auth providers](https://firebase.google.com/docs/auth/flutter/account-linking), [Link multiple auth providers on the web](https://firebase.google.com/docs/auth/web/account-linking), [Best practices for signInWithRedirect](https://firebase.google.com/docs/auth/web/redirect-best-practices), [Authenticate anonymously](https://firebase.google.com/docs/auth/flutter/anonymous-auth), [Authenticate using Apple with JavaScript](https://firebase.google.com/docs/auth/web/apple), [Authenticate using Google with JavaScript](https://firebase.google.com/docs/auth/web/google-signin), [Authenticate anonymously with JavaScript](https://firebase.google.com/docs/auth/web/anonymous-auth), [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)

### How does the app behave without a connection?

- When it matters: people use the app on weak signal, or must not lose what they typed.
- What separates the options: what a user can read and change offline; how offline edits merge when two devices disagree; that on the web the cache lives in memory until the app sets a persistent local cache, so a reload while offline loses queued writes; that a persistent cache isn't cleared between sessions, so a web app used on shared computers asks whether the device is trusted first; that web persistence works only in Chrome, Safari and Firefox; how long people stay offline, since cached queries slow over long offline periods and the cache holds only documents the app has already received; that a snapshot from the cache can be stale, so a screen that must be fresh listens with `includeMetadataChanges` and waits for a snapshot whose `fromCache` is false.
- Pick: the Firestore SDK's own cache, persistent on every target the app ships: on the web, a persistent local cache with the multiple-tab manager. Reads fall back to the cache while offline, and writes queue on the device and sync when the connection returns, with no sync code in the app.
- Leave it when: two devices can rewrite the same field offline, such as the text of a note, and both edits must survive rather than the last write winning. Then a local database the app syncs itself, with merge rules of its own.
- Others: a local database the app syncs itself, online only. Look for newer ones.
- Check: [Access data offline](https://firebase.google.com/docs/firestore/manage-data/enable-offline), [Offline-first support](https://docs.flutter.dev/app-architecture/design-patterns/offline-first)

### How are writes that can collide kept correct?

- When it matters: two users or devices can change the same thing at once, such as a counter, a unique name, stock or a claimed slot.
- What separates the options: whether the check can run on the client under security rules or needs privileged code; that transactions fail when the client is offline, while batched writes run even when the device is offline; whether the write needs a read at all, since a plain counter needs only a field increment.
- Pick: transactions. A transaction commits only if nothing it read has changed, and runs again if something has, so two clients can't both act on the same old value.
- Leave it when: the write must succeed while the device is offline. Then batched writes checked by security rules.
- Others: batched writes checked by security rules, writes from privileged code with a precondition, field increments. Look for newer ones.
- Check: [Transactions and batched writes](https://firebase.google.com/docs/firestore/manage-data/transactions)

### Is data many people read copied to each of them, or gathered when read?

- When it matters: the same data shows up in many people's views, such as an inbox, a member list, or the comments under a post.
- What separates the options: Firestore's Standard edition bills each document written, each document a query returns, at least one read per query, and index entries read when a query has range filters on more than one field; in either edition a copy per reader moves cost from reads to writes; when the source changes, every copy has to change too, from the client in one batch or later from a function; whether one call can update every copy at once, which multi-path updates do in Realtime Database; whether one query can reach the data, such as a collection group query across subcollections that share a name.
- Pick: queries that gather from many documents when read. Each fact is written once where it belongs, so a change updates one document, and a collection group query reaches every subcollection that shares a name.
- Leave it when: a reader's view draws from more sources than one query can filter on, such as a feed from everyone a user follows. Then a copy written into each reader's documents.
- Others: a copy written into each reader's documents, a summary document kept by privileged code. Look for newer ones.
- Check: [Understand Cloud Firestore billing](https://firebase.google.com/docs/firestore/pricing), [Compare Cloud Firestore editions](https://firebase.google.com/docs/firestore/compare-editions-for-native-mode), [Choose a data structure](https://firebase.google.com/docs/firestore/manage-data/structure-data), [Collection group queries](https://firebase.google.com/docs/firestore/query-data/queries#collection-group-query), [Update specific fields](https://firebase.google.com/docs/database/web/read-and-write#update_specific_fields), [Transactions and batched writes](https://firebase.google.com/docs/firestore/manage-data/transactions)

## Later, on a signal

### When does one busy document become several?

- When it matters: many people change the same document, such as a like count or a vote total.
- Signal: writes or transactions on one document retry, slow down or fail on contention while writes elsewhere stay fast.
- What separates the options: how fast one document takes writes depends on the workload, so it is found by load testing; shards raise the write rate, but reading the total loads every shard; a total kept by a Cloud Function needs no client write access, but still writes the one total document on every change, shows the new value late and runs the function each time; aggregation queries count when read, and don't update live or work from the cache.
- Pick: a distributed counter. Each write lands on one shard picked at random, so the write rate grows with the number of shards, at the cost of reading every shard for the total.
- Others: field increments on one document, a total kept by a Cloud Function, aggregation queries. Look for newer ones.
- Check: [Updates to a single document](https://firebase.google.com/docs/firestore/best-practices#updates_to_a_single_document), [Distributed counters](https://firebase.google.com/docs/firestore/solutions/counters), [Write-time aggregations](https://firebase.google.com/docs/firestore/solutions/aggregation)

### When does an indexed field that only increases get exempted or sharded?

- When it matters: documents are created quickly with a timestamp or another indexed field that only ever goes up, or documents carry large arrays or maps.
- Signal: Key Visualizer shows a bright band at one end of an index range, or write latency on the collection climbs as writes rise.
- What separates the options: each write also writes the document's index entries, and an index on a field that only increases keeps them at one end of a range, which caps the collection's write rate; an exempt field can't be filtered or sorted on; a sharded field can, but each query runs once per shard, the app merges the results, and indexes are rebuilt with the shard first; the same exemption keeps large text, arrays and maps that are never queried out of the index.
- Pick: a single-field exemption. An exempt field writes no index entries, so writes stop piling into one end of a range and large arrays and maps stop filling the index.
- Others: Standard edition's automatic indexes on every field, a sharded timestamp. Look for newer ones.
- Check: [Indexing best practices](https://firebase.google.com/docs/firestore/query-data/index-overview#indexing_best_practices), [Sharded timestamps](https://firebase.google.com/docs/firestore/solutions/shard-timestamp), [Overview of Key Visualizer](https://docs.cloud.google.com/firestore/native/docs/key-visualizer), [Compare Cloud Firestore editions](https://firebase.google.com/docs/firestore/compare-editions-for-native-mode)

### When do listened-to collections split into smaller ones?

- When it matters: screens listen to data that changes often, or many people listen to one large collection.
- Signal: listener updates arrive later than the target allows after a write, or billed reads grow faster than active users.
- What separates the options: writes and listeners are coupled, so a write hotspot slows listeners too; in Standard edition a listener is billed for each document that enters or changes in its results, and re-reads them on reconnect, how often depending on offline persistence, while Enterprise edition bills real-time updates separately; listeners on smaller collections with fewer writes respond faster than one on a large busy collection; a database only servers use can turn real-time updates off to raise write throughput.
- Pick: listeners on smaller collections. Each listener watches fewer writes, so its updates arrive sooner, and while it stays open it reads only what changed, where a one-time read reads again what didn't.
- Others: long-lived listeners on the same collections, one-time reads at a lower frequency, real-time updates turned off for a server-only database. Look for newer ones.
- Check: [Understand real-time queries at scale](https://firebase.google.com/docs/firestore/real-time_queries_at_scale), [Billing for listens](https://firebase.google.com/docs/firestore/pricing#listens), [Compare Cloud Firestore editions](https://firebase.google.com/docs/firestore/compare-editions-for-native-mode)

### When do Cloud Functions get instance limits and warm instances?

- When it matters: privileged code runs in Cloud Functions, with spiky traffic or a database or service behind it that accepts limited connections.
- Signal: cold starts show up among the slowest requests the target counts, or a database or service behind the functions refuses connections at the busiest hour.
- What separates the options: warm minimum instances cut cold starts but are billed while idle; a maximum caps cost and protects what sits behind it, but requests past the ceiling can be dropped; concurrency lets one instance serve several requests at once, which absorbs spikes without cold starts; whether the function's generation and CPU allow concurrency, and whether it is already on.
- Pick: a maximum instance count on functions that serve concurrent requests. Each instance already serves many requests at once, so a burst is absorbed by instances already running, and the maximum caps the connections that reach the database or service behind them.
- Others: minimum instances, one request per instance, no maximum. Look for newer ones.
- Check: [Minimum and maximum instances](https://firebase.google.com/docs/functions/manage-functions#min-max-instances), [Allow concurrent requests](https://firebase.google.com/docs/functions/manage-functions#allow_concurrent_requests)

### When does Realtime Database split across several instances?

- When it matters: the app keeps its data in Realtime Database.
- Signal: the Load or Connections graph in the database's usage tab stays near the instance's limit at the busiest hour.
- What separates the options: queries can't span instances, so the data splits along something each query stays inside, such as a customer; each instance has its own security rules to deploy; each client connects to the instance that holds its data, found from a fixed mapping or a lookup; Cloud Firestore scales without splitting.
- Pick: several instances split by customer or dataset. Each instance takes its own share of connections and load, and Realtime Database keeps the work Cloud Firestore doesn't do, such as presence set when a client disconnects.
- Others: one instance, moving the data to Cloud Firestore. Look for newer ones.
- Check: [Scale with multiple databases](https://firebase.google.com/docs/database/usage/sharding), [Monitor database usage](https://firebase.google.com/docs/database/usage/monitor-usage#usage_metrics), [Choose a database](https://firebase.google.com/docs/database/rtdb-vs-firestore), [Build presence in Cloud Firestore](https://firebase.google.com/docs/firestore/solutions/presence)

### When do Cloud Functions split into codebases?

- When it matters: more than one team, repository or package defines Cloud Functions in the same Firebase project.
- Signal: a deploy from one repository offers to delete functions another one defines, or each deploy redeploys functions nobody changed.
- What separates the options: a codebase is its own functions entry in `firebase.json`, deployed alone with `--only functions:<codebase>` or with the rest in one command; without codebases, a deploy offers to delete functions defined outside the repository it runs from; codebases let a deploy skip unmodified functions, which splitting into files doesn't; a group exported from one file deploys by name with `--only functions:<group>`.
- Pick: a codebase per team or package. Each one deploys on its own, a deploy no longer offers to delete functions another codebase defines, and unchanged functions are skipped.
- Others: one codebase deployed whole, function groups deployed by name. Look for newer ones.
- Check: [Organize multiple functions](https://firebase.google.com/docs/functions/organize-functions)

## Rules worth recording

### Security rules are deployed on purpose

- When it matters: the app reads or writes Firestore or Storage from the client.
- Why: the rules are the only thing between a user and the data. A rules file that changes in a pull request but never gets deployed protects nothing. The tenant or the user, as scale.md picks, is in every document path, and also a field on each document a collection group query reads; the rules check the path, and that field for collection group queries; they also cap each query's page size with `request.query.limit`.
- Check: [Manage and deploy Security Rules](https://firebase.google.com/docs/rules/manage-deploy), [Structuring Security Rules](https://firebase.google.com/docs/firestore/security/rules-structure), [Securely query data](https://firebase.google.com/docs/firestore/security/rules-query)

### Each environment is its own Firebase project

- When it matters: there is more than one environment, or test data and test keys must never reach real users.
- Why: data, users, rules and keys belong to a project. A test build pointed at its own project can't touch production by mistake.
- Check: [General best practices for Firebase projects](https://firebase.google.com/docs/projects/dev-workflows/general-best-practices)

### Code that checks sign-in at startup waits for the first auth event

- When it matters: any code that decides who the user is as the app starts. It shows most on the web, after people come back from a payment page, a sign-in redirect or an email link.
- Why: the current user reads as empty until auth has finished starting up, and the return from a redirect is a fresh start. Code that checks straight away treats a signed-in user as signed out.
- Check: [Manage users](https://firebase.google.com/docs/auth/flutter/manage-users), [Get started with Firebase Authentication](https://firebase.google.com/docs/auth/flutter/start), [Manage users on the web](https://firebase.google.com/docs/auth/web/manage-users)

### A static file at a path is served before any rewrite

- When it matters: a Hosting rewrite sends a path to a function or server, such as server-rendering the home page.
- Why: Hosting answers with a matching file before it looks at rewrites, so a rewrite for `/` never runs while the build holds an `index.html`. The deploy succeeds and the page loads, so nothing looks wrong.
- Check: [Priority order of Hosting responses](https://firebase.google.com/docs/hosting/full-config#hosting_priority_order)

### Deploys refuse a web build that wasn't made the expected way

- When it matters: the web output is changed after the build, such as pages pre-rendered into it or files renamed or added.
- Why: Hosting uploads whatever folder it is given, so a plain build deploys cleanly and still breaks the routes that need the extra files. A predeploy hook that checks the output cancels the deploy when the check fails.
- Check: [Predeploy and postdeploy hooks](https://firebase.google.com/docs/cli#hooks)

### A strict Content-Security-Policy lists what Firebase's web SDKs load

- When it matters: a web app uses Firebase Auth or Firestore and sends a strict Content-Security-Policy.
- Why: sign-in by popup or redirect opens a hidden frame at `/__/auth/iframe` on the auth domain through Google's `gapi` loader, a script Auth adds at runtime from `https://apis.google.com`, and Auth and Firestore call `identitytoolkit.googleapis.com`, `securetoken.googleapis.com` and `firestore.googleapis.com`. A policy of `'self'` and hashes blocks the script and the frame, and sign-in fails. So script-src lists `https://apis.google.com`, frame-src the auth domain, which `'self'` covers only when it is the app's own host, and connect-src those hosts and each other Firebase service the app calls. Under `'strict-dynamic'`, script-src ignores hosts and trusts the script because a trusted script added it.
- Check: [Best practices for signInWithRedirect](https://firebase.google.com/docs/auth/web/redirect-best-practices), [Auth's script hosts](https://github.com/firebase/firebase-js-sdk/blob/main/packages/auth/src/platform_browser/index.ts), [Auth's sign-in frame](https://github.com/firebase/firebase-js-sdk/blob/main/packages/auth/src/platform_browser/iframe/iframe.ts), [Auth's API hosts](https://github.com/firebase/firebase-js-sdk/blob/main/packages/auth/src/core/auth/auth_impl.ts), [Firestore's host](https://github.com/firebase/firebase-js-sdk/blob/main/packages/firestore/src/lite-api/settings.ts), [script-src](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src)

### Busy collections get scattered document IDs and a gradual ramp-up

- When it matters: the app creates documents quickly, or a launch, import or migration moves heavy traffic onto a new collection.
- Why: Firestore keeps documents in key order and spreads load by splitting busy key ranges, but only after the load has held for a while. IDs that only increase send every new write to the last range, and traffic that jumps onto a new collection arrives before any split. Both show as latency and deadline exceeded errors. Automatic IDs are scattered. On Firestore, document IDs are automatic IDs; a time-ordered value the app never queries is exempt from indexing, and one it sorts or filters on is a sharded timestamp. Load tests ramp up the same way.
- Check: [Hotspots](https://firebase.google.com/docs/firestore/best-practices#hotspots), [Ramping up traffic](https://firebase.google.com/docs/firestore/best-practices#ramping_up_traffic), [Understand reads and writes at scale](https://firebase.google.com/docs/firestore/understand-reads-writes-scale), [Indexing best practices](https://firebase.google.com/docs/firestore/query-data/index-overview#indexing_best_practices), [Sharded timestamps](https://firebase.google.com/docs/firestore/solutions/shard-timestamp)

### Event-triggered functions survive repeats, drops and any order

- When it matters: Cloud Functions react to database, sign-in, storage or other events.
- Why: each event runs at least once and can run more than once, and Firestore events can arrive out of order. With retries off, the default, a failed run drops its event. Work that must happen turns retries on and keys on the event ID, and a function that writes back to the document that triggered it can set itself off again. A document written in the same transaction as the change, with a function triggered on it, is Firestore's outbox: it exists only if the change commits.
- Check: [Cloud Firestore triggers: limitations](https://firebase.google.com/docs/functions/firestore-events#limitations), [Retry asynchronous functions](https://firebase.google.com/docs/functions/retries#make_retryable_event-driven_functions_idempotent), [Transactions and batched writes](https://firebase.google.com/docs/firestore/manage-data/transactions)

### Point-in-time recovery is on for production

- When it matters: the production database holds data that can't be rebuilt from another source.
- Why: point-in-time recovery is off until someone turns it on. With it on, a bad migration or a mass delete can be undone by reading or restoring the data as it stood just before, at any moment in the recovery window.
- Check: [Point-in-time recovery](https://firebase.google.com/docs/firestore/pitr)

### A budget alert warns but doesn't stop spending

- When it matters: the Firebase project has billing turned on.
- Why: a budget alert only sends notices as spending crosses its thresholds, and every service keeps running and billing. Stopping at a budget takes a spend cap, where a service offers one, or code that turns billing off when an alert arrives.
- Check: [Avoid surprise bills](https://firebase.google.com/docs/projects/billing/avoid-surprise-bills)
