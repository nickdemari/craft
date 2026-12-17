# Flutter with Firebase

Use when: `pubspec.yaml` depends on `flutter`, and on `firebase_core` or a `firebase.json` exists beside it.

## Choices

### Which platforms does the app ship to?

- When it matters: from the start. The web changes hosting, search and which plugins work. Desktop changes which Firebase products are usable.
- What separates the options: whether every Firebase plugin the app needs supports each target; whether Firebase supports production use on each desktop target; whether people have to find pages through search; whether the web build is the product or a companion to the mobile apps.
- Options to compare: iOS and Android, web, desktop, or a mix of them.
- Check: [Supported deployment platforms](https://docs.flutter.dev/reference/supported-platforms), [Add Firebase to your Flutter app](https://firebase.google.com/docs/flutter/setup)

### Which database holds the app's data?

- When it matters: before the first screen that saves anything. Moving data and rewriting queries later touches most of the app.
- What separates the options: the shape of the data and the queries it needs (documents, one large JSON tree, or related tables); how access is checked for each; how each behaves without a connection; what each one bills for; what each one indexes by default.
- Options to compare: Cloud Firestore, Realtime Database, SQL Connect (formerly Data Connect). Look for newer ones, and for Firestore editions.
- Check: [Choose a database](https://firebase.google.com/docs/database/rtdb-vs-firestore), [Firebase SQL Connect](https://firebase.google.com/docs/sql-connect), [Compare Cloud Firestore editions](https://firebase.google.com/docs/firestore/compare-editions-for-native-mode)

### Where does the database live?

- When it matters: before a Cloud Firestore database is created. Its location can't be changed afterwards.
- What separates the options: whether the data keeps being served if a whole region is lost; write latency and cost, which a single region keeps lower; how close the location is to the users and to the functions and servers that call it.
- Options to compare: a regional location, a multi-region location.
- Check: [Cloud Firestore locations](https://firebase.google.com/docs/firestore/locations)

### Where does privileged code run?

- When it matters: the app does anything a client can't be trusted with, such as taking payments, sending messages, admin actions, using secret keys, or writing across users.
- What separates the options: which languages each runs, and whether that lets server and app share Dart code; whether it can react to database and sign-in events directly; how secrets reach it; how it starts after sitting idle.
- Options to compare: Cloud Functions for Firebase, a container on Cloud Run behind Firebase Hosting, a server you host elsewhere. Look for newer ones.
- Check: [Cloud Functions for Firebase](https://firebase.google.com/docs/functions), [Serve dynamic content with Cloud Run](https://firebase.google.com/docs/hosting/cloud-run)

### How do users sign in?

- When it matters: before any data is tied to a user. Changing providers later means migrating or linking accounts that already hold data.
- What separates the options: how much a new user has to do before first use; whether a guest account can be upgraded later without losing its data; what each provider needs on each target (on the web, a popup, or a redirect that needs sign-in served from the app's own domain; on mobile, a native plugin); what an app store asks of the sign-in options when a third-party sign-in is offered.
- Options to compare: email and password, email link, phone, Google, Apple, other federated providers, anonymous accounts upgraded by linking. Look for newer ones.
- Check: [Get started with Firebase Authentication](https://firebase.google.com/docs/auth/flutter/start), [Federated identity and social sign-in](https://firebase.google.com/docs/auth/flutter/federated-auth), [Link multiple auth providers](https://firebase.google.com/docs/auth/flutter/account-linking), [Best practices for signInWithRedirect](https://firebase.google.com/docs/auth/web/redirect-best-practices)

### How does each build reach its environment?

- When it matters: there is more than one Firebase project, such as development, staging and production.
- What separates the options: whether mobile builds need their own app ID, name and Firebase config files per environment, which live in the native build; how CI picks an environment; how hard it is to ship a build pointed at the wrong project.
- Options to compare: build flavors, a separate entry file per environment, compile-time defines, the Local Emulator Suite for local work. Look for newer ones.
- Check: [Flutter flavors](https://docs.flutter.dev/deployment/flavors), [General best practices for Firebase projects](https://firebase.google.com/docs/projects/dev-workflows/general-best-practices), [Local Emulator Suite](https://firebase.google.com/docs/emulator-suite)

### Do screens reach Firebase directly, or through repositories?

- When it matters: before the app has many features. Firebase calls spread across screens have to be found and changed one by one when the data or its source changes.
- What separates the options: whether a feature's view models and widgets can be tested on fake repositories, with no Firebase or emulator; whether Firestore documents are the app's models or are mapped into its own models in one place; whether a domain layer of use cases earns its extra classes.
- Options to compare: widgets that call the Firebase SDKs directly, view models that call them, repositories over services that wrap them, the same with a domain layer of use cases. Look for newer ones.
- Check: [Guide to app architecture](https://docs.flutter.dev/app-architecture/guide), [Architecture recommendations and resources](https://docs.flutter.dev/app-architecture/recommendations), [Testing each layer](https://docs.flutter.dev/app-architecture/case-study/testing)

### How is app state managed?

- When it matters: more than a few screens share data, or the app has to be tested without a device.
- What separates the options: how much ceremony each change takes; how easily a screen is tested on its own.
- Options to compare: Flutter's built-in notifiers, Bloc, Riverpod, Provider. Look for newer ones.
- Check: [State management options](https://docs.flutter.dev/data-and-backend/state-mgmt/options)

### How do URLs and links map to screens?

- When it matters: the app runs on the web, opens from links, or has screens behind a sign-in check.
- What separates the options: whether a link opens the same screen wherever the user is; whether the browser's back and forward buttons work; how sign-in redirects and guards are written.
- Options to compare: Navigator on its own, go_router, other routing packages, the Router API written by hand.
- Check: [Navigation and routing](https://docs.flutter.dev/ui/navigation), [Deep linking](https://docs.flutter.dev/ui/navigation/deep-linking)

### How does the app behave without a connection?

- When it matters: people use the app on weak signal, or must not lose what they typed.
- What separates the options: what a user can read and change offline; how offline edits merge when two devices disagree; whether the offline cache is on by default for every target the app ships, or has to be turned on for some.
- Options to compare: the database SDK's own cache, a local database the app syncs itself, online only.
- Check: [Access data offline](https://firebase.google.com/docs/firestore/manage-data/enable-offline), [Offline-first support](https://docs.flutter.dev/app-architecture/design-patterns/offline-first)

### How are writes that can collide kept correct?

- When it matters: two users or devices can change the same thing at once, such as a counter, a unique name, stock or a claimed slot.
- What separates the options: whether the check can run on the client under security rules or needs privileged code; that transactions fail when the client is offline, while batched writes run even when the device is offline; what the losing write gets back, which can differ from one path to another, so the collision itself needs a test.
- Options to compare: transactions, batched writes checked by security rules, writes from privileged code with a precondition, field increments.
- Check: [Transactions and batched writes](https://firebase.google.com/docs/firestore/manage-data/transactions)

### Is data many people read copied to each of them, or gathered when read?

- When it matters: the same data shows up in many people's views, such as a feed, an inbox, a member list, or a name shown beside everything a user wrote.
- What separates the options: Firestore's Standard edition bills each document written and each document a query returns, and in either edition a copy per reader moves cost from reads to writes; when the source changes, every copy has to change too, from the client in one batch or later from a function; whether one call can update every copy at once, which multi-path updates do in Realtime Database; whether one query can reach the data, such as a collection group query across subcollections that share a name.
- Options to compare: a copy written into each reader's documents, queries that gather from many documents when read, a summary document kept by privileged code. Look for newer ones.
- Check: [Understand Cloud Firestore billing](https://firebase.google.com/docs/firestore/pricing), [Compare Cloud Firestore editions](https://firebase.google.com/docs/firestore/compare-editions-for-native-mode), [Choose a data structure](https://firebase.google.com/docs/firestore/manage-data/structure-data), [Collection group queries](https://firebase.google.com/docs/firestore/query-data/queries#collection-group-query), [Update specific fields](https://firebase.google.com/docs/database/flutter/read-and-write#update_specific_fields)

### How do crawlers and link previews see the web app's public pages?

- When it matters: the app runs on the web and some pages need to be found in search or shared as links.
- What separates the options: whether the first response already holds the page's text, title and headings before any script runs; how much of the site has to be built twice; whether public pages and the app share one domain and one deploy.
- Options to compare: a separate HTML site for public pages, a Dart framework that renders HTML such as Jaspr, pages pre-rendered at build time, pages rendered by a server behind a Hosting rewrite, the Flutter app alone. Look for newer ones.
- Check: [Web FAQ: search engine optimization](https://docs.flutter.dev/platform-integration/web/faq#search-engine-optimization-seo)

### How are push notifications sent?

- When it matters: the app has to reach people when it isn't open.
- What separates the options: sending needs server credentials, so it runs wherever privileged code runs; whether web push is needed, which has its own setup; how device registrations are stored, refreshed and removed once stale.
- Options to compare: Firebase Cloud Messaging sent from Cloud Functions, Firebase Cloud Messaging sent from your own server, a third-party push service. Look for newer ones.
- Check: [Get started with Cloud Messaging in Flutter](https://firebase.google.com/docs/cloud-messaging/flutter/get-started), [Your server environment and FCM](https://firebase.google.com/docs/cloud-messaging/server-environment)

## Later, on a signal

### When does one busy document become several?

- When it matters: many people change the same document, such as a like count, a vote total or stock on hand.
- Signal: writes or transactions on one document retry, slow down or fail on contention while writes elsewhere stay fast.
- What separates the options: how fast one document takes writes depends on the workload, so it is found by load testing; shards raise the write rate, but reading the total loads every shard; a total kept by a Cloud Function needs no client write access, but still writes the one total document on every change, shows the new value late and runs the function each time; aggregation queries count when read, and don't update live or work from the cache.
- Options to compare: field increments on one document, a distributed counter, a total kept by a Cloud Function, aggregation queries. Look for newer ones.
- Check: [Updates to a single document](https://firebase.google.com/docs/firestore/best-practices#updates_to_a_single_document), [Distributed counters](https://firebase.google.com/docs/firestore/solutions/counters), [Write-time aggregations](https://firebase.google.com/docs/firestore/solutions/aggregation)

### When does an indexed field that only increases get exempted or sharded?

- When it matters: documents are created quickly with a timestamp or another indexed field that only ever goes up, or documents carry large arrays or maps.
- Signal: Key Visualizer shows a bright band at one end of an index range, or write latency on the collection climbs as writes rise.
- What separates the options: each write also writes the document's index entries, and an index on a field that only increases keeps them at one end of a range, which caps the collection's write rate; an exempt field can't be filtered or sorted on; a sharded field can, but each query runs once per shard, the app merges the results, and indexes are rebuilt with the shard first; the same exemption keeps large text, arrays and maps that are never queried out of the index.
- Options to compare: Standard edition's automatic indexes on every field, single-field exemptions, a sharded timestamp. Look for newer ones.
- Check: [Indexing best practices](https://firebase.google.com/docs/firestore/query-data/index-overview#indexing_best_practices), [Sharded timestamps](https://firebase.google.com/docs/firestore/solutions/shard-timestamp), [Overview of Key Visualizer](https://docs.cloud.google.com/firestore/native/docs/key-visualizer), [Compare Cloud Firestore editions](https://firebase.google.com/docs/firestore/compare-editions-for-native-mode)

### When do live listeners give way to reads on demand?

- When it matters: screens listen to data that changes often, or many people listen to one large collection.
- Signal: listener updates arrive later than the target allows after a write, or billed reads grow faster than active users.
- What separates the options: writes and listeners are coupled, so a write hotspot slows listeners too; in Standard edition a listener is billed for each document that enters or changes in its results, and re-reads them on reconnect, how often depending on offline persistence, while Enterprise edition bills real-time updates separately; listeners on smaller collections with fewer writes respond faster than one on a large busy collection; a database only servers use can turn real-time updates off to raise write throughput.
- Options to compare: long-lived listeners, listeners on smaller collections, one-time reads at a lower frequency, real-time updates turned off for a server-only database. Look for newer ones.
- Check: [Understand real-time queries at scale](https://firebase.google.com/docs/firestore/real-time_queries_at_scale), [Billing for listens](https://firebase.google.com/docs/firestore/pricing#listens), [Compare Cloud Firestore editions](https://firebase.google.com/docs/firestore/compare-editions-for-native-mode)

### When do Cloud Functions get instance limits and warm instances?

- When it matters: privileged code runs in Cloud Functions, with spiky traffic or a database or service behind it that accepts limited connections.
- Signal: cold starts show up among the slowest requests the target counts, or a database or service behind the functions refuses connections at the busiest hour.
- What separates the options: warm minimum instances cut cold starts but are billed while idle; a maximum caps cost and protects what sits behind it, but requests past the ceiling can be dropped; concurrency lets one instance serve several requests at once, which absorbs spikes without cold starts; whether the function's generation and CPU allow concurrency, and whether it is already on.
- Options to compare: minimum instances, maximum instances, concurrency per instance where the function supports it.
- Check: [Minimum and maximum instances](https://firebase.google.com/docs/functions/manage-functions#min-max-instances), [Allow concurrent requests](https://firebase.google.com/docs/functions/manage-functions#allow_concurrent_requests)

### When does Realtime Database split across several instances?

- When it matters: the app keeps its data in Realtime Database.
- Signal: the Load or Connections graph in the database's usage tab stays near the instance's limit at the busiest hour.
- What separates the options: queries can't span instances, so the data splits along something each query stays inside, such as a customer; each instance has its own security rules to deploy; each client connects to the instance that holds its data, found from a fixed mapping or a lookup; Cloud Firestore scales without splitting.
- Options to compare: one instance, several instances split by customer or dataset, moving the data to Cloud Firestore.
- Check: [Scale with multiple databases](https://firebase.google.com/docs/database/usage/sharding), [Monitor database usage](https://firebase.google.com/docs/database/usage/monitor-usage#usage_metrics), [Choose a database](https://firebase.google.com/docs/database/rtdb-vs-firestore)

### When do features become packages in a pub workspace?

- When it matters: many people work on one Flutter app, and features start importing each other's files.
- Signal: a change in one feature keeps breaking another, or analysis in the editor slows as the repository grows.
- What separates the options: Dart's lints draw the line at packages, where `implementation_imports` flags an import of another package's `lib/src`, while inside one package any file can import any other unless an analyzer plugin adds rules of its own; a pub workspace resolves every package together into one lock file and lowers the analyzer's memory use on large repositories, but Dart allows one version of each package, so a shared dependency moves for every package at once; Melos builds on workspaces and can run scripts only in the packages changed since a git ref.
- Options to compare: one app package with a folder per feature, local packages joined by path dependencies, a pub workspace, a pub workspace run with Melos. Look for newer ones.
- Check: [Pub workspaces](https://dart.dev/tools/pub/workspaces), [Implementation files](https://dart.dev/tools/pub/package-layout#implementation-files), [implementation_imports](https://dart.dev/tools/linter-rules/implementation_imports), [Analyzer plugins](https://dart.dev/tools/analyzer-plugins), [Melos](https://pub.dev/packages/melos)

### When is generated code limited or checked in?

- When it matters: the app generates code with `build_runner`, such as immutable models and JSON mapping from freezed or json_serializable.
- Signal: code generation takes longer than the team's target for it, or builds break on generated files that are out of date.
- What separates the options: each builder runs on every file it matches unless `build.yaml` limits its inputs with `generate_for`; watch mode regenerates as files change, while a one-off build waits for someone to run it; generated files can be checked in, so a fresh checkout and CI need no generation step but reviews carry generated changes, or left out and generated on every machine and in CI.
- Options to compare: one-off builds, watch mode while editing, builders limited to the files they need, generated files checked in, generated files built in CI. Look for newer ones.
- Check: [build_runner](https://dart.dev/tools/build_runner), [build_runner: Additional configuration](https://pub.dev/packages/build_runner#additional-configuration), [build_runner: Output files](https://pub.dev/packages/build_runner#output-files)

### When do Cloud Functions split into codebases?

- When it matters: more than one team, repository or package defines Cloud Functions in the same Firebase project.
- Signal: a deploy from one repository offers to delete functions another one defines, or each deploy redeploys functions nobody changed.
- What separates the options: a codebase is its own functions entry in `firebase.json`, deployed alone with `--only functions:<codebase>` or with the rest in one command; without codebases, a deploy offers to delete functions defined outside the repository it runs from; codebases let a deploy skip unmodified functions, which splitting into files doesn't; a group exported from one file deploys by name with `--only functions:<group>`.
- Options to compare: one codebase deployed whole, function groups deployed by name, a codebase per team or package. Look for newer ones.
- Check: [Organize multiple functions](https://firebase.google.com/docs/functions/organize-functions)

## Rules worth recording

### Security rules are deployed on purpose

- When it matters: the app reads or writes Firestore or Storage from the client.
- Why: the rules are the only thing between a user and the data. A rules file that changes in a pull request but never gets deployed protects nothing.
- Check: [Manage and deploy Security Rules](https://firebase.google.com/docs/rules/manage-deploy)

### Each environment is its own Firebase project

- When it matters: there is more than one environment, or test data and test keys must never reach real users.
- Why: data, users, rules and keys belong to a project. A test build pointed at its own project can't touch production by mistake.
- Check: [General best practices for Firebase projects](https://firebase.google.com/docs/projects/dev-workflows/general-best-practices)

### Code that checks sign-in at startup waits for the first auth event

- When it matters: any code that decides who the user is as the app starts. It shows most on the web, after people come back from a payment page, a sign-in redirect or an email link.
- Why: the current user reads as empty until auth has finished starting up, and the return from a redirect is a fresh start. Code that checks straight away treats a signed-in user as signed out.
- Check: [Manage users](https://firebase.google.com/docs/auth/flutter/manage-users), [Get started with Firebase Authentication](https://firebase.google.com/docs/auth/flutter/start)

### Web-only libraries sit behind conditional imports

- When it matters: the app builds for the web and for mobile or desktop.
- Why: web-only libraries aren't available on the other platforms, so one imported where a mobile build can reach it breaks that build. A runtime platform check doesn't help, because imports are settled when the code compiles. Use `package:web` in place of `dart:html` and `dart:js_interop` in place of `package:js`: the older ones don't compile to WebAssembly.
- Check: [package:web](https://pub.dev/packages/web), [Conditionally importing library files](https://dart.dev/tools/pub/create-packages#conditionally-importing-and-exporting-library-files), [Support for WebAssembly](https://docs.flutter.dev/platform-integration/web/wasm)

### Every machine and CI build with one pinned Flutter version

- When it matters: more than one machine builds the app, CI included.
- Why: a machine or CI job that follows a channel moves to each new release when it lands. One release can then break dependency resolution for every pull request at once.
- Check: [Upgrade Flutter](https://docs.flutter.dev/install/upgrade)

### Only files whose names change with their content are cached as immutable

- When it matters: the app is served on the web.
- Why: a browser never asks again for a file it holds as immutable, so a file that keeps its name keeps returning visitors on the old app after every deploy. Some of Flutter's web entry files are never hashed and others only when the build asks for it, so check the build output.
- Check: [Web content hashing](https://docs.flutter.dev/deployment/web#web-content-hashing), [Configure cache headers](https://docs.flutter.dev/platform-integration/web/faq#how-do-i-configure-my-cache-headers)

### A static file at a path is served before any rewrite

- When it matters: a Hosting rewrite sends a path to a function or server, such as server-rendering the home page.
- Why: Hosting answers with a matching file before it looks at rewrites, so a rewrite for `/` never runs while the build holds an `index.html`. The deploy succeeds and the page loads, so nothing looks wrong.
- Check: [Priority order of Hosting responses](https://firebase.google.com/docs/hosting/full-config#hosting_priority_order)

### Deploys refuse a web build that wasn't made the expected way

- When it matters: the web output is changed after the Flutter build, such as pages pre-rendered into it or files renamed or added.
- Why: Hosting uploads whatever folder it is given, so a plain build deploys cleanly and still breaks the routes that need the extra files. A predeploy hook that checks the output cancels the deploy when the check fails.
- Check: [Predeploy and postdeploy hooks](https://firebase.google.com/docs/cli#hooks)

### Busy collections get scattered document IDs and a gradual ramp-up

- When it matters: the app creates documents quickly, or a launch, import or migration moves heavy traffic onto a new collection.
- Why: Firestore keeps documents in key order and spreads load by splitting busy key ranges, but only after the load has held for a while. IDs that only increase send every new write to the last range, and traffic that jumps onto a new collection arrives before any split. Both show as latency and deadline exceeded errors. Automatic IDs are scattered.
- Check: [Hotspots](https://firebase.google.com/docs/firestore/best-practices#hotspots), [Ramping up traffic](https://firebase.google.com/docs/firestore/best-practices#ramping_up_traffic), [Understand reads and writes at scale](https://firebase.google.com/docs/firestore/understand-reads-writes-scale)

### Event-triggered functions survive repeats, drops and any order

- When it matters: Cloud Functions react to database, sign-in, storage or other events.
- Why: each event runs at least once and can run more than once, and Firestore events can arrive out of order. With retries off, the default, a failed run drops its event. Work that must happen once keys on the event ID, and a function that writes back to the document that triggered it can set itself off again.
- Check: [Cloud Firestore triggers: limitations](https://firebase.google.com/docs/functions/firestore-events#limitations), [Retry asynchronous functions](https://firebase.google.com/docs/functions/retries#make_retryable_event-driven_functions_idempotent)

### A budget alert warns but doesn't stop spending

- When it matters: the Firebase project has billing turned on.
- Why: a budget alert only sends notices as spending crosses its thresholds, and every service keeps running and billing. Stopping at a budget takes a spend cap, where a service offers one, or code that turns billing off when an alert arrives.
- Check: [Avoid surprise bills](https://firebase.google.com/docs/projects/billing/avoid-surprise-bills)
