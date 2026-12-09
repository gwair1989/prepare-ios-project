#!/usr/bin/env python3
"""Check the problem logs of the changes and the registry of their causes.

The format and the rules are in skills/prepare-ios-tests/references/problem-log.md of the package
prepare-ios-project. Settings: the `problem_log` object of config/agent-build.json.
"""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DEFAULTS = {
    "changes": "Docs/changes/[0-9][0-9][0-9][0-9]-*",
    "spec": "spec.md",
    "verification": "verification.md",
    "registry": "Docs/problems.md",
    "status_table": None,
    "legacy": [],
}
CATEGORIES = ("environment", "tool", "regression", "coverage", "review", "plan", "process")
KINDS = ", ".join(CATEGORIES)
FIELDS = ("Symptom", "Cause", "Attempts", "Cost", "State", "Prevention", "Repeat of")
ENTRY_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*-P\d+")
ENTRY = re.compile(r"^### (\S+) · (.*)$", re.M)
EMPTY = {"", "—", "-"}
REGISTRY_HEADER = "| Cause | Category | Summary | Seen in | State | Owner | Prevention |"
FENCE = re.compile(r"^```.*?^```[ \t]*$", re.M | re.S)
ANY_ENTRY = re.compile(r"^#{1,6} \S+-P\d+ · ", re.M)
TABLE_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([a-z]+)\s*\|\s*$", re.M)


def key_of(name):
    """The id prefix of a change folder: its leading number (0004-app → 0004), else its name.

    A date prefix of an archived folder is dropped (2026-12-09-add-login → add-login).
    """
    name = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", name)
    number = re.match(r"(\d+)-", name)
    return number.group(1) if number else name


def change_of(entry_id):
    return entry_id.rsplit("-P", 1)[0]


