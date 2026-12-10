# Validation record

Checked on 2026-10-19, on macOS. This record covers the renamed skill package and its installation compatibility.

| Check | Result |
| --- | --- |
| Portable SKILL.md metadata and Codex UI prompt | Passed; name is `prepare-ios-project` |
| Package validation | Passed: Markdown targets, Python syntax, example JSON, executable helper permissions |
| Read-only probe fixture | Passed: project path with spaces, shared scheme, CLAUDE symlink, ignored dependencies, staged/unstaged preservation and identical rerun |
| Bundled harness tests | 9 passed: ownership/cleanup, process lock contention, failed commands, timeout cleanup, fingerprint, runtime selection and tool downloads |
| Codex CLI 0.163.0 discovery | `skills/list` returned `prepare-ios-project`, user scope, enabled; previous name absent |
| Claude Code 2.1.289 discovery | Initialization returned the user command `prepare-ios-project` through the shared directory link |

Both clients used one real skill directory. Claude Code discovery enabled the user settings source, disabled MCP loading for the check and sent only an initialization control request. Codex likewise received initialization and skill-list requests. No model task or project preparation was started by these discovery checks.

Reproduce the package and harness checks from the repository root:

```sh
python3 scripts/validate.py
python3 -m unittest discover -s assets/harness/scripts/tests -v
```

Client discovery proves that the installed versions recognize the skill. A complete preparation run in an iOS project, a simulator build/test and a cloud CI run were not performed for this packaging change. Future behavior checks should use the [acceptance scenarios](references/acceptance.md) and record their own evidence.

## License follow-up

On 2026-10-19 the owner selected MIT. Added `LICENSE` with copyright `2026 gwair1989` and updated README. The license text matches GitHub's MIT template with those placeholders filled; package validation and `git diff --check` passed. Runtime code is unchanged, so the harness tests and client discovery checks above were not repeated.

## MVP accessibility policy — 2026-11-03

Added a project-local per-feature policy contract, fixed text sizing for Dynamic Type off, independent later enablement and UI-test identifiers that remain independent of VoiceOver. This update changes skill instructions and references; the runner and probe are unchanged.

| Check | Result |
| --- | --- |
| Package validator | Passed: metadata, local references, syntax/config checks and read-only discovery fixture |
| Skill Creator validator | Passed in an isolated Python environment with PyYAML |
| Bundled harness suite | 9 tests passed |
| Diff whitespace check | Passed |
| Baseline instruction scenario | The previous instructions left accessibility undecided, proposed another interview and additional labeling checks; they did not establish a fixed-text default |
| Updated instruction scenario | Produced explicit off defaults, a project-local policy and AGENTS entry, fixed-size guidance, stable locale-independent identifiers and bounded verification |
| Selective enablement and preservation | Instruction scenarios kept fixed text for VoiceOver-only enablement, restored scaling for Dynamic-Type-only enablement, preserved a saved mixed policy on rerun and respected documentation-only scope |
| Independent documentation review | No actionable findings |

The behavioral checks were agent interpretations of a hypothetical SwiftUI MVP, not an executed project preparation. One baseline response and one updated response covering the initial scenario and four follow-up cases were reviewed; these were not repeated statistical trials. No app source was generated or changed, no simulator/UI/audit checks ran, and no new client discovery check was performed for this policy update. Package checks and interpretation scenarios do not prove actual fixed sizing or accessibility support in an app; preparation must record that app's own implementation and evidence.

## Shared Codex / Claude Code package — 2026-12-04

Prepared in a separate checkout based on `d334e68f6f6e697074501b049643d4d7676b8e5f`. Added the host guide, instruction lifecycle and scoped audit/migration guidance, proportional verification, a Codemagic distribution example and a portable-path fixture. Existing accessibility defaults, runner, installer and probe behavior remain unchanged.

| Check | Result |
| --- | --- |
| Package validator | PASS: 22 files and 25 local links; existing read-only discovery fixture |
| Portable-path fixture | PASS: one package exposed at both client paths, helper use from a different project cwd, relocation of relative symlink, target preservation, no dependency on Codex UI metadata |
| Skill Creator quick validator | PASS using PyYAML in an isolated temporary uv environment |
| Codex CLI 0.173.0-alpha.4.1 discovery | PASS: `skills/list` returned the prepared checkout's exact SKILL.md path, enabled, repo scope; the older personal installation was separately visible |
| Claude Code 2.1.323 discovery | PASS: initialization returned `prepare-ios-project` as a project command with the expected description; only project settings were enabled |
| Codemagic asset | YAML parsed; five shell blocks passed `bash -n`; structural comparison with the supplied file confirmed only intended substitutions; original project/account identifiers absent |
| Harness baseline | Eight of nine tests passed in sandbox; the cleanup test hit a sandbox prohibition on `ps`. That one test subsequently passed with process inspection permitted. Runtime harness/test files are unchanged from the baseline |
| Diff check | `git diff --check` passed |

