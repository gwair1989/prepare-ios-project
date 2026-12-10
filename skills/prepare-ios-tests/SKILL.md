---
name: prepare-ios-tests
description: Diagnose slow verification in a Swift/Xcode project, or install the requested iOS test regime with check levels, time budgets and a problem registry.
---

# Diagnose slow checks or install the iOS test regime

For a diagnosis, inspect the existing CI command, test plan and run evidence using step 1. Report the measured costs, their causes and gaps in the evidence. Finish with the findings. If measurements are missing, use an authorized existing check to obtain them.

For an installation, follow the steps below. The regime includes the levels, budgets, test rules and problem registry. Reuse agreed decisions and raise any conflict with a direct request before applying a conflicting rule.

Resolve the package root two folders above this skill's real directory. The shared runner and tests live in `assets/harness/scripts/`. For a project without the runner, adapt the [base configuration](../../assets/harness/config/agent-build.example.json) using the [harness guide](../../references/ios-harness.md).

## The regime

| Part | Content |
| --- | --- |
| Levels | `preflight`, `test-core`, `test --only`, `quick`, `verify`, `build`, `build-release`. Checks that need no simulator run before the run queues for the machine. |
| One build | `build-for-testing` once, for the architecture of the Mac; the tests run from that build. |
| Budgets | Seconds per package test, unit test and UI test, and for the simulator tests of a run. Over budget is a failed run. |
| Compiler warnings | Xcode builds report warnings. The owner can enable strict `verify` to build with fresh DerivedData and fail on warnings in the project's compiled sources. |
| Refusals | A command with no output is stopped. The gate does not start beside a simulator it does not own. |
| Rules | Where a test lives, a closed list of UI routes, behaviour instead of appearance, no waiting for time. |
| Working order | The cheapest level that can fail for the change; the gate once, at the handoff. |
| Problem log | Every change records its problems in one format; a registry joins their causes across changes; `preflight` checks both. A repeated cause gets an owner. |

## 1. Measure

Read the project's testing rules, `config/agent-build.json`, the test targets and the runner. Get the time of the gate as it is: seconds per command, tests per target, the seconds of each test ([audit.md](references/audit.md) has the command), and the seconds before the first simulator test (the simulator boot, plus the test command less the sum of its tests). Use the evidence of the newest passed full run of the current sources; when there is none, run the gate once.

Done when you can state those numbers and where they came from.

## 2. Ask the owner once

Read the engineering profile first. Reuse the recorded values. Ask about the remaining decisions together and give the recommended answer first.

1. **Budgets.** Recommended: the defaults of [test-rules.md](references/test-rules.md). When step 1 shows tests over them: the defaults, reported and not enforced until the list is empty.
2. **UI routes.** Propose the closed list from the product's main flows, as its specification or the owner states them. A UI test the project has that is a route is on the list. The routes and the unit tests together fit the budget of a run. The owner confirms the list.
3. **Local package for pure logic.** Recommended: yes. It edits the project file. In the `project.pbxproj` format the owner makes that link in Xcode; name this one step with the decision.
4. **Release build checked by hand at milestones.** Recommended: yes for a product with milestones.
5. **Compiler warnings.** For a new opt-in, recommend enforcing on `verify` once a fresh build of the selected scheme reports zero source warnings. Ask whether to enable enforcement when that baseline is clean. Start in report-only mode while warnings remain or the baseline is unknown.

Save the answers where the project records decisions, such as its engineering profile. Done when all five are recorded with who decided and when.

## 3. Install the levels

- Runner: copy `agent.py` and `tests/test_agent.py` from the package. When the project's copy carries edits of its own (its `git log -- scripts/agent.py` shows them), port them onto the new runner and keep both sets of tests. Resolve conflicting local behavior with the owner before replacing it.
- Merge the [strict example settings](../../assets/harness/config/test-regime.example.json) into the single project `config/agent-build.json`. Classify all existing test targets as unit or UI before replacing `test_targets`. Apply the agreed budgets, compiler warning policy and journal paths. Retain the CI test plan and add `packages` for selected local packages. Write `warnings.enforced` as `false` while an agreed transition depends on the baseline in step 5. Preserve previously agreed settings on reruns.
- Add `scripts/preflight` and `scripts/quick`, plus `scripts/test-core` for a package and `scripts/build-release` for the Release check. Each passes its arguments to the runner. Keep the project's `scripts/build`, `scripts/test` and `scripts/verify` entry points and ensure they forward arguments such as `--only` and `--strict-warnings`.
- The package, when the owner agreed: [local-package.md](references/local-package.md).
- Problem log, by [problem-log.md](references/problem-log.md): copy `check_problems.py` and `tests/test_check_problems.py` beside the runner, add `problem_log` to the configuration, and create the registry. Changes whose logs predate the format go to `legacy`, and their causes into the registry.

Done when `python3 -m unittest discover -s scripts/tests` passes, `python3 scripts/check_problems.py` prints `problem logs ok`, and every level has its entry point.

## 4. Write the rules

Write the five sections of [test-rules.md](references/test-rules.md) into the project's testing document, and the commands into its agent entry point and wherever else the project lists its commands. Write the entry format of [problem-log.md](references/problem-log.md) where the project describes a change's verification file, the registration step where it describes accepting a change, and a pointer to the registry into its agent entry point. A rule of the project that the regime replaces, such as the full gate after every edit, is removed. A rule that existing tests still need stays, marked as theirs.

Done when each section and the problem-log rules are there with the project's names and values, and each rule has one home.

## 5. Report on existing tests and compiler warnings

Existing tests stay as they are, in place and unchanged: what they need is the owner's decision. Your work on them is the report of [audit.md](references/audit.md).

Measure the warning baseline with the installed runner using [audit.md](references/audit.md#compiler-warnings). Apply the owner's decision based on the result and record the mode in the testing document.

Done when the report names the tests that break a rule or exceed a budget and proposes a home for each. Include the warning count and its run ID or explain why the baseline is unknown.

## 6. Prove it

1. The runner's tests pass.
2. A temporary slow test shows that a budget violation is caught and named in the mode the project is in: a failed run when budgets are enforced, the warning when they are not. Use the cheapest level that runs it. Remove the test.
3. A temporary change folder whose log has an entry without its `- Cost:` line fails `scripts/preflight` at the step `problems`. Remove it.
4. Each installed level passed once on the final sources: `scripts/test` with `--only` for one fast suite, and `scripts/verify` last. That passed `scripts/verify` is the gate of this change; it runs again only after a failure is fixed.
5. In a project with tests over a budget, `budget_violations` of that run names the tests of the report.
6. Check the compiler-warning decision against the fresh baseline and the final `verify` manifest. If enforcement is on, that run uses fresh DerivedData and records `warnings.enforced: true` with no source warnings. If report-only mode is on, the final run records `warnings.enforced: false`.

Done when line 1 has its test count and lines 2 to 4 a run id for each run. A check that did not run is reported as not run.

## Handoff

The final message has these parts, in this order:

1. The gate before and after, in seconds, per command.
2. The levels installed, and the problem log: the registry's path, the causes listed from earlier logs, the `legacy` changes.
3. The five decisions, including the compiler warning mode.
4. The report on existing tests, with counts per rule and a link. Include the compiler warning baseline and its run ID. While tests are over budget, state that the full gate still runs them.
5. What was not verified.
6. Proposals beyond the regime, if any.
