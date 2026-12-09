# One package for Codex and Claude Code

Use this guide for installation, discovery or switching clients. The workflow itself stays in `SKILL.md`; do not maintain separate Codex and Claude versions.

## Install or expose the package

| Client | Personal location | Project location | Explicit invocation |
| --- | --- | --- | --- |
| Codex | `~/.agents/skills/prepare-ios-project/` | `.agents/skills/prepare-ios-project/` | `$prepare-ios-project` |
| Claude Code | `~/.claude/skills/prepare-ios-project/` | `.claude/skills/prepare-ios-project/` | `/prepare-ios-project` |

Preserve an existing installation, including a discovered legacy path. Do not clone a second same-named copy just to move to the locations above. Use one real package and expose it to the other client with a symlink. Both clients support symlinked skill directories. This is separate from linking the target project's AGENTS and CLAUDE files. Sources: [Codex skills](https://developers.openai.com/codex/skills), [Claude Code skills](https://code.claude.com/docs/en/skills).

For a fresh personal installation with neither destination present:

```sh
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills"
git clone https://github.com/gwair1989/prepare-ios-project.git "$HOME/.agents/skills/prepare-ios-project"
ln -s "$HOME/.agents/skills/prepare-ios-project" "$HOME/.claude/skills/prepare-ios-project"
```

The package holds a second skill, `prepare-ios-tests`, in `skills/prepare-ios-tests/`. Codex finds it through the package entry and needs nothing more. Claude Code lists a skill only as a top-level entry of its skills directory, so give that folder its own entry there:

```sh
ln -s "$HOME/.agents/skills/prepare-ios-project/skills/prepare-ios-tests" "$HOME/.claude/skills/prepare-ios-tests"
```

Link the folder; do not copy it out of the package. The second skill finds the shared runner from its real path, two folders up. Invoke it as `$prepare-ios-tests` or `/prepare-ios-tests`. Observed with Codex CLI 0.169.0 and Claude Code 2.1.289; a same link in the Codex directory is harmless, the skill is still listed once.

If the package already lives elsewhere, point the missing client entry at that directory. Inspect existing destinations first; never use a force replacement. For repository-scoped installation, keep the package inside the repository and use a relative link from the other client's skill directory. Verify the link after moving the checkout. If symlinks cannot be preserved, install the same pinned package revision in both locations and update them together.

## Run the shared workflow

The package uses plain `name` and `description` frontmatter. `agents/openai.yaml` supplies optional Codex UI metadata; Claude Code does not need it. The workflow does not depend on Claude-specific substitutions, slash commands from other packages, MCP tool names or permission overrides.

Obtain the loaded package path from the active client, then resolve its scripts, references and assets from there. Keep the target project as the working directory for its own commands. Use callable tools actually exposed in the session; use installed CLI fallbacks and ordinary chat questions when necessary.

Store durable decisions and verification in the project, so a handoff to another client does not require the earlier conversation. Reuse those decisions and inspect current changes before continuing.

## Project instruction loading

Keep common policy in AGENTS. A relative CLAUDE symlink works for shared-only content; a CLAUDE file importing `@AGENTS.md` preserves additional Claude-specific instructions. Edit AGENTS directly when CLAUDE is a symlink.

Some Claude Code configurations read AGENTS natively; others select CLAUDE instead. Do not assume both files load automatically or change user-wide settings to force it. Preserve a verified arrangement, and inspect applicable nested files and imports. See [Claude Code project memory](https://code.claude.com/docs/en/memory).

## Verify at three levels

1. Package: metadata, references, relative paths and fixtures pass `scripts/validate.py`.
2. Discovery: in each installed client, inspect its skill list and confirm the loaded path is this package, not another same-named installation. Each skill of the package appears once. Use current client help; restart/reload if necessary. Record client versions and observed results separately.
3. Behavior: in an isolated project, exercise an authorized preparation scenario from [acceptance.md](acceptance.md) in each client. Record actual changes and checks. Discovery alone is not a successful preparation, iOS build or cloud run.

If a client or its authenticated execution is unavailable, report that check as not run rather than implying cross-client end-to-end validation.
