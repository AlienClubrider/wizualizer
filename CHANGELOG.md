# Changelog

## Unreleased

- **Java 17 projects record again.** The Java helper did not compile on a JDK 17
  (a pattern `instanceof` JDK 17's javac refuses), nor on any JDK before 18
  under an ASCII locale (`LANG=C`); it now compiles and runs as UTF-8 on 17
  and later.
- **Filter the test list.** The functions page filters runs by recorded or
  not, and by passed or failed (a run not recorded yet has no result, so it
  shows only under All). Recorded runs are listed first, and the test count
  now sits at the top of the list.
- **Coming back keeps the list as you left it.** Back from a test, or its
  "← functions" link, brings back the search, the page of the list and where
  you had scrolled, as well as the filters.
- **A big project's list opens in a blink.** The functions page read every
  recording once per test, so 10,000 tests took over an hour to list; it now
  reads them once and keeps them until one changes (about 0.1 s), and sends
  the page only how each run ended.
- **Gradle projects whose name is not their folder.** wiz asks Gradle which
  project holds the test, so `project(':coreLib').projectDir =
  file('modules/core')` runs `:coreLib:test` instead of the missing
  `:modules:core:test` ([#1](https://github.com/AlienClubrider/wizualizer/issues/1)).
  `WIZ_GRADLE_PROJECT=:coreLib` sets it by hand.

## 0.4.0 (2026-11-20)

Spring Boot "service slice" tests (the real Spring context, external systems
mocked, an in-memory database) now record quickly and show what the framework
did.

- **No more hangs.** The Java recorder reads values without running any code
  in the test JVM, ends the recording when an exception leaves the test, and
  stops a test still running after 5 minutes (`wiz run --timeout SECONDS`,
  `$WIZ_RECORD_TIMEOUT`, `0` for no limit). The helper, the test JVM and the
  build are stopped together, even if `wiz` is killed.
- **Fast Spring tests.** Breakpoints are set only while the test method runs,
  so starting the Spring context no longer runs under the debugger. A
  `@SpringBootTest` with MockMvc records in about 10 s instead of 2–4 minutes.
- **Framework steps.** Transactions (began, joined, committed, rolled back),
  MVC dispatch and its status, `@Valid` rejecting a request, aspects, `@Async`
  and method security each show as one step in the sequence.
- **The right function under test.** Recordings open on the function the test
  is about (`OwnerControllerTests#processFindFormSuccess` opens
  `OwnerController.processFindForm`), not on setters, constructors,
  `@InitBinder`/`@ModelAttribute` hooks, servlet filters or mocks. Only real
  test source sets (`src/test/**`, `src/integrationTest/**`…) count as tests: a
  `test` package under `src/main/java` is app code.
- **Mocks drawn as mocks.** `@MockitoBean` and inline mocks of concrete
  classes show as mocked calls with their arguments and stubbed value (or the
  error they threw), not as a real method that never ran.

Known gaps:

- Calls into framework code (MockMvc, Spring proxies, repositories) show no
  return value, and library calls made by the test itself show none either.
- `@Cacheable` and Spring events are not shown as steps.
- When an exception escapes MockMvc, the MVC step says "answered 200" (the
  status was never set).
- Code run on another thread (`RANDOM_PORT` servers, `@Async` bodies) is
  still not recorded.
