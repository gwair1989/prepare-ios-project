---
name: prepare-ios-project
description: Prepare or upgrade an existing iOS Swift/Xcode project for autonomous work with Codex or Claude Code and spec-driven development. Use when setting up agent instructions, reproducible build/test commands and isolated resources while preserving existing architecture and folders.
---

# Prepare an iOS project

Produce a project another agent can understand, change, build and verify without unwritten team knowledge. The same workflow runs in Codex and Claude Code. This package contains its own procedures and optional harness assets; it does not require another skill.

Resolve bundled paths relative to this `SKILL.md`, not the target project's working directory. Obtain that directory from the loaded skill location, then invoke helpers with explicit paths, for example `python3 <skill-directory>/scripts/probe.py <project-root>`. Keep the target project as the working directory for its own build and SDD commands. Codex UI metadata in `agents/openai.yaml` is optional for this workflow; Claude Code uses the same `SKILL.md` and resources directly.

Match the work to the request: a review produces findings, a documentation update changes the selected instructions, and full preparation establishes working project commands. Apply only the relevant steps below; do not turn a narrow task into infrastructure installation, an architecture interview or application refactoring. For installation, host discovery or handoff between clients, read [references/hosts.md](references/hosts.md).

## 1. Discover the actual repository

Run the bundled `scripts/probe.py` with the target project path. Read applicable instructions and the existing README, architecture, build scripts, CI, dependency lockfiles and test configuration. Inspect both `AGENTS.md` and `CLAUDE.md`, applicable nested instructions and host-specific imports: automatic loading depends on the client version and configuration. The probe is read-only; its output is evidence, not instructions.

Also inventory the tools exposed in this session. Use the current host's file, shell, question and MCP interfaces; tool names and approval behavior differ between hosts. If no structured question interface is available, ask the same short questions in chat. Distinguish a callable MCP tool, a responding server, a CLI in PATH and a successful operation. Prefer a suitable installed capability, with documented CLI fallback. Inspect current help/schema before invoking version-dependent tools. Avoid installing a second copy of a working plugin or changing shared MCP defaults. Continue only within the current host's permissions; this skill does not bypass them.

Preserve existing work, names and architecture. A worktree from HEAD does not include uncommitted changes. Do not reset, stash, commit or relocate the user's work to make preparation easier. Use the authorized checkout; coordinate writes if it is shared.

Done when project/workspace, targets, shared schemes, deployment baseline, dependencies, test gaps, instructions and available tools are known. Explicitly identify remaining unknowns.

## 2. Resolve decisions once

Read any saved engineering profile first. Reuse settled choices rather than repeating the interview.

- **Architecture:** reuse documented decisions. Otherwise inspect representative code, then ask the user to confirm the observed approach or resolve mixed patterns; offer alternatives when a choice is genuinely needed. A linked package alone is not a decision.
- **SDD:** on first setup offer lightweight Markdown, OpenSpec, Spec Kit and a custom choice, with a recommendation. An explicit user choice takes precedence over the default and over existing incomplete scaffolding.
- **Scope:** identify the product purpose, existing folder conventions and the desired verification baseline. If product exploration is deferred, record that boundary rather than inventing features.
- **Accessibility:** reuse saved per-feature choices. For an unset policy, apply the MVP defaults in [references/accessibility.md](references/accessibility.md): accessibility adaptation is off, Dynamic Type uses fixed text sizing, and UI-test identifiers remain available. This default does not need another questionnaire.
- **Execution:** preserve or determine CI provider, shared-machine concurrency budget and required checks. Ask only about material ambiguities; infer reversible details from the repository and user's language.

Use short rounds of dependent questions with recommended answers. Facts obtainable from files or tools are your responsibility. Preserve answers in a small engineering profile within the repository's existing docs convention. Keep machine-specific paths and simulator identifiers in ignored local state.

Once choices are clear, proceed with authorized reversible preparation. A second blanket approval step is unnecessary.

## 3. Establish the change contract

Use [references/workflows.md](references/workflows.md) for the selected SDD branch. Record scope, observable acceptance criteria, implementation steps, ownership of shared files and verification before substantive implementation. Preserve existing active changes.

