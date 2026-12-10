# Problem log and registry

Every change records the problems met while it was made, in one format. A registry joins their causes across changes, so a cause that repeats is seen and gets an owner. Step `problems` of `scripts/preflight` checks both. The part answers a measured loss: in the project the regime came from, the first agent log missed most of the fields needed to act on it, and a repeated cause could be found only by rereading every log.

## The entry

The log is a section `## Problems and attempts` of the change's verification file. With nothing significant to record it is one line: `No problems.`

Significant: a failure of the environment or a tool, a regression, missing coverage, a review return, a repeat with no new reason, a lock timeout, including problems already fixed. A planned red test and the normal wait for the lock are not problems.

Before writing an entry, look for its cause in the registry. Each entry is a heading and seven fields, each on one line that starts with its label:

```md
### 0005-P1 · tool

- Symptom: the step, SHA, run id and the narrow fragment of the raw log.
- Cause: the cause, or "Hypothesis:" with its ground.
- Attempts: what was tried and the result of each; repeats: N.
- Cost: measured …; estimated … (say which is which).
- State: closed, or open with what is left.
- Prevention: the proposed action, its owner and what to observe on the next comparable change.
- Repeat of: none, or the registry cause it repeats, for example 0003-P2.
```

- **Id.** The change's id prefix, `P` and a running number. The prefix is the leading number of the change folder (`0005-pulse-port` → `0005`), else the folder name; a date prefix of an archived folder is dropped.
- **Category.** One of `environment` (the machine, a simulator, the lock, Xcode), `tool` (a tool or the harness fails or is too slow), `regression` (something that worked broke), `coverage` (a check could not run, or a test is missing), `review` (a review returned the change), `plan` (the plan or a spec is wrong or silent), `process` (the agent's own procedure).
- Secrets and personal data stay out of the log.

## The registry

`Docs/problems.md` unless the project keeps its documents elsewhere. Create it with this text, the project's names in place:

```md
# Problem registry

One row per cause of a problem met while building the project. The entries are in the section "Problems and attempts" of each change's verification file; this table joins them across changes.

- **Writer.** Whoever accepts a change into the main branch, in the step that marks it done.
- **Cause.** The entry id of the first occurrence. A later entry of the same cause names it in "Repeat of" and joins its row.
- **Seen in.** Entry ids, the cause first. Two or more ids mean the cause repeated: the row is open with an owner and a next step in "Prevention", or closed with the prevention that is in place.
- **State.** `open` names its owner; `closed` keeps "—" or the last owner.

| Cause | Category | Summary | Seen in | State | Owner | Prevention |
| --- | --- | --- | --- | --- | --- | --- |
```

Cells hold no `|`. A cause with its row is never deleted: a fixed cause is closed.

Use the existing Prevention field when following up. For example, a missing sync assertion escaped review twice. The owner adds an example covering both devices. At the next sync review, check whether the reviewer identifies an untested destination device before prompting. Link that observation from the cause's row, distinguishing a proposed check from its measured outcome. Use the original entry ID when handing the problem to another session.

## When entries are registered

A change's entries join the registry when the change is accepted:

- With a table of changes and their status (`status_table`, rows `| <change folder> | <status> |`), when its row says `done`. A change with no row there, such as the integrator's own fix, follows the next rule.
- Otherwise, when the change's status file has the line `Status: done`. The status file is `spec`, `spec.md` by default. A workflow whose spec carries no such line names the verification file and writes the line there when the change closes.

The format is checked whenever the section exists; a change marked done must have it.

## Configuration

`problem_log` in `config/agent-build.json` turns the step on:

| Key | Default | Meaning |
| --- | --- | --- |
| `changes` | `Docs/changes/[0-9][0-9][0-9][0-9]-*` | Glob, or a list of globs, of change folders. OpenSpec: `["openspec/changes/*", "openspec/changes/archive/*"]`. Spec Kit: `specs/[0-9][0-9][0-9]-*`. |
| `spec` | `spec.md` | The file of a change that carries `Status: done`. |
| `verification` | `verification.md` | The file of a change that carries the log. |
| `registry` | `Docs/problems.md` | The registry. |
| `status_table` | none | The document whose table gives each change's status. |
| `legacy` | `[]` | Id prefixes of changes whose free-form logs predate the format. Their causes may be listed in the registry from those logs. |

## In a project with logs already

Changes whose log does not follow the format go to `legacy`; nothing in them is rewritten. Their significant causes go into the registry as rows, with ids of the form `<prefix>-P<n>` numbered in the order of the old log. A change in flight follows the format from its next commit.
