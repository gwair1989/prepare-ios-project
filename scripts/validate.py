#!/usr/bin/env python3
"""Validate the skills of this package and exercise read-only discovery in a fixture."""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
NAME = "prepare-ios-project"
# Skills that live in a subfolder. Claude Code needs a link of its own for each; all share the package assets.
NESTED = {"prepare-ios-tests": "skills/prepare-ios-tests"}
SHARED_RUNNER = "assets/harness/scripts/agent.py"
IGNORED = {".git", "__pycache__", ".agent-local", ".venv", ".pytest_cache"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(args, cwd):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=45)
    require(result.returncode == 0, f"{args[0]} failed: {result.stderr[:600]}")
    return result.stdout


def snapshot(root):
    return {
        str(p.relative_to(root)): (
            os.readlink(p) if p.is_symlink() else hashlib.sha256(p.read_bytes()).hexdigest()
        )
        for p in root.rglob("*")
        if p.is_file() and ".git" not in p.relative_to(root).parts
    }


def check_probe():
    with tempfile.TemporaryDirectory(prefix="ios-skill-validation-") as temporary:
        project = Path(temporary) / "Existing App With Spaces"
        scheme = project / "Example.xcodeproj/xcshareddata/xcschemes/Example.xcscheme"
        scheme.parent.mkdir(parents=True)
        scheme.write_text('<Scheme version="1.7"/>\n')
        (project / "AGENTS.md").write_text("Keep the existing folders and decisions.\n")
        (project / "CLAUDE.md").symlink_to("AGENTS.md")
        (project / "README.md").write_text("Manual project documentation.\n")
        (project / "Sources").mkdir()
        (project / "Sources/CLAUDE.md").symlink_to("../AGENTS.md")
        internal = project / "Example.xcodeproj/project.xcworkspace"
        internal.mkdir()
        for relative in (".github/workflows/ci.yml", "scripts/verify", "Config/App.xcconfig"):
            path = project / relative
            path.parent.mkdir(parents=True)
            path.touch()
        docs = project / "Docs"
        docs.mkdir()
        for number in range(125):
            (docs / f"{number}.md").touch()
        source = project / "Sources/Example.swift"
        source.write_text("// Staged user work.\n")
        run(["git", "init", "--quiet"], project)
        run(["git", "add", "Sources/Example.swift"], project)
        run(["git", "add", "README.md"], project)
        readme = project / "README.md"
        stamp = readme.stat()
        os.utime(readme, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 10_000_000_000))
        source.write_text("// Staged user work.\n// Additional unstaged work.\n")
        (project / "node_modules").mkdir()
        (project / "node_modules/ignored.md").write_text("Ignored dependency context.\n")
        before = snapshot(project)
        index = (project / ".git/index").read_bytes()
        status = run(["git", "--no-optional-locks", "status", "--porcelain"], project)
        results = [
            json.loads(run([sys.executable, str(ROOT / "scripts/probe.py"), str(project)], project))
            for _ in range(2)
        ]
        require(results[0] == results[1], "Probe rerun changed its report")
        report = results[0]
        require(report["containers"] == ["Example.xcodeproj"], "Project was not discovered")
        require(report["internal_workspaces"] == [str(internal.relative_to(project))], "Internal workspace missing")
        require(report["context_files_omitted"] > 0 and len(report["context_files"]) == 120, "Context limit missing")
        require(report["instruction_files"]["Sources/CLAUDE.md"]["resolved"] == str(project.resolve() / "AGENTS.md"),
                "Nested instruction link missing")
        require({".github/workflows/ci.yml", "scripts/verify", "Config/App.xcconfig"} <= set(report["build_files"]),
                "Build inputs lost from bounded inventory")
        require(report["shared_schemes"] == [str(scheme.relative_to(project))], "Scheme missing")
        require(report["instruction_files"]["CLAUDE.md"]["symlink"], "CLAUDE symlink not detected")
        require(not any("node_modules" in x for x in report["context_files"]), "Probe traversed dependencies")
        require(snapshot(project) == before, "Probe changed fixture files")
        require((project / ".git/index").read_bytes() == index, "Probe changed the Git index")
        require(run(["git", "--no-optional-locks", "status", "--porcelain"], project) == status, "Probe changed Git status")


def check_examples():
    folder = ROOT / "assets/harness/config"
    base = json.loads((folder / "agent-build.example.json").read_text())
    strict = json.loads((folder / "test-regime.example.json").read_text())
    required = {"budgets", "problem_log", "foreign_simulator_wait_seconds", "stall_seconds"}
    require(required.isdisjoint(base) and required <= strict.keys(), "Strict policies must be opt-in")
    require(set(base["test_targets"]) == set(strict["unit_test_targets"] + strict["ui_test_targets"]),
            "Strict example lost a required target")


