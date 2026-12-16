# Flutter with Firebase

Use when: `pubspec.yaml` depends on `flutter`, and on `firebase_core` or a `firebase.json` exists beside it.

## Choices

### Which platforms does the app ship to?

- When it matters: from the start. The web changes hosting, search and which plugins work. Desktop changes which Firebase products are usable.
- What separates the options: whether every Firebase plugin the app needs supports each target; whether people have to find pages through search; whether the web build is the product or a companion to the mobile apps.
- Options to compare: iOS and Android, web, desktop, or a mix of them.
- Check: [Supported deployment platforms](https://docs.flutter.dev/reference/supported-platforms), [Add Firebase to your Flutter app](https://firebase.google.com/docs/flutter/setup)

### Which database holds the app's data?

- When it matters: before the first screen that saves anything. Moving data and rewriting queries later touches most of the app.
- What separates the options: the shape of the data and the queries it needs (documents, one large JSON tree, or related tables); how access is checked for each; how each behaves without a connection; what each one bills for.
- Options to compare: Cloud Firestore, Realtime Database, SQL Connect (formerly Data Connect). Look for newer ones, and for Firestore editions.
- Check: [Choose a database](https://firebase.google.com/docs/database/rtdb-vs-firestore), [Firebase SQL Connect](https://firebase.google.com/docs/sql-connect)

### Where does privileged code run?

- When it matters: the app does anything a client can't be trusted with, such as taking payments, sending messages, admin actions, using secret keys, or writing across users.
- What separates the options: which languages each runs, and whether that lets server and app share Dart code; whether it can react to database and sign-in events directly; how secrets reach it; how it starts after sitting idle.
- Options to compare: Cloud Functions for Firebase, a container on Cloud Run behind Firebase Hosting, a server you host elsewhere. Look for newer ones.
- Check: [Cloud Functions for Firebase](https://firebase.google.com/docs/functions), [Serve dynamic content with Cloud Run](https://firebase.google.com/docs/hosting/cloud-run)

### How do users sign in?

- When it matters: before any data is tied to a user. Changing providers later means migrating or linking accounts that already hold data.
- What separates the options: how much a new user has to do before first use; whether a guest account can be upgraded later without losing its data; what each provider needs on each target (a popup or redirect on the web, a native plugin on mobile); what an app store asks of the sign-in options when a third-party sign-in is offered.
- Options to compare: email and password, email link, phone, Google, Apple, other federated providers, anonymous accounts upgraded by linking. Look for newer ones.
- Check: [Get started with Firebase Authentication](https://firebase.google.com/docs/auth/flutter/start), [Federated identity and social sign-in](https://firebase.google.com/docs/auth/flutter/federated-auth), [Link multiple auth providers](https://firebase.google.com/docs/auth/flutter/account-linking)

### How does each build reach its environment?

- When it matters: there is more than one Firebase project, such as development, staging and production.
- What separates the options: whether mobile builds need their own app ID, name and Firebase config files per environment, which live in the native build; how CI picks an environment; how hard it is to ship a build pointed at the wrong project.
- Options to compare: build flavors, a separate entry file per environment, compile-time defines, the Local Emulator Suite for local work. Look for newer ones.
- Check: [Flutter flavors](https://docs.flutter.dev/deployment/flavors), [General best practices for Firebase projects](https://firebase.google.com/docs/projects/dev-workflows/general-best-practices), [Local Emulator Suite](https://firebase.google.com/docs/emulator-suite)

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
- What separates the options: whether the check can run on the client under security rules or needs privileged code; what the losing write gets back, which can differ from one path to another, so the collision itself needs a test.
- Options to compare: transactions, batched writes checked by security rules, writes from privileged code with a precondition, field increments.
- Check: [Transactions and batched writes](https://firebase.google.com/docs/firestore/manage-data/transactions)

### How do crawlers and link previews see the web app's public pages?

- When it matters: the app runs on the web and some pages need to be found in search or shared as links.
- What separates the options: whether the first response already holds the page's text, title and headings before any script runs; how much of the site has to be built twice; whether public pages and the app share one domain and one deploy.
- Options to compare: a separate HTML site for public pages, a Dart framework that renders HTML such as Jaspr, pages pre-rendered at build time, pages rendered by a server behind a Hosting rewrite, the Flutter app alone. Look for newer ones.
- Check: [Web FAQ: search engine optimization](https://docs.flutter.dev/platform-integration/web/faq#search-engine-optimization-seo)

### How are push notifications sent?

- When it matters: the app has to reach people when it isn't open.
- What separates the options: sending needs server credentials, so it runs wherever privileged code runs; whether web push is needed, which has its own setup; how device registrations are stored, refreshed and removed once stale.
- Options to compare: Firebase Cloud Messaging sent from Cloud Functions, Firebase Cloud Messaging sent from your own server, a third-party push service. Look for newer ones.
- Check: [Get started with Cloud Messaging in Flutter](https://firebase.google.com/docs/cloud-messaging/flutter/get-started), [Your server environment and FCM](https://firebase.google.com/docs/cloud-messaging/server)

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
- Why: web-only libraries aren't available on the other platforms, so one imported where a mobile build can reach it breaks that build. A runtime platform check doesn't help, because imports are settled when the code compiles.
- Check: [package:web](https://pub.dev/packages/web), [Conditionally importing library files](https://dart.dev/tools/pub/create-packages#conditionally-importing-and-exporting-library-files)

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