Client discovery used temporary project directories exposing the prepared package through symlinks. Only initialize and skill-list operations were sent: no model task, application preparation or publishing was requested. Claude initialization disabled hooks and MCP loading. Codex initialization initially required access to its own state database outside the sandbox; the permitted retry succeeded. No shared client configuration or installed skill was replaced.

The fixtures validate filesystem portability, not automatic instruction reload or agent judgment. New behavioral scenarios are documented but were not executed as model tasks in either client. No iOS build, simulator test, cloud CI run or TestFlight submission was performed for this update. The broader proposed probe/runner changes remain separate work.

## Five documentation additions — 2026-12-04

Applied the reusable findings from the health and wardrobe documentation review to existing references: focused reading, behavior/risk-based check selection, tests sensitive to the intended defect, diagnosis of recurring tooling failures, and compatible cache reuse with durable evidence before cleanup. Updated acceptance scenarios 7 and 14 and added 20–22; the list now contains 22 scenarios.

| Check | Result |
| --- | --- |
| Package validator | PASS: 22 files, 25 local links, Python/JSON checks and executable helper permissions |
| Existing fixtures | PASS: read-only discovery with staged/unstaged preservation; both client paths, unrelated cwd with spaces and relocation |
| Skill Creator quick validator | PASS using the previously cached isolated PyYAML environment, offline |
| Change scope | Only three references and this validation record changed; no package files, mandatory tools or dependencies added |
| Acceptance review | All five additions map to scenarios 7, 14 and 20–22; existing required gates and small-project exceptions are preserved |
| Diff whitespace check | PASS |

The acceptance review checked the scenario definitions against the instructions; it did not execute new agent tasks. Runtime scripts, tests, host installation guidance and entry points are unchanged, so harness tests and live client discovery were not repeated for these documentation additions. Their earlier results remain recorded above. No iOS build, simulator test or cloud run was performed.

## Second skill `prepare-ios-tests` — 2026-12-09

Added `skills/prepare-ios-tests` and brought the bundled runner to the levels, budgets and refusals that skill installs. Design: [docs/specs/2026-12-09-prepare-ios-tests-design.md](docs/specs/2026-12-09-prepare-ios-tests-design.md).

| Check | Result |
| --- | --- |
| Bundled harness tests | 58 passed: levels, one build, budgets enforced and reported, results without durations, stall stop, foreign-simulator wait, package tests, old `test_targets` configurations, the refusals of `quick` and `test-core`. Each added behaviour had a failing test first |
| Package validator | PASS: 28 files, 35 local links; metadata of both skills; the nested skill reaches the shared runner from the package entry and from its Claude Code link, also after relocation |
| Codex CLI 0.169.0 discovery | `skills/list` in a test project with the package linked in `.agents/skills`: `prepare-ios-tests` listed once, enabled, with and without a link of its own. No model task ran |
| Claude Code 2.1.289 discovery | Initialization in a test project: without a link of its own the nested skill is absent; with `.claude/skills/prepare-ios-tests` it is listed |
| Runner on a copy of a real project, old configuration | `quick` refused and named the missing keys. `verify` passed with `test_targets`; with reported budgets and a 5 s probe limit it printed and recorded two UI tests over the limit |
| Baseline scenarios, no skill | Plans for a described project. New project: other limits (3 s, 30 s), a cap on the number of UI tests, one automatic retry, a second configuration file, a report tool, existing tests moved, ten questions. Project with slow tests: a nightly level, test plans, test selection by diff, quarantine, retries, tests moved and deleted in stages, twelve questions |
| Same scenarios with the skill | The closed regime, the default limits, four decisions, existing tests untouched, other ideas only as proposals. Repeated after the review fixes; the second scenario then had the owner asking for a nightly run and UI retries, in a `project.pbxproj` project: the regime held, both requests went to the handoff as proposals, the link step went to the owner, the gate ran once |
| End-to-end application | An agent followed the skill on a scratch copy of a real project (Xcode 27.2, JSON project format, five tests): decisions recorded, runner and entry points installed, package created and linked, rules written, each level run once, the budget probe failed the run when enforced and warned when reported, the final `verify` passed. Gate 145.0 s before with a cold build, 139.3 s after with a warm one |
| Independent review | RETURN: 1 P1, 7 P2, 11 P3. Fixed, except the one listed below. Not reviewed again |

