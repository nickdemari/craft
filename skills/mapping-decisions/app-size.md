# App size

Use when: every app.

## Choices

### Is the code divided by feature or by layer?

- When it matters: from the first feature. Every file after it lands in the shape chosen here.
- What separates the options: whether the code for one feature sits together or is spread across folders for screens, logic and data; where code that serves many features goes, since data and services serve many features while a screen serves one; whether someone new can find everything one feature needs in one place.
- Pick: features for screens with shared layers for data. A screen belongs to one feature, so its code sits together, while the repositories and services many features use sit once, below all of them.
- Leave it when: no feature reads another feature's data. Then layers inside each feature.
- Others: folders by feature, folders by layer, layers inside each feature. Look for newer ones.
- Check: [Package structure](https://docs.flutter.dev/app-architecture/case-study#package-structure), [Types of modules](https://developer.android.com/topic/modularization/patterns#types-of-modules), [Understanding and implementing micro-frontends on AWS](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/introduction.html)

### What may depend on what?

- When it matters: from the first code that features share. Once features import each other freely, untangling them means touching each one.
- What separates the options: which way dependencies point, such as screens on data, features on shared code, the app on features, and never back; whether features may depend on each other, or only on a shared contract; whether a feature creates the services it uses or has them passed in by the app; how a wrong import is caught before it merges: by a lint rule (dependency-cruiser run with its `err` reporter, Nx module boundaries over tagged projects), by an architecture test (ArchUnit, ArchUnitNET), or by the build itself once the code is split into modules.
- Pick: features depend on the shared layers, and on another feature only through its public api, never its internals, held by a check that fails the merge on any other reference. A feature's internals change without breaking another, and the check holds before any code moves into modules.
- Leave it when: the language resolves references inside a module with no import, as Swift does. Then a module per feature in one build from the start, since internal code stays inside its module.
- Others: features that never depend on each other, review with no check, a module per feature in one build from the start (see below). Look for newer ones.
- Check: [Common modularization patterns](https://developer.android.com/topic/modularization/patterns), [Guide to app architecture](https://docs.flutter.dev/app-architecture/guide), [Enforce module boundaries](https://nx.dev/docs/features/enforce-module-boundaries), [dependency-cruiser rules reference](https://github.com/sverweij/dependency-cruiser/blob/main/doc/rules-reference.md), [ArchUnit user guide](https://www.archunit.org/userguide/html/000_Index.html), [Swift access control](https://github.com/swiftlang/swift-book/blob/main/TSPL.docc/LanguageGuide/AccessControl.md)

### How do features talk to each other?

- When it matters: one feature needs another's screen or data, such as a product page that opens checkout.
- What separates the options: what crosses the boundary (an id, an event, a whole object), since an object goes stale and ties both sides to its shape; who knows about both sides, a mediator such as the app's navigation or the features themselves; whether shared state lets one feature change what another shows without either knowing, or is read-only to the others; what breaks, and where, when one side changes the contract.
- Pick: navigation with ids as arguments. Only an id crosses, and the opened feature loads the record itself from the shared data layer, so it never shows a stale copy and neither feature depends on the other's types.
- Leave it when: features ship as separate builds that share one page at runtime, with no data module both import. Then events that features publish and subscribe to.
- Others: events that features publish and subscribe to, a shared service or data module behind an interface, shared state that features read and write. Look for newer ones.
- Check: [Module to module communication](https://developer.android.com/topic/modularization/patterns#communication), [Communication between micro-frontends](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/routing-communication.html#communication), [Shared state](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/manage-dependencies.html#shared-state)

### How does navigation hold up with many screens?

- When it matters: different people or teams add screens, or the app opens from links.
- What separates the options: whether every route lives in one table or each feature declares its own and the app joins them; whether the app knows each feature's inner screens or only its entry point; whether a feature can open another feature's screen without depending on its code, as when features in separate modules publish their navigation keys in a small api module and others open their screens through those keys alone; whether route paths are a contract that features keep stable; whether a link from outside the app opens the same screen a tap inside it would.
- Pick: routes declared per feature and included by the app. Each feature owns the routes to its inner screens and the app knows only each feature's entry point, so adding a screen changes one feature.
- Leave it when: one team builds every screen and no other team is planned. Then one route table owned by the app.
- Others: one route table owned by the app, links as the only way from one feature to another. Look for newer ones.
- Check: [Navigation in multi-module projects](https://developer.android.com/guide/navigation/integrations/multi-module), [Modularize navigation code](https://developer.android.com/guide/navigation/navigation-3/modularize), [Deep linking](https://docs.flutter.dev/ui/navigation/deep-linking)

### Where do shared parts of the screens live?

- When it matters: before features start building their own buttons, colors and type.
- What separates the options: whether features build from one set of components or each styles its own; how far the app departs from the platform's own design system; who owns the shared set and how a new component gets in; how a change to a shared component reaches every screen that uses it; on the web, whether the library ships its styles as a CSS file, as Radix Themes does, or injects them at runtime, which a strict Content-Security-Policy blocks unless each response carries a fresh nonce, or the tag's content never changes and the policy lists its hash.
- Pick: an existing component set themed with the app's own values: the platform's own on Android, iOS and Flutter, a component library on the web. Features use its components as they are, and one theme sets the app's colors, type and shapes, so the app keeps few components of its own.
- Leave it when: the designs can't be built by theming an existing component set. Then a fully custom design system.
- Others: an existing component set as it is, a fully custom design system, one shared theme with components built in each feature, each feature styling its own screens. Look for newer ones.
- Check: [Common modules](https://developer.android.com/topic/modularization/patterns#common-modules), [Custom design systems in Compose](https://developer.android.com/develop/ui/compose/designsystems/custom), [Branding](https://developer.apple.com/design/human-interface-guidelines/branding), [Use themes to share colors and font styles](https://docs.flutter.dev/cookbook/design/themes), [Radix Themes: getting started](https://www.radix-ui.com/themes/docs/overview/getting-started), [Design systems](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/styling-css.html#design-systems)

### One repository or several?

- When it matters: before another app, service or team shares code with this one.
- What separates the options: whether a change that spans the app and the code it shares lands in one review or in several, released in order; how shared code is versioned, and how its users move to a new version; who may change what; whether the tools keep up as the code grows.
- Pick: one repository for everything. A change to the app and the code it shares lands in one review, with no package to publish and no new version for each user to move to.
- Leave it when: some code must stay hidden from people who work on the rest. Then a repository per app or team.
- Others: a repository per app or team, shared code published as versioned packages from its own repository. Look for newer ones.
- Check: [Monorepo vs. multirepo](https://learn.microsoft.com/en-us/azure/architecture/microservices/ci-cd#monorepo-vs-multirepo)

### How does a half-built feature ship?

- When it matters: a feature takes longer than one change to build, and other work merges meanwhile.
- What separates the options: whether unfinished code merges to the main branch hidden from users, or waits on a branch that drifts from it; whether a feature can be turned on or off without a new release, and for whom; who may flip it; whether the code calls one flag service's SDK or a vendor-neutral API, so the service can change.
- Pick: feature flags from a flag service. Unfinished code merges to the main branch turned off, and its flag turns it on or off for chosen users without a new release.
- Leave it when: the app ships through App Review. Then flags set at build time, so unfinished work stays out of release builds.
- Others: flags set at build time, flags kept in the app's own config, short-lived branches with the new screens not yet reachable, long-lived feature branches. Look for newer ones.
- Check: [What is AWS AppConfig?](https://docs.aws.amazon.com/appconfig/latest/userguide/what-is-appconfig.html), [Safe deployment practices](https://learn.microsoft.com/en-us/azure/well-architected/operational-excellence/safe-deployments), [OpenFeature](https://openfeature.dev/docs/reference/intro), [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/)

### Which tests block a merge, and which run after it?

- When it matters: before the first feature ships. Code that can't be tested in small pieces has to be covered by bigger, slower tests.
- What separates the options: which layers exist, such as single units, one component or screen, one feature, the whole app and a release build, and which bugs each is meant to catch; which run on every change, before merge, after merge or before a release; how flaky tests are handled, since a check people learn to ignore blocks nothing.
- Pick: unit, component and feature tests block every merge, whole-app tests run after merge, and release-build tests run before a release. The fast tests catch a bug before it reaches the main branch, while the slow ones run once per merge or release instead of holding up every change.
- Leave it when: the app's main risks are reachable only by a whole-app test on a device, as in camera or media apps. Then whole-app tests before merge too.
- Others: whole-app tests before merge too, every test before merge, whole-app tests on a schedule only, release-build tests on every merge. Look for newer ones.
- Check: [Testing strategies](https://developer.android.com/training/testing/fundamentals/strategies), [Testable architecture](https://developer.android.com/training/testing/fundamentals#architecture), [Test automation](https://dora.dev/capabilities/test-automation/)

## Later, on a signal

### When do features become packages with enforced boundaries?

- When it matters: separate teams build features, or the intent says they will. It doesn't apply to Swift apps, which took a module per feature at the start under What may depend on what.
- Signal: a change in one feature keeps breaking another, or checks, not review, are the longer wait before a change merges.
- What separates the options: whether a boundary is held by the compiler or by a check over folders; whether the build refuses another module's private code and undeclared modules on its own or only once a check is turned on, which differs across Gradle modules, Swift packages, Bazel targets and workspace packages; what each module costs in build setup and boilerplate, since a split too fine costs more than it gives; whether modules are versioned and published, or always built together.
- Pick: modules or workspace packages in one build. Each feature declares what it makes public and which modules it uses, and checks that fail the build refuse anything else, while all of them still build and ship together with no versions to publish.
- Others: folders with the import checks chosen earlier, packages published to a registry with their own versions. Look for newer ones.
- Check: [Guide to Android app modularization](https://developer.android.com/topic/modularization#common-pitfalls), [Expose as little as possible](https://developer.android.com/topic/modularization/patterns#expose-little), [Organizing your code with local packages](https://developer.apple.com/documentation/xcode/organizing-your-code-with-local-packages), [Visibility](https://bazel.build/concepts/visibility)

### When does each part of the code get named owners?

- When it matters: separate teams change the same app, or the intent says they will. Shared code has an owner from the start; this names owners for every part and has the code host request their review.
- Signal: no one can say who should review a change, or changes to shared code land without the people who depend on it seeing them.
- What separates the options: whether the host's plan offers an owners file, such as GitHub CODEOWNERS or GitLab Code Owners; whether owners are asked for review automatically or found by hand; whether an owner's approval is required to merge or only requested; whether owners are people or teams.
- Pick: an owners file the code host reads. The host asks the owners of each path a change touches for review on its own, and branch protection can require their approval before the change merges.
- Others: an owner named in each module's own files, one team that owns all shared code. Look for newer ones.
- Check: [About code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners), [Code Owners](https://docs.gitlab.com/user/project/codeowners/), [Benefits of modularization](https://developer.android.com/topic/modularization#benefits)

### When is repeated boilerplate generated?

- When it matters: features follow the same shape, such as a screen, its state, its tests and its route.
- Signal: new features start as a copy of an old one and the copies drift, or review keeps catching the same setup mistakes.
- What separates the options: whether the generator lives in the repository and changes with the conventions; whether it only creates files or can also change existing ones; whether generated code is committed and then edited by hand, or made again each build.
- Pick: a generator kept in the repository. Its templates change in the same review as the conventions they encode, and it adds to existing files, such as a route table, as well as creating new ones.
- Others: a template folder that people copy, file templates kept in each person's editor, generators published outside the repository. Look for newer ones.
- Check: [Rails generators and templates](https://guides.rubyonrails.org/generators.html), [Plop documentation](https://plopjs.com/documentation/)

### When do builds and checks run only on what changed?

- When it matters: the app is split into modules or packages, so a change touches only some of them.
- Signal: checks, not review, are the longer wait before a change merges, and most of their time goes to modules the change didn't touch.
- What separates the options: how the tool knows what a change affects (file paths, a graph of projects, declared inputs); whether results are cached on each machine or shared between developers and CI; whether builds are reproducible enough to trust a cached result; what still runs in full, and when.
- Pick: runs of only the modules a change touches and the modules that depend on them. Checks skip code the change can't reach, while every module that builds on a changed one still runs.
- Others: path filters in CI, shared build caches (Gradle build cache, Bazel remote cache, Turborepo remote cache). Look for newer ones.
- Check: [Continuous integration](https://dora.dev/capabilities/continuous-integration/), [Testing strategies](https://developer.android.com/training/testing/fundamentals/strategies), [Run only tasks affected by a PR](https://nx.dev/docs/features/ci-features/affected), [Melos filters](https://melos.invertase.dev/filters), [Selective testing](https://tuist.dev/en/docs/guides/features/selective-testing)

### When do merges go through a merge queue?

- When it matters: many people merge to the main branch, and each change must pass its checks against the latest main branch.
- Signal: authors keep updating branches and re-running checks before they can merge.
- What separates the options: whether each change is tested against the latest main branch and the changes queued ahead of it, or against the main branch as it was when its checks ran; whether authors bring their branches up to date by hand.
- Pick: a merge queue. It tests each change against the latest main branch and the changes ahead of it, and merges it once its required checks pass, so authors no longer update their branches and wait for checks again.
- Others: requiring each branch to be up to date before it merges, merging without that and fixing the main branch after a break. Look for newer ones.
- Check: [Managing a merge queue](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/configuring-pull-request-merges/managing-a-merge-queue), [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

## Rules worth recording

### A feature never reaches into another feature's internals

- When it matters: the app has features that use each other.
- Why: a feature that imports another's screens, state or data sources breaks whenever that feature changes inside. Features meet only through what the other side makes public, in whatever way the app chose for features to talk, and everything else stays private.
- Check: [High cohesion and low coupling](https://developer.android.com/topic/modularization/patterns#cohesion-coupling), [Expose as little as possible](https://developer.android.com/topic/modularization/patterns#expose-little)

### New screens are built from the shared components, not copies

- When it matters: the app has a shared component set or design system.
- Why: a copied component stops getting fixes and drifts from the original, so screens stop matching and a rebrand means finding every copy. A component the set lacks is built in its feature first, then moved into the set once other features need it.
- Check: [Common modules](https://developer.android.com/topic/modularization/patterns#common-modules), [Design systems](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/styling-css.html#design-systems)

### Each feature can be tested on its own

- When it matters: different people work on different features at the same time.
- Why: a feature that needs the whole app, a shared test environment or another team's code to run its tests slows every change and hides which part broke. What a feature depends on comes in through interfaces that tests can replace with fakes.
- Check: [Testable architecture](https://developer.android.com/training/testing/fundamentals#architecture), [Loosely coupled teams](https://dora.dev/capabilities/loosely-coupled-teams/)

### A failing required check blocks the merge

- When it matters: the main branch has checks that run on each change.
- Why: a change merges only after its checks pass, so a failing test stops that change instead of reaching everyone who builds on the main branch.
- Check: [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), [Require a successful pipeline for merge](https://docs.gitlab.com/user/project/merge_requests/auto_merge/#require-a-successful-pipeline-for-merge)

### Shared code has an owner

- When it matters: other features build on shared code, such as the design system, networking, analytics or sign-in.
- Why: a change to shared code reaches every feature that uses it, so someone has to review it with all of them in mind and keep it working.
- Check: [Benefits of modularization](https://developer.android.com/topic/modularization#benefits), [Monorepo vs. multirepo](https://learn.microsoft.com/en-us/azure/architecture/microservices/ci-cd#monorepo-vs-multirepo), [Design systems](https://docs.aws.amazon.com/prescriptive-guidance/latest/micro-frontends-aws/styling-css.html#design-systems)
