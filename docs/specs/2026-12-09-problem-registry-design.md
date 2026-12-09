# Design: a problem log and a registry of causes in `prepare-ios-tests`

Status: requested by the owner on 2026-12-09, after the same part was built in RoseBeat (change 0023 there).

## Problem

Agents recorded their problems in each change's verification file, in free text. In RoseBeat the first executor log missed most of the fields needed to act on it (no id, no run id, no cost, no prevention with an owner), and a cause that repeats across changes could be found only by rereading every log. The owner asked that a project prepared for agent work receive the log format, the registry and its check from the start, as the test regime does.

## Decision

The part joins the closed regime of `prepare-ios-tests` as its seventh row, with no owner decision of its own: its format and rules are fixed like the other parts.

| Piece | Where |
| --- | --- |
| Entry format, categories, registry template, registration rule, configuration | `skills/prepare-ios-tests/references/problem-log.md` |
| The check | `assets/harness/scripts/check_problems.py`, standard library, with `tests/test_check_problems.py` |
| The step | `agent.py` preflight runs it as `problems` when `problem_log` is configured |
| Install and prove | `skills/prepare-ios-tests/SKILL.md`, steps 3, 4 and 6, and the handoff |

Departures from the RoseBeat original, each to fit other projects:

- The check is a script of its own and is configured in `config/agent-build.json`, not a part of a project's documentation check.
- Change folders come from a glob or a list of globs. The id prefix is the leading number of a folder, else its name; a date prefix of an archived folder is dropped. This covers lightweight Markdown, Spec Kit's numbered `specs/` folders and OpenSpec's archive.
- Registration follows a status table when the project keeps one, otherwise `Status: done` in a file of the change that the configuration names.
- It already carries the fixes of the second RoseBeat review: a heading at another level is caught, and a comment line in a fenced code block is not a heading.

## Not in scope

- Who accepts a change: the reference names the step ("whoever accepts a change"), not a role model.
- Rewriting earlier free-form logs: their changes are listed as `legacy`.
- Problem logs of subagents; moving run evidence into Git.

## Verification of this change

| Level | Check |
| --- | --- |
| Check | Its unit tests, one per rule, on temporary trees; one for each SDD layout above. |
| Runner | A test that preflight runs `problems` only when `problem_log` is configured. |
| Package | `scripts/validate.py`: links, syntax, example JSON, the executable bit of the new script. |
| Behaviour | The same rules run in RoseBeat's own check since change 0023. A run of this skill in a project is recorded when it happens. |
