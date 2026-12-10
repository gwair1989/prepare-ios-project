# Reproducible iOS commands and resource ownership

## Discovery and configuration

The probe reports build inputs and nested instructions separately from the limited list of context files. Inspect its omitted-file count, depth limits and unreadable paths before treating the inventory as complete. Workspaces embedded inside project bundles have a separate list.

Inspect the project/workspace, effective scheme, shared scheme file, test targets, test plan, deployment minimum, package lockfiles and Xcode version. Do not equate a Tests directory with a runnable test target. Do not infer architecture from imports alone.

Filesystem-synchronized Xcode groups can include documentation or directory markers as resources. If retaining empty directories with markers, exclude those markers from target membership; repeated filenames can cause duplicate bundle outputs. For app-hosted unit tests inspect the framework's official example: linking the same SwiftPM product independently into app and test targets may change dynamic linkage or duplicate symbols. Verify the actual test build instead of assuming the app build covers it.

The [base manifest](../assets/harness/config/agent-build.example.json) configures the shared Python runner. Use the real project or workspace, shared scheme, configuration, deployment minimum, device selector and targets. A single `test_targets` list or separate `unit_test_targets` and `ui_test_targets` are supported. When CI passes `-testPlan`, set `test_plan` to that exact name. The runner selects it for both build-for-testing and test-without-building and records it in the run manifest. Omitting the key uses the scheme default.

Optional `packages` run on the Mac. SwiftPM describes the test targets and their sources, including custom paths. XCTest runs with one worker to produce its xUnit report alongside Swift Testing results. Keep any configured `spec_command`, `sdd` and `formatter_timeout_seconds` that the project uses.

The [strict settings](../assets/harness/config/test-regime.example.json) are merged into the same project manifest only when installing the test regime. They set per-test and simulator-run budgets, a silence timeout, a foreign-simulator wait and the problem registry. Base preparation preserves existing values. The command timeout applies in both modes. A configured foreign-simulator wait or a one-run `IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS` override makes `verify` wait and then refuse. Without a wait it records other booted simulators and proceeds. A missing test duration is recorded by name and counts as an unverified budget for its test kind. The configured enforcement decides whether this fails the run.

Provide discoverable commands for prerequisite checks, bootstrap, build, tests and verification; retain existing names and wrappers when they cover these roles. Keep a single implementation used by local work and CI. If an existing runner already provides the required behavior, adapt it instead of introducing a competing one.

The example manifest is illustrative: replace every Example path and inspect device/runtime availability. For a workspace replace `project` with `workspace`; retain the actual `scheme_path` even when the shared scheme lives inside a project. The runner requires a Git checkout and records `unborn` when there is no HEAD; never make a commit merely to satisfy a template. It runs SwiftFormat and SwiftLint with repository-owned configuration, and Python tests from `scripts/tests`. Generate those configs and entry points from existing conventions. Optional `install_tools.py` and `tool-downloads.json` provide pinned Apple Silicon downloads; verify release metadata when changing versions. Export `.agent-local/tools/bin` in the entry points before invoking installed tools. Ignore `.agent-local/`.

Choose an available simulator device type and runtime during setup/run. Commit a portable selector; record actual UDIDs only in local state. Compile-only builds can target a generic simulator and do not need Simulator.app.

## Isolation

- Separate worktree/branch per independent editing task. If operating in a dirty authorized checkout, preserve its working state rather than pretending a new HEAD checkout is equivalent.
- Namespace DerivedData and writable SwiftPM checkouts by checkout and toolchain; concurrent writers need separate paths or a lock. Reuse a compatible owned cache under the existing lock; use a fresh cache for a stated diagnostic or isolation need.
- Give logs, xcresult and other artifacts a unique run ID.
- Create a dedicated simulator or use a real atomic lease. A name or a text note is not a lease. A global active MCP profile may be shared; verify scope before relying on it.
- Serialize or bound heavy jobs with a machine-level mechanism shared by participating wrappers. Python `fcntl.flock` works on macOS; keep its inode rather than deleting the lock file after release. Kernel locks release after crashes. Set a bounded waiting policy and avoid killing an owner.
- Clean only recorded owned IDs/paths. Never use shutdown/erase-all, global process killing or global DerivedData deletion.
- Preserve evidence after failures. Before deleting temporary resources, including successful-run caches or worktrees, save required logs, result bundles and artifacts outside them and verify the handoff links still work. Failed preservation blocks deletion. A SIGKILL or power failure cannot run cleanup; leave ownership metadata and require inspection before removing an orphan.

