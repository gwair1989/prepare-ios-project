# prepare-ios-project

A self-contained skill for **Codex** and **Claude Code** that prepares an existing iOS Swift/Xcode project for autonomous agent work and spec-driven development.

It discovers the project and installed tools, preserves your folders and architecture, resolves missing decisions, and sets up instructions, documentation, reproducible commands and isolated verification resources.

## What it prepares

Prepared projects include [working practices](assets/project-workflow.md) for clarifying product terms, recording architectural decisions, planning demonstrable tasks, testing observable behavior, reproducing bugs and reviewing against the spec and project conventions. The same guide covers iOS session handoff and follow-up through an existing problem log. The project's own instructions make these practices available in either client.

- A practical `README.md`, compact `AGENTS.md`, and shared CLAUDE link or import wrapper preserving client-specific instructions.
- An engineering profile, small maintained ruleset, scoped audit/migration contract and separate convention-check evidence.
- A saved accessibility policy: MVP defaults keep text fixed and defer accessibility adaptation, with independent feature enablement later and stable identifiers for UI tests. Existing explicit choices are preserved. See [the policy](references/accessibility.md).
- Your chosen architecture, SDD workflow and CI provider. Existing decisions are reused; missing architecture and workflow choices are discussed with you.
- Shared schemes, real test targets and repeatable bootstrap/build/test/verify entry points as needed.
- Separate build artifacts and owned simulators, with a machine lock for participating heavy jobs.
- Honest verification evidence, including failures, skipped checks and remaining questions.

The second skill, [prepare-ios-tests](skills/prepare-ios-tests/SKILL.md), can diagnose slow checks from the project's timings. A request to install the strict regime adds check levels, time budgets, test rules and a problem registry. The runner reports compiler warnings from Xcode builds. The project can opt into a warning gate on `verify`, which builds with fresh DerivedData. Start ordinary preparation with the [base example](assets/harness/config/agent-build.example.json). Only the installation workflow merges [strict settings](assets/harness/config/test-regime.example.json) into the same project config.

`prepare-ios-project` adapts to your repository; it does not impose TCA, OpenSpec or a particular CI provider. MCP servers and plugins are optional capabilities. The included probe and runner use Python's standard library.

## Install

Use one package for both clients. Follow [the host guide](references/hosts.md) for fresh or existing installations, personal or project scope, and discovery checks. Existing installations and local edits are preserved; no duplicate client-specific skill is needed.

In an iOS project, invoke:

```text
Codex: $prepare-ios-project Prepare this project for agent work and SDD.
Claude Code: /prepare-ios-project Prepare this project for agent work and SDD.
```

For the test regime invoke `$prepare-ios-tests` or `/prepare-ios-tests`; Claude Code needs one extra link for it, shown in the host guide.

Both clients use the same SKILL.md and supporting files. Codex UI metadata is optional; installed MCP servers are optional. The skill uses available host tools and CLI fallbacks.

## Workflow

1. Establish the requested scope, then inspect the existing project, instructions, tools and verification gaps.
2. Resolve missing architecture, SDD, product scope and execution choices in short question rounds.
3. Record the change contract using the selected SDD workflow.
4. Prepare documentation and project commands while preserving existing work.
5. Run applicable verification, check resource ownership and record results.
6. Reconcile documentation and hand off the evidence.

Review/documentation-only tasks do not trigger full infrastructure setup. Installation does not execute this workflow. Invoke the skill in the target project to start preparation. The agent operates within its session's permissions; discovery of a tool does not prove that the tool can complete an operation.

## Requirements and optional assets

iOS builds require macOS, a suitable Xcode installation and an available runtime for simulator tests. Python 3 is needed for the bundled helpers; the optional runner uses macOS/POSIX facilities. Other requirements depend on the project's selected workflow.

`scripts/probe.py` performs bounded, read-only discovery. The optional runner, tool installer, example manifest and tests are under `assets/harness/`. Their versions and device selector are examples to reconcile with the target environment, not instructions to change an existing deployment target or dependency lockfile.

```sh
python3 /path/to/prepare-ios-project/scripts/probe.py /path/to/ios-project
```

Participating wrappers serialize heavy jobs for the same user and isolate writable paths. They cannot coordinate tools that bypass the wrappers. Preparing CI configuration does not connect accounts or publish an app.

## Codemagic example

An optional [distribution YAML template](assets/ci/codemagic.example.yaml) retains a supplied workflow with project/account values replaced by named placeholders. Read [the adaptation guide](references/codemagic.md) for required inputs, the unbundled Swift helper, and the distinction between configuration checks and publishing. The skill does not select Codemagic unless the project/user does.

## Maintain and verify this skill

From this repository:

```sh
python3 scripts/validate.py
python3 -m unittest discover -s assets/harness/scripts/tests -v
```

The first command checks portable package metadata, local references, example JSON, read-only discovery and shared-client path fixtures (including relocation and operation without Codex UI metadata). The second exercises the bundled runner's locking, cleanup, failure behavior, check levels, time budgets, compile warnings and refusals. Real Xcode build evidence is recorded in [VALIDATION.md](VALIDATION.md).

On a Mac with Xcode, run `python3 scripts/test_swiftpm.py` to exercise a real Swift package with tests under a custom path. It checks a failing XCTest, the corrected test and a package with an empty test target.

For updates, inspect `git status` and preserve any local customizations, then use `git pull --ff-only` in the installation. A shared Claude Code link sees the same update.

The [validation record](VALIDATION.md) states which checks and client discovery tests were actually performed.

## Format references

- [Codex skills](https://developers.openai.com/codex/skills)
- [Claude Code skills](https://code.claude.com/docs/en/skills)
- [Agent Skills specification](https://agentskills.io/specification)
- [Claude Code memory and imports](https://code.claude.com/docs/en/memory)

For task instructions, see [SKILL.md](SKILL.md). For behavioral evaluation scenarios, see [references/acceptance.md](references/acceptance.md).

## License

[MIT](LICENSE). Copyright (c) 2026 gwair1989.
