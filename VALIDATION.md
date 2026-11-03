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