def problem_section(text):
    """The body of '## Problems and attempts', or None when the section is absent."""
    match = re.search(r"^## Problems and attempts[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return match.group(1).strip() if match else None


def parse_problem_log(key, body):
    """One change's entries as {entry id: 'Repeat of' value}, and the format errors."""
    entries, errors = {}, []
    if body == "No problems.":
        return entries, errors
    heads = list(ENTRY.finditer(body))
    if not heads or body[: heads[0].start()].strip():
        return entries, ["the log is 'No problems.' or entries '### <change>-Pn · category'"]
    for line in body.splitlines():
        if line.startswith("#") and not ENTRY.fullmatch(line):
            errors.append(f"heading '{line}' is not '### <change>-Pn · category'")
    for head, following in zip(heads, heads[1:] + [None]):
        entry_id, category = head.group(1), head.group(2).strip()
        text = body[head.end() : following.start() if following else len(body)]
        if not ENTRY_ID.fullmatch(entry_id) or change_of(entry_id) != key:
            errors.append(f"entry id {entry_id} must be {key}-P<n>")
        if entry_id in entries:
            errors.append(f"duplicate entry {entry_id}")
        if category not in CATEGORIES:
            errors.append(f"{entry_id}: category '{category}' is not one of {KINDS}")
        values = {}
        for field in FIELDS:
            value = re.search(rf"^- {field}: *(.*)$", text, re.M)
            if len(re.findall(rf"^- {field}:", text, re.M)) > 1:
                errors.append(f"{entry_id}: repeats '- {field}:'")
            if not value or value.group(1).strip() in EMPTY:
                errors.append(f"{entry_id}: needs '- {field}: …'")
            else:
                values[field] = value.group(1).strip()
        repeat = values.get("Repeat of", "none")
        if repeat != "none" and not ENTRY_ID.fullmatch(repeat):
            errors.append(f"{entry_id}: 'Repeat of' is 'none' or one entry id")
        entries[entry_id] = repeat
    return entries, errors


def parse_registry(text):
    """Rows of the registry as dicts, and the format errors."""
    lines = text.splitlines()
    if REGISTRY_HEADER not in lines:
        return [], [f"needs the table header {REGISTRY_HEADER}"]
    rows, errors = [], []
    for line in lines[lines.index(REGISTRY_HEADER) + 2 :]:
        if not line.startswith("|"):
            break
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 7:
            errors.append(f"row needs 7 cells: {line}")
            continue
        cause, category, summary, seen, state, owner, prevention = cells
        seen_in = [item.strip() for item in seen.split(",") if item.strip()]
        if not ENTRY_ID.fullmatch(cause):
            errors.append(f"cause {cause} must be an entry id")
        if category not in CATEGORIES:
            errors.append(f"{cause}: category '{category}' is not one of {KINDS}")
        if summary in EMPTY or prevention in EMPTY:
            errors.append(f"{cause}: needs a summary and a prevention")
        if seen_in[:1] != [cause] or not all(ENTRY_ID.fullmatch(item) for item in seen_in):
            errors.append(f"{cause}: 'Seen in' lists entry ids, the cause first")
        if state not in ("open", "closed"):
            errors.append(f"{cause}: state is open or closed")
        if state == "open" and owner in EMPTY:
            errors.append(f"{cause}: an open cause needs an owner")
        rows.append({"cause": cause, "seen_in": seen_in})
    return rows, errors


def spec_done(change, settings):
    spec = change / settings["spec"]
    return spec.is_file() and re.search(r"^Status: done$", spec.read_text(), re.M) is not None


def check(root, settings):
    """Every error of the logs and the registry, as one list."""
    settings = {**DEFAULTS, **settings}
    errors = []
    table = {}
    if settings["status_table"]:
        path = root / settings["status_table"]
        if not path.is_file():
            return [f"missing {settings['status_table']}"]
        table = {key_of(name): status for name, status in TABLE_ROW.findall(path.read_text())}
    patterns = settings["changes"]
    patterns = [patterns] if isinstance(patterns, str) else patterns
    changes = sorted(path for pattern in patterns for path in root.glob(pattern) if path.is_dir())
    folders = {key_of(change.name): change for change in changes}
    legacy = set(settings["legacy"])
    logs = {}
    for key, change in folders.items():
        verification = change / settings["verification"]
        if key in legacy or not verification.is_file():
            continue
        done = spec_done(change, settings)
        text = FENCE.sub("", verification.read_text())
        body = problem_section(text)
        name = verification.relative_to(root)
        if body is None:
            if done:
                errors.append(f"{name}: needs '## Problems and attempts'")
            continue
        entries, log_errors = parse_problem_log(key, body)
        # Entry headings outside the section (one at level ## ends it) would go unchecked.
        if len(ANY_ENTRY.findall(text)) != len(ANY_ENTRY.findall(body)):
            log_errors.append("an entry heading sits outside the section or not at level ###")
        errors += [f"{name}: {error}" for error in log_errors]
        # Entries are registered when the change is accepted: done in the status table when the
        # project keeps one, otherwise (or for a change with no row there) done in its spec.
        registered = table.get(key) == "done" or (key not in table and done)
        logs[key] = (entries, registered)

    registry = root / settings["registry"]
    label = settings["registry"]
    if not registry.is_file():
        return errors + [f"missing {label}"]
    rows, registry_errors = parse_registry(registry.read_text())
    errors += [f"{label}: {error}" for error in registry_errors]
    listed = {}
    for row in rows:
        for entry_id in row["seen_in"]:
            if entry_id in listed:
                errors.append(f"{label}: {entry_id} is listed under two causes")
            listed[entry_id] = row["cause"]
            key = change_of(entry_id)
            if key not in folders:
                errors.append(f"{label}: {entry_id} names no change folder")
            elif key in logs and entry_id not in logs[key][0]:
                errors.append(f"{label}: {entry_id} is not an entry of its change")

    known = set(listed).union(*(entries for entries, _ in logs.values()))
    for key, (entries, registered) in sorted(logs.items()):
        for entry_id, repeat in entries.items():
            if repeat != "none" and repeat not in known:
                errors.append(f"{entry_id}: 'Repeat of' {repeat} is no entry and no cause")
            if entry_id in listed and repeat in listed and listed[entry_id] != listed[repeat]:
                errors.append(f"{label}: {entry_id} repeats {repeat} under another cause")
            if registered and entry_id not in listed:
                errors.append(f"{label}: {entry_id} is not registered")
    return errors


def main():
    config = json.loads((ROOT / "config/agent-build.json").read_text())
    errors = check(ROOT, config.get("problem_log") or {})
    print("\n".join(errors) or "problem logs ok")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