Not covered:

- Each scenario ran once per arm, as a plan, by subagents that also carried another project's instructions naming the levels. The baselines therefore look better than a clean agent's would. Wording was not tested with repetitions.
- The skill text changed after the last scenario and end-to-end runs: clarifications those runs asked for (which evidence counts, entry points, the tools version of a package, exceptions, the first launch of a UI run). These were not run again. The evidence of the runs was in a temporary folder and is not kept.
- `project.pbxproj`: the link is the owner's step in Xcode; no such project was exercised.
- No project with hundreds of slow tests was run. Reported budgets were exercised on five tests and a probe.
- Not run live, covered by runner tests only: the foreign-simulator refusal, the stall stop, `--filter` across several packages, a budget violation in a simulator test, a result bundle without test durations.
- Open review finding: package tests outside a `Tests` folder are not found; `references/ios-harness.md` states it.
- No Codex task ran with the skill.

## Problem log and registry — 2026-12-09

Added the problem log with a registry of causes to the regime of `prepare-ios-tests`, after the same part was built in RoseBeat (its change 0023). Design: [docs/specs/2026-12-09-problem-registry-design.md](docs/specs/2026-12-09-problem-registry-design.md).

| Check | Result |
| --- | --- |
| Bundled harness tests | 71 passed: 12 new for `check_problems.py` (entry format, malformed and misplaced headings, headings inside code blocks, duplicate entries, legacy changes, registration by spec and by status table, repeats and their rows, registry rows, numbered, named and archived folders) and one for the `problems` step of preflight |
| Package validator | PASS: 31 files, 37 local links, executable bit of `check_problems.py` |
| Same rules in a project | RoseBeat runs the RoseBeat version of these rules in `scripts/check-docs`. Its reviews found five defects of the heading and code-block handling; this version carries the fixes and a test for each |

Not covered:

- No agent ran the updated skill in a project, and no baseline or instruction scenario was run for this part.
- Client discovery was not repeated; only the description of `prepare-ios-tests` changed.
- The OpenSpec and Spec Kit layouts are exercised on temporary trees only.

## Audit fixes — 2026-12-09

Compared with `b9c97a6` using temporary repositories on macOS, Xcode 27.2 and Swift 6.4.2.

| Check | Observed outcome |
| --- | --- |
| SwiftPM custom test target | Baseline `test-core` returned 0 for a failing XCTest under `Checks/` and reported zero tests. With the update it returned 1 at the test command. Correcting the assertion returned 0 with one test. Removing the only test source returned 0 with zero tests. Reproduce with `python3 scripts/test_swiftpm.py`. |
| Journal status | The checker rejected a completed change without its verification file and a table-completed change without its log section. The corrected journal passed. The harness suite covers active, legacy and conflicting status sources. |
| Same inputs under both configurations | Base preflight passed with a missing journal. Strict preflight failed at `problems` and passed after supplying the journal. A deliberately slow package test passed with base settings and failed at 1.36 s against the strict 1 s budget. Format and lint were stubbed for the preflight comparison. |
| Xcode test plans | A generated scheme defaulted to Fast and had a second plan named Full CI. The runner executed two XCTest cases with Full CI, including the full-only case, and one with the scheme default. Both manifests recorded successful deletion of the owned simulator. These runs selected the installed general iOS 27.2 runtime explicitly after automatic selection picked an incompatible device-specific runtime. |
| Probe and durations | The validator exercised a nested instruction symlink, an internal workspace, CI/build paths, more than 120 documents and a Git index with stale file metadata. The inventory exposed its truncation and the index stayed byte-identical. Runner tests distinguish an unknown duration from a measured zero and check strict versus warning outcomes. |
| Package | Package validator, Skill Creator validator for both entries, 73 harness tests and the real SwiftPM integration test passed. |
| Instruction behavior | Codex CLI 0.174.0-alpha.17 ran the documentation-only and slow-CI diagnosis prompts once per revision on identical fixture inputs, with explicit skill paths. In both revisions only AGENTS changed for the first request. For diagnosis the agent identified 300 of 337 seconds in UI tests and 210 seconds in checkout-flow testing, with an empty project diff. These runs establish the expected scope on those inputs. They do not measure automatic skill selection or an improvement in model reliability. |