The default bundled runner permits one `xcodebuild` invocation at a time across participating repositories for the same user; format, lint, runner tests and package tests run outside that lock. Scripts outside the protocol are not controlled. Isolated storage is necessary even if execution is serialized.

## Tests and build output

Select existing checks by changed behavior, dependencies and risk, not file count alone. Run applicable cheap checks before heavy jobs when independent. Record why the chosen suites cover the change, including affected neighboring flows. Preserve required project gates; do not add a full rerun solely because a sufficient scoped run passed. Reuse the project's commands without imposing new profile names or a classifier. The bundled runner also has cheaper levels and time budgets; installing them as a regime, on the owner's request, is the work of [prepare-ios-tests](../skills/prepare-ios-tests/SKILL.md).

Use behavior tests at stable boundaries. For TCA, test state transitions/effects with injected clients. Isolate defaults suites, files, clocks, UUIDs and service doubles. Add a small UI smoke only for a meaningful agreed user flow. Swift Testing parallelism inside one process is distinct from Xcode workers and separate agents.

For a new or changed test, identify the defect that would make it fail. Do not weaken existing assertions to obtain a pass. When repairing a test helper or suspected false-positive check, demonstrate that a controlled fault is detected. Ordinary tests do not require mutation-testing infrastructure; reversible cosmetic edits do not need tests solely to satisfy this rule.

Scope UI checks to the saved [accessibility policy](accessibility.md). UI automation keeps stable, nonlocalized accessibility identifiers even when VoiceOver adaptation is off. For Dynamic Type off, use the bounded fixed-size check; optional audits and accessibility device/text-size matrices become required only for their enabled features.

Keep raw xcodebuild output and its actual status. xcbeautify is presentation; it cannot turn a failed build green. Save xcresult, inspect a nonzero executed test count and report skipped/failed required tests. Record the tested revision and a fingerprint when the checkout is dirty. Re-run if relevant inputs change during verification.

The runner scans the raw `build`, `build-for-testing` or `build-release` log. The manifest records `warnings.enforced`, `warnings.log`, and the distinct diagnostics in `warnings.source` and `warnings.other`. A source diagnostic has a recognized Swift or C-family source location resolved inside the checkout and outside `.agent-local`. Dependency, SDK and tool warnings go to `warnings.other`. Ordinary builds report diagnostics from that invocation and reuse DerivedData. An incremental build can skip files with existing warnings.

Set `"warnings": {"enforced": true}` in `config/agent-build.json` to make `verify` fail on warnings in project sources. For a single strict run, pass `--strict-warnings` to `scripts/build`, `scripts/build-release`, `scripts/test`, `scripts/quick` or `scripts/verify` when the project provides that command. Pass the wrapper's arguments through to `agent.py`. Every strict run uses a fresh `DerivedData` directory in its run folder and can reuse the checkout's SwiftPM downloads. The simulator test command uses the same DerivedData as its build. Keep this directory while you need its build products, then apply the project's owned-artifact cleanup policy.

If the runner cannot scan the log, the manifest records `warnings.error` in place of diagnostic lists. Strict mode fails in that case. A failing Xcode invocation retains its original failure. The scope is the selected scheme and configuration for iOS Simulator. The `test-core` level and host-only SwiftPM diagnostics are outside the gate.

Read the result summary and a focused failure excerpt before opening full logs. Before repeating a failed command, compare the symptom with previous evidence. Distinguish a workaround from a verified fix. Record recurring confirmed issues as symptom, cause or explicit hypothesis, remedy and regression command in the existing troubleshooting section; create a separate document only when its recurring content warrants one. If the cause is external, record the blocker and the condition for retry instead of presenting repeated attempts as a fix.

Preserve signing configuration. Command-local simulator signing overrides are sufficient for ordinary simulator checks. If a locked dependency's macro requires trust, investigate the exact error and use an explicit documented, command-scoped policy; avoid changing global Xcode validation preferences.

## CI

Use only the selected provider. Pin a documented Xcode image compatible with the project format. Install required missing tooling in an owned directory with pinned versions and integrity checks; reuse compatible installed binaries. Call the same repository verify command and upload raw logs/xcresult even on failure. Only label a file JUnit when valid JUnit XML is actually produced.

Preparing CI YAML is different from connecting a repository, provisioning credentials, publishing an app or observing a remote run. Report this distinction accurately.

For a selected Codemagic distribution workflow, see [codemagic.md](codemagic.md). An IPA/TestFlight pipeline does not replace test or architecture verification.
