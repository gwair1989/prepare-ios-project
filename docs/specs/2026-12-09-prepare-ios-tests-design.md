# Design: `prepare-ios-tests`, a second skill of this package

Status: approved by the owner on 2026-12-09. Implemented on the branch `feature/prepare-ios-tests`.

## Problem

In one project of the owner the checks took longer than the development: three weeks of estimated work became six. The causes were tests that rendered screens, 82 minutes of UI tests, three compilations per run and a full gate after every edit. A regime that prevents this was built and verified in a second project before its first feature. This design makes that regime installable in any project.

`prepare-ios-project` cannot carry it. That skill adapts to a repository and states that it imposes no profile names and no classifier. The test regime is the opposite: fixed levels, numeric time budgets and rules on what a test may be. The trigger differs too: a prepared project whose checks are slow, not an unprepared project. So the regime is a second skill with its own name.

## Decisions of the owner

| Question | Decision |
| --- | --- |
| Where the skill lives | A subfolder of this repository: `skills/prepare-ios-tests/`. One repository, one version, one runner. |
| Which projects | New and existing. In a project with tests the skill measures them and reports what breaks the rules. It does not rewrite or move a test. |

## Layout

```
SKILL.md                         prepare-ios-project, one added pointer
assets/harness/                  the runner, one copy for both skills
skills/prepare-ios-tests/
  SKILL.md
  agents/openai.yaml             optional Codex UI metadata
  references/test-rules.md       the rules a project receives
  references/audit.md            measuring the tests a project already has
  references/local-package.md    a local Swift package for pure logic
```

The two clients differ, as their skill lists showed in a test project. Codex CLI 0.169.0 finds a `SKILL.md` nested inside the package and lists it once, with or without a link of its own. Claude Code 2.1.289 lists a skill only as a top-level entry of a skills directory. So installation adds one link, in the Claude Code directory, to `skills/prepare-ios-tests`.

The skill is reached through that link, and the runner is two folders above the skill. The skill resolves the real path of its own folder before it goes up; `scripts/validate.py` checks this in a fixture, including after the installation is moved.

## The runner

The bundled runner gains what the second project added to its copy:

- Levels: `preflight`, `test-core`, `build`, `build-release`, `test --only`, `quick`, `verify`. Format, lint, harness tests, the SDD check and package tests run before the run queues for the machine slot.
- One `build-for-testing` for the architecture of the host, then `test-without-building`.
- Time budgets per test and for the simulator tests of a run; the slowest tests go to the manifest.
- A command with no output for `stall_seconds` is stopped as `stalled`; the log formatter has a time limit.
- `verify` refuses to start beside a simulator the run does not own; `test` and `quick` record it.
- Local Swift packages listed in `packages` are built and tested on the Mac.

Three things are new in this package:

- **Old configurations keep working.** `test_targets` is still read: `verify` and `test` run those targets. `quick` needs the split into `unit_test_targets` and `ui_test_targets` and says so. A configuration without `budgets` has no budget check; one without `packages` has no package step; one without `foreign_simulator_wait_seconds` records foreign simulators and runs, as before. `build` of a project with no test targets is a plain build.
- **Budgets can report without failing.** With `"enforced": false` in `budgets`, a run prints and records every violation and still passes. A project that already has slow tests starts in this mode, or its gate would be red from the first run. The owner turns enforcement on when the list is empty.
- **`test-core` with no package fails.** A level that ran nothing does not pass.

## What the skill does in a project

1. Find the runner and the test targets; read the rules the project already has. A project without the runner is prepared with `prepare-ios-project` first.
2. Measure: one run of the current gate, the seconds of each command, the slowest tests.
3. Ask the owner once, each question with a recommended answer, and save the answers in the engineering profile: the budget values, the closed list of UI routes, whether pure logic gets a local package, whether a Release build is checked by hand at milestones.
4. Install the levels: the runner, its tests, the entry points and the configuration keys.
5. Write the rules from `references/test-rules.md` into the project's testing document and its agent entry point.
6. In a project with tests: report the ones that break the rules, by `references/audit.md`. When tests are over a budget, budgets start with `"enforced": false`.
7. Verify: the runner's tests, one run of every level, and a probe test that proves a budget violation is caught. Record the run ids.

## Not in scope

- Rewriting, moving or deleting tests of a project.
- Roles of several agents (who dispatches, who reviews).
- Connecting a CI provider.
- Snapshot or mutation testing infrastructure.
- A second simulator slot or running simulator tests in parallel.

## Verification of this change

| Level | Check |
| --- | --- |
| Runner | Its unit tests; each added behaviour is written test-first. |
| Package | `scripts/validate.py` for both skills: metadata, links, the path from a linked skill to the shared runner, relocation. |
| Instructions | A baseline scenario without the skill and the same scenario with it, for a new project and for a project with slow tests. |
| Discovery | Each client lists `prepare-ios-tests` once: Codex through the package entry, Claude Code through its link. |
| Behaviour | The regime was built and run in one real project before this change. A run of this skill in a project is recorded when it happens. |

## Risks

- The branch for a project with existing tests is proven only on a described scenario and a synthetic configuration.
- The entry for a local package is verified for the JSON project format of Xcode 27. For `project.pbxproj` the skill gives the steps in Xcode and verifies the result with a build; it does not edit that file by hand.
- A later client version may find skills differently. The discovery check of the host guide shows a missing or a doubled entry.
