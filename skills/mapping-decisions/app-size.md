# App size

Use when: every app.

## Choices

### Is the code divided by feature or by layer?

- When it matters: from the first feature. Every file after it lands in the shape chosen here.
- What separates the options: whether the code for one feature sits together or is spread across folders for screens, logic and data; where code that serves many features goes, since data and services often do while a screen usually serves one; whether someone new can find everything one feature needs in one place.
- Options to compare: folders by feature, folders by layer, layers inside each feature, features for screens with shared layers for data. Look for newer ones.
- Check: [Package structure](https://docs.flutter.dev/app-architecture/case-study#package-structure), [Types of modules](https://developer.android.com/topic/modularization/patterns#types-of-modules)

### What may depend on what?

- When it matters: from the first code that features share. Once features import each other freely, untangling them means touching each one.
- What separates the options: which way dependencies point, such as screens on data, features on shared code, the app on features, and never back; whether features may depend on each other, or only on a shared contract; whether a feature creates the services it uses or has them passed in by the app; how a wrong import is caught before it merges: by a lint rule, by a test, or by the build itself once the code is split into modules.
- Options to compare: a lint rule over imports and folders (Nx module boundaries, dependency-cruiser), architecture tests (ArchUnit, ArchUnitNET), the build's own module boundaries once features become packages (see below). Look for newer ones.
- Check: [Common modularization patterns](https://developer.android.com/topic/modularization/patterns), [Guide to app architecture](https://docs.flutter.dev/app-architecture/guide), [Enforce module boundaries](https://nx.dev/docs/features/enforce-module-boundaries)

### How do features talk to each other?

- When it matters: one feature needs another's screen or data, such as a product page that opens checkout.
- What separates the options: what crosses the boundary (an id, an event, a whole object), since an object goes stale and ties both sides to its shape; who knows about both sides, a mediator such as the app's navigation or the features themselves; whether shared state lets one feature change what another shows without either knowing, or is read-only to the others; what breaks, and where, when one side changes the contract.
- Options to compare: navigation with ids as arguments, events that features publish and subscribe to, a shared service or data module behind an interface, shared state that features read and write. Look for newer ones.
- Check: [Module to module communication](https://developer.android.com/topic/modularization/patterns#communication), [Communication between micro-frontends](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/routing-communication.html#communication), [Shared state](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/manage-dependencies.html#shared-state)

### How does navigation hold up with many screens?

- When it matters: different people or teams add screens, or the app opens from links.
- What separates the options: whether every route lives in one table or each feature declares its own and the app joins them; whether the app knows each feature's inner screens or only its entry point; whether a feature can open another feature's screen without depending on its code; whether route paths are a contract that features keep stable; whether a link from outside the app opens the same screen a tap inside it would.
- Options to compare: one route table owned by the app, routes declared per feature and included by the app, navigation keys that each feature publishes in a small api module, links as the only way from one feature to another. Look for newer ones.
- Check: [Navigation in multi-module projects](https://developer.android.com/guide/navigation/integrations/multi-module), [Modularize navigation code](https://developer.android.com/guide/navigation/navigation-3/modularize), [Deep linking](https://docs.flutter.dev/ui/navigation/deep-linking)

### Where do shared parts of the screens live?

- When it matters: before features start building their own buttons, colors and type.
- What separates the options: whether features build from one set of components or each styles its own; how far the app departs from the platform's own design system; who owns the shared set and how a new component gets in; how a change to a shared component reaches every screen that uses it.
- Options to compare: the platform's design system as it is, the platform's design system extended with the app's own values, a fully custom design system, one shared theme with components built in each feature, each feature styling its own screens. Look for newer ones.
- Check: [Common modules](https://developer.android.com/topic/modularization/patterns#common-modules), [Custom design systems in Compose](https://developer.android.com/develop/ui/compose/designsystems/custom), [Design systems](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/styling-css.html#design-systems)

### One repository or several?

- When it matters: before another app, service or team shares code with this one.
- What separates the options: whether a change that spans the app and the code it shares lands in one review or in several, released in order; how shared code is versioned, and how its users move to a new version; whether everyone can find and search all the code; who may change what; whether the tools keep up as the code grows.
- Options to compare: one repository for everything, a repository per app or team, shared code published as versioned packages from its own repository. Look for newer ones.
- Check: [Monorepo vs. multirepo](https://learn.microsoft.com/en-us/azure/architecture/microservices/ci-cd#monorepo-vs-multirepo), [Code maintainability](https://dora.dev/capabilities/code-maintainability/)

### How does a half-built feature ship?

- When it matters: a feature takes longer than one change to build, and other work merges meanwhile.
- What separates the options: whether unfinished code merges to the main branch hidden from users, or waits on a branch that drifts from it; whether a feature can be turned on or off without a new release, and for whom; who may flip it; whether the code calls one flag service's SDK or a vendor-neutral API, so the service can change.
- Options to compare: feature flags from a flag service (Unleash, LaunchDarkly, AWS AppConfig, Azure App Configuration, Firebase Remote Config), flags kept in the app's own config, short-lived branches with the new screens not yet reachable, long-lived feature branches. Look for newer ones.
- Check: [Trunk-based development](https://dora.dev/capabilities/trunk-based-development/), [What is AWS AppConfig?](https://docs.aws.amazon.com/appconfig/latest/userguide/what-is-appconfig.html), [Safe deployment practices](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments), [OpenFeature](https://openfeature.dev/docs/reference/intro)

### How are tests layered, and what blocks a merge?

- When it matters: before the first feature ships. Code that can't be tested in small pieces has to be covered by bigger, slower tests.
- What separates the options: which layers exist, such as single units, one component or screen, one feature, the whole app and a release build, and which bugs each is meant to catch; which run on every change, before merge, after merge or before a release; whether a failed check blocks the merge or only warns; how flaky tests are handled, since a check people learn to ignore blocks nothing.
- Options to compare: layers by size or by scope, required checks on the main branch, required review, a merge queue that tests each change against the latest main branch, slower suites after merge or on a schedule. Look for newer ones.
- Check: [Testing strategies](https://developer.android.com/training/testing/fundamentals/strategies), [Testable architecture](https://developer.android.com/training/testing/fundamentals#architecture), [Test automation](https://dora.dev/capabilities/test-automation/), [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), [Require a successful pipeline for merge](https://docs.gitlab.com/user/project/merge_requests/auto_merge/#require-a-successful-pipeline-for-merge)

## Later, on a signal

### When do features become packages with enforced boundaries?

- When it matters: the target has features built by separate teams.
- Signal: a change in one feature keeps breaking another, or building and testing a change takes longer than the team's target.
- What separates the options: whether a boundary is held by the compiler or by a check over folders; what each module costs in build setup and boilerplate, since a split too fine costs more than it gives; whether modules are versioned and published, or always built together.
- Options to compare: folders with the import checks chosen earlier, modules or packages in one build (Gradle modules, Swift packages, Bazel targets with visibility, workspace packages), packages published to a registry with their own versions. Look for newer ones.
- Check: [Guide to Android app modularization](https://developer.android.com/topic/modularization#common-pitfalls), [Organizing your code with local packages](https://developer.apple.com/documentation/xcode/organizing-your-code-with-local-packages), [Visibility](https://bazel.build/concepts/visibility)

### When does each part of the code get named owners?

- When it matters: the target has separate teams changing the same app. Shared code has an owner from the start; this names owners for every part and has the code host request their review.
- Signal: no one can say who should review a change, or changes to shared code land without the people who depend on it seeing them.
- What separates the options: whether owners are asked for review automatically or found by hand; whether an owner's approval is required to merge or only requested; whether owners are people or teams.
- Options to compare: an owners file the code host reads (GitHub CODEOWNERS, GitLab Code Owners), an owner named in each module's own files, one team that owns all shared code. Look for newer ones.
- Check: [About code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners), [Code Owners](https://docs.gitlab.com/user/project/codeowners/), [Benefits of modularization](https://developer.android.com/topic/modularization#benefits)

### When do parts of the app deploy on their own?

- When it matters: the target has teams that need to release on their own schedule.
- Signal: a team's finished change waits on another team's release, or one team's failing change holds back everyone's.
- What separates the options: whether each part can be built, tested and released without the others; what the parts share at run time, such as a design system, sign-in or state, and how a shared dependency is upgraded across all of them; whether users still see one app; what it adds in builds, hosting and monitoring; whether the platform lets part of the app ship apart from the rest, since app stores limit what an installed app may change without a new store release.
- Options to compare: one app released as a whole, a release train on a fixed schedule with each team's work turned on by remote flags, micro-frontends joined in the browser (Module Federation, import maps, single-spa), micro-frontends joined on the server or at the edge, separate apps joined by links. Look for newer ones.
- Check: [Understanding and implementing micro-frontends on AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/introduction.html), [Managing dependencies for cross-cutting concerns](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/manage-dependencies.html), [CI/CD for microservices](https://learn.microsoft.com/en-us/azure/architecture/microservices/ci-cd#why-a-robust-cicd-pipeline-matters), [App Review Guidelines: software requirements](https://developer.apple.com/app-store/review/guidelines/#software-requirements)

### When is repeated boilerplate generated?

- When it matters: features follow the same shape, such as a screen, its state, its tests and its route.
- Signal: new features start as a copy of an old one and the copies drift, or review keeps catching the same setup mistakes.
- What separates the options: whether the generator lives in the repository and changes with the conventions; whether it only creates files or can also change existing ones; whether generated code is committed and then edited by hand, or made again each build.
- Options to compare: the framework's own generators, Nx generators, Plop, Yeoman, a template folder that people copy. Look for newer ones.
- Check: [Generate code](https://nx.dev/docs/features/generate-code), [Plop documentation](https://plopjs.com/documentation/)

### When do builds and checks run only on what changed?

- When it matters: the app is split into modules or packages, so a change touches only some of them.
- Signal: checks take longer than the team's target for them, or a check spends its time on code the change didn't touch.
- What separates the options: how the tool knows what a change affects (file paths, a graph of projects, declared inputs); whether results are cached on each machine or shared between developers and CI; whether builds are reproducible enough to trust a cached result; what still runs in full, and when.
- Options to compare: path filters in CI, runs of only the projects a change affects (Nx affected, Turborepo filters by changed files), build caches shared with CI (Gradle build cache, Bazel remote cache, Turborepo remote cache). Look for newer ones.
- Check: [Continuous integration](https://dora.dev/capabilities/continuous-integration/), [Monorepo vs. multirepo](https://learn.microsoft.com/en-us/azure/architecture/microservices/ci-cd#monorepo-vs-multirepo), [Run only tasks affected by a PR](https://nx.dev/docs/features/ci-features/affected), [Remote caching](https://bazel.build/remote/caching), [Build cache](https://docs.gradle.org/current/userguide/build_cache.html)

## Rules worth recording

### A feature never reaches into another feature's internals

- When it matters: the app has features that use each other.
- Why: a feature that imports another's screens, state or data sources breaks whenever that feature changes inside. Features meet only through what the other side makes public, in whatever way the app chose for features to talk, and everything else stays private.
- Check: [High cohesion and low coupling](https://developer.android.com/topic/modularization/patterns#cohesion-coupling), [Expose as little as possible](https://developer.android.com/topic/modularization/patterns#expose-little)

### Architecture rules are checked by a tool, not by review alone

- When it matters: the app has decided what may depend on what, whether features live in folders or in packages.
- Why: a structure no one actively enforces wears away as the code grows. A check that fails the build holds the rule on every change, and states it where people run into it.
- Check: [The growing codebase problem](https://developer.android.com/topic/modularization#growing-codebase), [Enforce module boundaries](https://nx.dev/docs/features/enforce-module-boundaries), [ArchUnit user guide](https://www.archunit.org/userguide/html/000_Index.html)

### New screens are built from the shared components, not copies

- When it matters: the app has a shared component set or design system.
- Why: a copied component stops getting fixes and drifts from the original, so screens stop matching and a rebrand means finding every copy. A component the set lacks is built in its feature first, then moved into the set once other features need it.
- Check: [Common modules](https://developer.android.com/topic/modularization/patterns#common-modules), [Design systems](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/styling-css.html#design-systems)

### Each feature can be tested on its own

- When it matters: different people work on different features at the same time.
- Why: a feature that needs the whole app, a shared test environment or another team's code to run its tests slows every change and hides which part broke. What a feature depends on comes in through interfaces that tests can replace with fakes.
- Check: [Testable architecture](https://developer.android.com/training/testing/fundamentals#architecture), [Loosely coupled teams](https://dora.dev/capabilities/loosely-coupled-teams/)

### Shared code has an owner

- When it matters: other features build on shared code, such as the design system, networking, analytics or sign-in.
- Why: a change to shared code reaches every feature that uses it, so someone has to review it with all of them in mind and keep it working.
- Check: [Benefits of modularization](https://developer.android.com/topic/modularization#benefits), [Monorepo vs. multirepo](https://learn.microsoft.com/en-us/azure/architecture/microservices/ci-cd#monorepo-vs-multirepo), [Design systems](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/styling-css.html#design-systems)
