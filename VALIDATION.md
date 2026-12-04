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