def check_nested_entries(base, name):
    """A nested skill is opened inside the package or through a link; its real path leads to the package root."""
    for entry in (base / ".agents/skills" / NAME / NESTED[name], base / ".claude/skills" / name):
        require((entry / "SKILL.md").is_file(), f"{entry.relative_to(base)} does not open the nested skill")
        require((entry.resolve().parents[1] / SHARED_RUNNER).is_file(),
                f"{entry.relative_to(base)} does not reach the shared runner from its real path")


def check_metadata(folder, name):
    skill = (folder / "SKILL.md").read_text()
    frontmatter = re.match(r"\A---\n(.*?)\n---\n", skill, re.S)
    require(frontmatter is not None, f"{name}: missing SKILL.md frontmatter")
    # This package deliberately uses only plain scalar name/description fields.
    fields = dict(line.split(": ", 1) for line in frontmatter[1].splitlines())
    require(set(fields) == {"name", "description"}, f"{name}: unexpected frontmatter shape")
    require(fields["name"] == name, f"{name}: skill name mismatch")
    require(0 < len(fields["description"]) <= 1024, f"{name}: invalid description length")
    ui = (folder / "agents/openai.yaml").read_text()
    require(f"${name}" in ui, f"{name}: Codex prompt uses a different skill name")
    return fields


def check_portable_paths():
    """Exercise helpers via both client locations without launching either client."""
    with tempfile.TemporaryDirectory(prefix="ios-skill-hosts-") as temporary:
        base = Path(temporary) / "Repository With Spaces"
        package = base / ".agents/skills" / NAME
        shutil.copytree(ROOT, package, ignore=shutil.ignore_patterns(*IGNORED))
        claude = base / ".claude/skills" / NAME
        claude.parent.mkdir(parents=True)
        claude.symlink_to(Path("../../.agents/skills") / NAME)
        project = base / "Target App"
        project.mkdir()
        (project / "README.md").write_text("Unrelated project working directory.\n")
        require((claude / "SKILL.md").read_bytes() == (package / "SKILL.md").read_bytes(),
                "Client entries do not share one package")
        for name, folder in NESTED.items():
            (claude.parent / name).symlink_to(Path("../../.agents/skills") / NAME / folder)
            check_nested_entries(base, name)
        # Codex UI metadata is not needed to use the workflow's helper paths.
        (package / "agents/openai.yaml").unlink()
        before = snapshot(project)
        for entry in (package, claude):
            result = json.loads(run([sys.executable, str(entry / "scripts/probe.py"), str(project)], project))
            require(result["root"] == str(project.resolve()), "Helper used package cwd instead of project")
        moved = Path(temporary) / "Moved Repository"
        base.rename(moved)
        linked = moved / ".claude/skills" / NAME
        require((linked / "SKILL.md").is_file(), "Relative client link broke after relocation")
        for name in NESTED:
            check_nested_entries(moved, name)
        project = moved / "Target App"
        result = json.loads(run([sys.executable, str(linked / "scripts/probe.py"), str(project)], project))
        require(result["root"] == str(project.resolve()), "Moved helper resolved wrong target")
        require(snapshot(project) == before, "Host-path fixture changed the target project")


def main():
    fields = check_metadata(ROOT, NAME)
    require("Codex" in fields["description"] and "Claude Code" in fields["description"], "Host description missing")
    for name, folder in NESTED.items():
        check_metadata(ROOT / folder, name)
    files = [p for p in ROOT.rglob("*") if p.is_file() and not set(p.relative_to(ROOT).parts) & IGNORED]
    links = 0
    for path in files:
        if path.suffix == ".py":
            ast.parse(path.read_text(), filename=str(path))
        if path.suffix == ".json":
            json.loads(path.read_text())
        if path.suffix != ".md":
            continue
        text = re.sub(r"```.*?```", "", path.read_text(), flags=re.S)
        for raw in re.findall(r"\[[^\]\n]+\]\(([^)]+)\)", text):
            target = raw.strip().strip("<>")
            if urlsplit(target).scheme or target.startswith("#"):
                continue
            links += 1
            require((path.parent / unquote(target.split("#")[0])).exists(), f"Broken link in {path.name}: {target}")
    executables = ["scripts/probe.py", "assets/harness/scripts/agent.py",
                   "assets/harness/scripts/install_tools.py", "assets/harness/scripts/check_problems.py"]
    for relative in executables:
        require(os.access(ROOT / relative, os.X_OK), f"Missing executable bit: {relative}")
    check_probe()
    check_examples()
    check_portable_paths()
    print(json.dumps({"result": "PASS", "name": NAME, "nested_skills": sorted(NESTED),
                      "files_checked": len(files), "local_links": links,
                      "fixture": "paths with spaces; staged/unstaged preservation; symlink; read-only rerun",
                      "portable_paths": "shared client entries; nested skill links reach the shared runner; "
                                        "no UI metadata; unrelated cwd; relocation (not client discovery)"}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.TimeoutExpired) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        raise SystemExit(1)
