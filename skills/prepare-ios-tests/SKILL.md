---
name: prepare-ios-tests
description: Use when the checks of an iOS Swift/Xcode project take longer than its development, when its tests need time budgets or cheaper check levels than one full gate, when problems of agent work need one log format and a registry of causes, or before the first feature of a project prepared for agent work in Codex or Claude Code.
---

# Install the test regime

Install one proven regime as it is: check levels, time budgets, rules on what a test may be, and a problem log with a registry of causes. It was built after a project whose checks took longer than its development.

The regime is **closed**: the same parts, the same rules and the same four decisions in every project. Each part answers a measured loss. What is left out (a nightly run, test selection by diff, automatic retries, a second simulator slot, a report tool, snapshot infrastructure) answers none of them and is one more mechanism to keep working. An idea beyond the regime goes to the owner as a proposal in the handoff and stays out of the repository. When the owner asks for one of them, say at once what the regime does about the same loss, install the regime, and put the request in the handoff as a proposal to decide with the measured numbers.

This skill is one of two in the package `prepare-ios-project` and shares its runner. It is opened through a link, so find the package root from the real path: `realpath <directory of this SKILL.md>/../..`. The runner is `assets/harness/scripts/agent.py` there, its tests are beside it, and the configuration keys are in `assets/harness/config/agent-build.example.json`. A project without `scripts/agent.py` first receives the bundled runner, as `references/ios-harness.md` of the package describes.

## The regime

| Part | Content |
| --- | --- |
| Levels | `preflight`, `test-core`, `test --only`, `quick`, `verify`, `build`, `build-release`. Checks that need no simulator run before the run queues for the machine. |
| One build | `build-for-testing` once, for the architecture of the Mac; the tests run from that build. |
| Budgets | Seconds per package test, unit test and UI test, and for the simulator tests of a run. Over budget is a failed run. |
| Refusals | A command with no output is stopped. The gate does not start beside a simulator it does not own. |
| Rules | Where a test lives, a closed list of UI routes, behaviour instead of appearance, no waiting for time. |
| Working order | The cheapest level that can fail for the change; the gate once, at the handoff. |
| Problem log | Every change records its problems in one format; a registry joins their causes across changes; `preflight` checks both. A repeated cause gets an owner. |

## 1. Measure

Read the project's testing rules, `config/agent-build.json`, the test targets and the runner. Get the time of the gate as it is: seconds per command, tests per target, the seconds of each test ([audit.md](references/audit.md) has the command), and the seconds before the first simulator test (the simulator boot, plus the test command less the sum of its tests). Use the evidence of the newest passed full run of the current sources; when there is none, run the gate once.

Done when you can state those numbers and where they came from.

## 2. Ask the owner once

One round, these four decisions, the recommended answer first. Every other choice has a fixed answer in the regime.

1. **Budgets.** Recommended: the defaults of [test-rules.md](references/test-rules.md). When step 1 shows tests over them: the defaults, reported and not enforced until the list is empty.
2. **UI routes.** Propose the closed list from the product's main flows, as its specification or the owner states them. A UI test the project has that is a route is on the list. The routes and the unit tests together fit the budget of a run. The owner confirms the list.
3. **Local package for pure logic.** Recommended: yes. It edits the project file. In the `project.pbxproj` format the owner makes that link in Xcode; name this one step with the decision.
4. **Release build checked by hand at milestones.** Recommended: yes for a product with milestones.

Save the answers where the project records decisions, such as its engineering profile. Done when all four are recorded with who decided and when.

## 3. Install the levels

- Runner: copy `agent.py` and `tests/test_agent.py` from the package. When the project's copy carries edits of its own (its `git log -- scripts/agent.py` shows them), port them onto the new runner and keep both sets of tests. An edit that contradicts the regime is left out and named in the handoff.
- Configuration: `unit_test_targets` and `ui_test_targets` in place of `test_targets`, then `budgets`, `stall_seconds`, `foreign_simulator_wait_seconds`, and `packages` when there is a package. The project's other keys stay.
- Entry points: `scripts/preflight` and `scripts/quick`, with `scripts/test-core` for a package and `scripts/build-release` for the Release check. Each is a copy of the project's `scripts/verify` with its own level in place of `verify`, and passes its arguments on to the runner. `scripts/build`, `scripts/test` and `scripts/verify` stay; make sure `scripts/test` passes `--only` on.
- The package, when the owner agreed: [local-package.md](references/local-package.md).
- Problem log, by [problem-log.md](references/problem-log.md): copy `check_problems.py` and `tests/test_check_problems.py` beside the runner, add `problem_log` to the configuration, and create the registry. Changes whose logs predate the format go to `legacy`, and their causes into the registry.

Done when `python3 -m unittest discover -s scripts/tests` passes, `python3 scripts/check_problems.py` prints `problem logs ok`, and every level has its entry point.

## 4. Write the rules

Write the five sections of [test-rules.md](references/test-rules.md) into the project's testing document, and the commands into its agent entry point and wherever else the project lists its commands. Write the entry format of [problem-log.md](references/problem-log.md) where the project describes a change's verification file, the registration step where it describes accepting a change, and a pointer to the registry into its agent entry point. A rule of the project that the regime replaces, such as the full gate after every edit, is removed. A rule that existing tests still need stays, marked as theirs.

Done when each section and the problem-log rules are there with the project's names and values, and each rule has one home.

## 5. Report on the tests the project has

Existing tests stay as they are, in place and unchanged: what they need is the owner's decision. Your work on them is the report of [audit.md](references/audit.md).

Done when every test over a budget and every test that breaks a rule is in the report with a proposed home. A project with no such test says so in one line of the handoff.

## 6. Prove it

1. The runner's tests pass.
2. A temporary slow test shows that a budget violation is caught and named in the mode the project is in: a failed run when budgets are enforced, the warning when they are not. Use the cheapest level that runs it. Remove the test.
3. A temporary change folder whose log has an entry without its `- Cost:` line fails `scripts/preflight` at the step `problems`. Remove it.
4. Each installed level passed once on the final sources: `scripts/test` with `--only` for one fast suite, and `scripts/verify` last. That passed `scripts/verify` is the gate of this change; it runs again only after a failure is fixed.
5. In a project with tests over a budget, `budget_violations` of that run names the tests of the report.

Done when line 1 has its test count and lines 2 to 4 a run id for each run. A check that did not run is reported as not run.

## Handoff

The final message has these parts, in this order:

1. The gate before and after, in seconds, per command.
2. The levels installed, and the problem log: the registry's path, the causes listed from earlier logs, the `legacy` changes.
3. The four decisions.
4. The report on existing tests: counts per rule, and the link. While tests are over a budget, also this: the gate stays as long as they are until the owner acts on the report.
5. What was not verified.
6. Proposals beyond the regime, if any.
