# Flutter

Use when: `pubspec.yaml` depends on `flutter`.

## Choices

### Which platforms does the app ship to?

- When it matters: from the start. The web changes hosting, search and which plugins work. Desktop changes which parts of the backend's SDK are usable.
- What separates the options: whether every plugin the app needs, the backend's SDK among them, supports each target; whether the backend supports production use on each desktop target; whether people have to find pages through search; whether the web build is the product or a companion to the mobile apps.
- Pick: iOS and Android. Firebase's plugins and `supabase_flutter` both run on them in production, and the app skips the web's extra work on search, hosting and cached builds.
- Leave it when: people must use the product in a browser without installing an app. Then iOS, Android and the web.
- Others: iOS, Android and the web, the web alone, desktop. Look for newer ones.
- Check: [Supported deployment platforms](https://docs.flutter.dev/reference/supported-platforms), [Add Firebase to your Flutter app](https://firebase.google.com/docs/flutter/setup), [supabase_flutter](https://pub.dev/packages/supabase_flutter)

### How does each build reach its environment?

- When it matters: there is more than one backend environment, such as development, staging and production.
- What separates the options: whether mobile builds need their own app ID, name and backend config files per environment, such as Firebase's, which live in the native build, or read their backend's URL and key in Dart from `appFlavor`; how CI picks an environment; how hard it is to ship a build pointed at the wrong backend; that a remote config service, such as Firebase Remote Config, changes a shipped app without a store release, so it switches only features App Review has seen, never unfinished ones.
- Pick: build flavors, one per backend environment. Each flavor builds with its own app ID and name, so each environment installs as a separate app pointed at its own backend.
- Leave it when: the app ships to the web. Then compile-time defines for the web build, with flavors for any mobile builds.
- Others: a separate entry file per environment, compile-time defines, a local copy of the backend for local work, such as Firebase's Local Emulator Suite. Look for newer ones.
- Check: [Flutter flavors](https://docs.flutter.dev/deployment/flavors), [General best practices for Firebase projects](https://firebase.google.com/docs/projects/dev-workflows/general-best-practices), [Local Emulator Suite](https://firebase.google.com/docs/emulator-suite), [Flutter flavors for iOS and macOS](https://docs.flutter.dev/deployment/flavors-ios), [Compilation environment declarations](https://dart.dev/libraries/core/environment-declarations), [Remote Config](https://firebase.google.com/docs/remote-config), [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)

### Do screens reach the backend directly, or through repositories?

- When it matters: before the app has many features. Backend calls spread across screens have to be found and changed one by one when the data or its source changes.
- What separates the options: whether a feature's view models and widgets can be tested on fake repositories, with no backend or emulator; whether the backend's documents or rows are the app's models or are mapped into its own models in one place; whether a domain layer of use cases earns its extra classes.
- Pick: repositories over services that wrap the backend's SDK or API. View models read only repositories, which turn the backend's documents or rows into the app's own models in one place, so each feature is tested on fake repositories with no backend or emulator.
- Leave it when: view models repeat the same logic. Then the same with a domain layer of use cases.
- Others: widgets that call the backend's SDK directly, view models that call it, the same with a domain layer of use cases. Look for newer ones.
- Check: [Guide to app architecture](https://docs.flutter.dev/app-architecture/guide), [Architecture recommendations and resources](https://docs.flutter.dev/app-architecture/recommendations), [Testing each layer](https://docs.flutter.dev/app-architecture/case-study/testing)

### How is app state managed?

- When it matters: more than a few screens share data, or the app has to be tested without a device.
- What separates the options: how much ceremony each change takes; how easily a screen is tested on its own; whether each change records what caused it; how overlapping inputs, such as a double tap or a fast search box, are handled.
- Pick: Bloc. Each bloc fills the view-model role and turns named events into states. `onTransition` records the event behind every change, and an `EventTransformer` sets whether overlapping events queue, drop or restart.
- Leave it when: screens load data and show it with no logic between. Then Riverpod.
- Others: Flutter's built-in notifiers, Riverpod, Provider. Look for newer ones.
- Check: [State management options](https://docs.flutter.dev/data-and-backend/state-mgmt/options), [bloc](https://pub.dev/packages/bloc), [bloc_concurrency](https://pub.dev/packages/bloc_concurrency), [Riverpod](https://pub.dev/packages/riverpod), [ProviderObserver](https://pub.dev/documentation/riverpod/latest/riverpod/ProviderObserver-class.html)

### How do URLs and links map to screens?

- When it matters: the app runs on the web, opens from links, or has screens behind a sign-in check.
- What separates the options: whether a link opens the same screen wherever the user is; whether the browser's back and forward buttons work; how sign-in redirects and guards are written.
- Pick: go_router. Routes are URL paths, so a link, a notification and a tap open the same screen, the browser's back and forward buttons follow them, and one redirect guards sign-in for every route.
- Leave it when: the app has no web build, and nothing outside the app opens a screen, neither links nor notifications. Then Navigator on its own.
- Others: Navigator on its own, other routing packages, the Router API written by hand. Look for newer ones.
- Check: [Navigation and routing](https://docs.flutter.dev/ui/navigation), [Deep linking](https://docs.flutter.dev/ui/navigation/deep-linking), [go_router](https://pub.dev/packages/go_router), [Architecture recommendations](https://docs.flutter.dev/app-architecture/recommendations)

### How do crawlers and link previews see the web app's public pages?

- When it matters: the app runs on the web and some pages need to be found in search or shared as links.
- What separates the options: whether the first response already holds the page's text, title and headings before any script runs; how much of the site has to be built twice; whether public pages and the app share one domain and one deploy; whether a host runs the Dart server that renders pages per request: Cloud Run behind Firebase Hosting can, Supabase can't; static mode builds files any host serves; whether the public pages are edited by people who don't work in Dart, such as on a site builder.
- Pick: Jaspr. Public pages arrive as HTML in the first response, are written in Dart beside the app, and the same framework renders record pages on a server when they change between deploys.
- Leave it when: the backend already renders the app's pages as HTML, as Rails does when it renders pages. Then the public pages from the backend.
- Others: a separate HTML site, pages pre-rendered at build time, pages rendered by another server behind a rewrite on the host, the Flutter app alone. Look for newer ones.
- Check: [Web FAQ: search engine optimization](https://docs.flutter.dev/platform-integration/web/faq#search-engine-optimization-seo), [Jaspr](https://pub.dev/packages/jaspr), [Serve dynamic content with Cloud Run](https://firebase.google.com/docs/hosting/cloud-run), [Jaspr: Deploying](https://github.com/schultek/jaspr/blob/main/docs/dev/deploying.mdx)

### How are push notifications sent?

- When it matters: the app has to reach people when it isn't open.
- What separates the options: sending needs server credentials, so it runs wherever privileged code runs; whether web push is needed, which has its own setup; how each device's installation ID is stored and removed once stale; that the app identifies devices by installation ID or by registration token, never both; that the Admin SDK runs only in the server languages it supports, and other servers send through FCM's HTTP v1 API with an access token minted from a service account; that FCM in a Flutter app needs a Firebase project and `firebase_core` whatever the backend, set up per flavor by `flutterfire configure`.
- Pick: Firebase Cloud Messaging sent from the backend's server code with the Admin SDK. The server code holds the credentials sending needs, and sends on the event that calls for the message.
- Leave it when: the backend's server code runs in a language or runtime the Admin SDK doesn't support, such as Ruby, or Deno in Supabase Edge Functions. Then FCM's HTTP v1 API, with an access token minted from a service account whose key is kept in the server's secrets.
- Others: FCM's HTTP v1 API called from server code, a third-party push service. Look for newer ones.
- Check: [Get started with Cloud Messaging in Flutter](https://firebase.google.com/docs/cloud-messaging/flutter/get-started), [Add Firebase to your Flutter app](https://firebase.google.com/docs/flutter/setup), [FlutterFire CLI](https://github.com/invertase/flutterfire_cli), [Your server environment and FCM](https://firebase.google.com/docs/cloud-messaging/server-environment), [Send messages with the Admin SDK](https://firebase.google.com/docs/cloud-messaging/send/admin-sdk), [Add the Firebase Admin SDK to your server](https://firebase.google.com/docs/admin/setup), [Send messages with the HTTP v1 API](https://firebase.google.com/docs/cloud-messaging/send/v1-api), [Sending push notifications from Edge Functions](https://supabase.com/docs/guides/functions/examples/push-notifications)

## Later, on a signal

### When do features become packages in a pub workspace?

- When it matters: many people work on one Flutter app, and features start importing each other's files.
- Signal: a change in one feature keeps breaking another, or analysis in the editor slows as the repository grows.
- What separates the options: Dart holds the line between packages with lints, not the compiler: `implementation_imports` flags an import of another package's `lib/src`, `depend_on_referenced_packages` flags an import of a package the pubspec doesn't declare, and both set to `error` under `analyzer: errors:` make analysis fail; inside one package any file can import any other unless an analyzer plugin adds rules of its own; a pub workspace resolves every package together into one lock file and lowers the analyzer's memory use on large repositories, but Dart allows one version of each package, so a shared dependency moves for every package at once; the Dart way to run only what a change affects is to run only the packages it touches and their dependents, such as Melos's `--diff` and `--include-dependents` filters on a workspace.
- Pick: a pub workspace with `implementation_imports` and `depend_on_referenced_packages` set to `error` under `analyzer: errors:`. Analysis fails on an import of another package's `lib/src` or of a package its pubspec doesn't declare, and every package resolves into one lock file.
- Others: one app package with a folder per feature, local packages joined by path dependencies, a pub workspace run with Melos. Look for newer ones.
- Check: [Pub workspaces](https://dart.dev/tools/pub/workspaces), [Implementation files](https://dart.dev/tools/pub/package-layout#implementation-files), [implementation_imports](https://dart.dev/tools/linter-rules/implementation_imports), [depend_on_referenced_packages](https://dart.dev/tools/linter-rules/depend_on_referenced_packages), [Customizing static analysis](https://dart.dev/tools/analysis), [Analyzer plugins](https://dart.dev/tools/analyzer-plugins), [Melos](https://pub.dev/packages/melos), [Melos filters](https://melos.invertase.dev/filters)

### When are code generators limited to the files they need?

- When it matters: the app generates code with `build_runner`, such as immutable models and JSON mapping from freezed or json_serializable.
- Signal: code generation takes longer than the team's target for it.
- What separates the options: each builder runs on every file it matches unless `build.yaml` limits its inputs with `generate_for`; watch mode regenerates as files change, while a one-off build waits for someone to run it; generated files can be checked in, so a fresh checkout and CI need no generation step but reviews carry generated changes, or left out and generated on every machine and in CI.
- Pick: builders limited to the files they need. Each builder runs only on the files its `generate_for` list in `build.yaml` names, such as a models folder, so it skips the rest of the app.
- Others: one-off builds, watch mode while editing, generated files checked in, generated files built in CI. Look for newer ones.
- Check: [build_runner](https://dart.dev/tools/build_runner), [build_runner: Additional configuration](https://pub.dev/packages/build_runner#additional-configuration), [build_runner: Output files](https://pub.dev/packages/build_runner#output-files)

## Rules worth recording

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

### An app that offers a social sign-in on iOS also offers a private one

- When it matters: the app ships to iOS, and people create or sign in to their account in the app with a third-party or social login, such as Google.
- Why: App Review then requires another login offered as an equal option, one that collects only the user's name and email, lets them keep their email private, and doesn't collect their use of the app for advertising without consent. An app that signs people in only with its own accounts, or requires an existing school or work account, doesn't need one, nor does any other case the Login Services guideline exempts.
- Check: [App Review Guidelines 4.8: Login Services](https://developer.apple.com/app-store/review/guidelines/#login-services)