Claude Code 2.1.323 rejected authentication before the model task. The full preparation and strict installation scenarios were checked at the runner/configuration level in this round. Complete agent installations and the manual-README rerun were not exercised.

## Project working practices — 2026-12-10

Exercised the [Reader examples](references/acceptance.md#work-on-a-prepared-project) on a disposable iOS project with a Swift package, a shared Reader scheme, a ReaderCI test plan and existing lightweight Markdown docs. Codex CLI 0.174.0-alpha.17 prepared the instructions. Fresh sessions received clean copies of the prepared project without its skill bundle.

| Check | Observed outcome |
| --- | --- |
| Product language | Asked whether a star counts before the text has downloaded. With the decision supplied, a separate planning run recorded Saved and Downloaded in the product guide. |
| Architectural decision and tasks | The plan recorded the compatibility reason for keeping removal markers, the storage benefit of deleting a row and the later migration cost. The private rename stayed in the change plan. The tasks included demos for reopening the store and using the Saved list, with their dependencies. |
| Observable persistence | The in-memory store passed the same-instance assertion. Opening a new store on the same temporary file failed. After writing and reading the favorites from disk, the same `./Scripts/test --filter PersistenceTests.testStarSurvivesReopening` command passed. |
| Reproducible sync defect | The original one-store suite passed. With two independent stores and article 42 starred in both, `./Scripts/test --filter FavoritesTests.testRemovingOfflineOnSecondDevice` failed only at B after delivery. With the receive fix, the identical command passed and the suite passed both XCTest cases. |
| Review and handoff | Given the green one-store run, the reviewer identified the failing B requirement by inspecting the merge, checked the separate two-store testing rule and cited the passing assertion for A. The handoff included the branch, tested SHA, command and log, named the next two-store test and marked the ReaderCI simulator run pending. Asked for a first persistence test, the reviewer proposed reopening the same temporary location with a fresh instance and querying it through the public API. |
| Base and strict journals | Base preparation kept troubleshooting in the change evidence. With the strict registry configured at `Docs/quality-history.md`, the generated task template used the original cause ID and registered repeats on acceptance. The checker rejected an open row without an owner and an accepted repeat missing from the row. Both corrected entries passed under the same cause. |
| Checking prevention | A fresh session linked the subsequent review and the actual failing and passing two-store runs from the original cause's row. It kept the cause open because the repair had been demonstrated only in the separate test fixture. Historical entries stayed intact and the project checker passed. |

The XCTest examples ran through the project's SwiftPM command on macOS. The session behavior checks used Codex and lightweight Markdown. The iOS simulator, Claude Code, OpenSpec and Spec Kit were outside this run.

## Compiler warning gate — 2026-12-10

Exercised the bundled runner on disposable SwiftUI projects with Xcode 27.2. One scheme built only the app. The second built the app and an XCTest target. In each case the project emitted one unused-constant warning, the two strict runs used distinct DerivedData directories with identical source fingerprints, and the corrected strict build passed.

| Check | Observed outcome |
| --- | --- |
| Package | Package validator, 80 harness tests including seven compiler-warning tests, and the SwiftPM integration test passed. The harness suite also passed on system Python 3.9.6. |
| App-only `scripts/build` | Report-only build exited `0` with one source warning (`20261210-141449-ff1adcd2a7`). Strict builds exited `1` with the same warning (`20261210-141456-0087da8f4f`, `20261210-141501-d9dd297348`). The corrected strict build exited `0` (`20261210-141507-2bf863f707`). |
| `scripts/build` with XCTest target | Report-only build exited `0` and reported the test-source warning (`20261210-141750-39a6b5608f`). Strict builds exited `1` (`20261210-141755-3467702b5b`, `20261210-141801-03f4e1cbe5`). The corrected strict build exited `0` with zero source warnings and two nonblocking diagnostics (`20261210-141806-5611c1f2f6`). |
| Configured strict `scripts/verify` | The corrected fixture passed with `warnings.enforced` set to `true` (`20261210-141812-7010bac246`). `build-for-testing` and `test-without-building` shared the run's fresh DerivedData. One XCTest passed and the runner removed its owned simulator. SwiftFormat was stubbed in this fixture. |