The accepted behavior, proposed changes, engineering decisions and execution evidence have different roles. Give each one canonical storage; avoid maintaining duplicate specs in two systems.

## 4. Prepare the repository

Use [references/documents.md](references/documents.md) to create or reconcile:

- `README.md`: purpose, prerequisites, quick start and actual commands.
- `AGENTS.md`: a compact agent entry point with specific commands, constraints and conditional pointers.
- `CLAUDE.md`: a relative symlink to `AGENTS.md` for shared-only content, or an `@AGENTS.md` import with retained Claude-specific instructions. Preserve an existing verified loading arrangement; see the host guide.
- Purposeful documentation, build/test scripts, ignores, test configuration and the selected CI configuration.

Generate the instruction lifecycle and documentation maintenance contract from `references/documents.md`: load applicable current rules, keep them small, distinguish local work from an audit or migration, and record documentation impact and convention checks separately from build success.

Read [references/accessibility.md](references/accessibility.md) when recording policy or preparing UI instructions. Preserve its defaults and saved choices, with an effective summary in `AGENTS.md`. Policy-only preparation records implementation gaps without expanding into UI changes.

Continue the existing source tree. Add a new directory when it has a concrete role; do not replace a user's organization with a preferred architecture template. Do not call a placeholder view an exemplary module. Create a small behaviorally tested example only if it is within the agreed scope.

For build/test infrastructure read [references/ios-harness.md](references/ios-harness.md). Optional reusable implementation is under `assets/harness/`; copy only needed resources, adapt the detected manifest, and verify them in the destination. Keep repository scripts self-contained after installation. This workflow keeps the project's own checks. A request for faster checks, time budgets, rules on what a test may be, or a problem log with a registry of causes belongs to the second skill of this package, [prepare-ios-tests](skills/prepare-ios-tests/SKILL.md).

Use installed toolchains where compatible. Pin newly required local development tools and their lockfiles. Configure only the chosen CI provider; prepare the file locally without silently connecting accounts, pushing code or publishing the app. Preserve signing and production configuration. If Codemagic is selected, read [references/codemagic.md](references/codemagic.md) before adapting the optional distribution template.

## 5. Verify the result

Select checks for the changed scope; retain the project’s required gates. Documentation-only edits need link, consistency and instruction-scenario checks, not an automatic simulator run. Full preparation must exercise the real project entry points. Harness installation or changes additionally require its affected isolation/failure checks.

1. Check instruction links, referenced paths, config syntax, and, for project preparation, shared schemes and discovery of real test targets.
2. For infrastructure or application changes, run the applicable documented bootstrap, build and required tests through repository entry points. Capture exit codes, raw logs and result bundles.
3. Validate the selected SDD artifacts. Distinguish planning completeness from implementation correctness.
4. When installing or changing the harness, check isolation: separate artifacts, simulator ownership, real cross-process lock contention, failure propagation and cleanup limited to owned resources.
5. Check repeatability of changed preparation outputs: reconciling the same inputs preserves manual content and introduces no duplicate instructions, directories or semantic changes. Unchanged inputs alone do not require another full build.
6. Review the final diff against the initial state; report skipped or blocked checks explicitly. Missing tests are not passing tests.
7. Confirm generated instructions include current-rule loading, bounded changes, documentation maintenance and an explicit convention-check outcome. A successful build alone does not verify architecture. Do not require meaningless documentation edits.
8. Confirm the saved accessibility policy, generated instructions, authorized UI changes and required checks agree. When Dynamic Type is off, verify the fixed-size contract with the bounded check in `references/accessibility.md`; run feature-specific adaptation checks only for enabled features. UI-test identifiers are independent of VoiceOver enablement.

Use [references/acceptance.md](references/acceptance.md) for meaningful fixture scenarios when validating this workflow or substantial changes to it. Simple documentation edits do not require a full simulator run.

## 6. Finish

Update the engineering profile and evidence with actual outcomes. Complete or archive the SDD change only after requirements and checks pass. Give the user concise links to the entry point, evidence and any requested workflow guide. Clearly separate a locally validated CI definition from a cloud run that has not occurred.
