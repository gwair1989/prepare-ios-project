#!/usr/bin/env python3
"""Read-only, bounded discovery for an iOS repository; prints JSON to stdout."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess


def command(args, root):
    try:
        result = subprocess.run(args, cwd=root, text=True, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"exit_code": None, "error": str(error)}
    return {"exit_code": result.returncode, "output": result.stdout.strip()[:12000],
            "error": result.stderr.strip()[:2000] if result.returncode else None}


def instruction(path, root):
    info = {"exists": path.exists(), "symlink": path.is_symlink(), "resolved": None}
    if info["symlink"]:
        try:
            target = path.resolve()
            info.update(resolved=str(target), outside_root=root != target and root not in target.parents)
        except (OSError, RuntimeError) as error:
            info["error"] = str(error)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository")
    root = Path(parser.parse_args().repository).resolve()
    if not root.is_dir():
        parser.error("Repository directory does not exist")
    ignored = {".git", ".agent-local", ".worktrees", "node_modules", "DerivedData", ".build", "Pods"}
    projects, internal_workspaces, docs, folders, schemes = [], [], [], [], []
    build_files, depth_limited, unreadable = [], [], []
    instruction_names = ("AGENTS.md", "AGENTS.override.md", "agent.md", "CLAUDE.md", "README.md")
    instructions = {name: instruction(root / name, root) for name in instruction_names}
    rule_names = {name.lower() for name in instruction_names if name != "README.md"}
    stack = [(root, 0)]
    while stack:
        directory, depth = stack.pop()
        try:
            entries = sorted(directory.iterdir())
        except OSError as error:
            unreadable.append({"path": str(directory.relative_to(root)), "error": str(error)})
            continue
        for entry in entries:
            if entry.name in ignored:
                continue
            relative = str(entry.relative_to(root))
            if entry.name.lower() in rule_names:
                instructions[relative] = instruction(entry, root)
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name == "project.xcworkspace" and entry.parent.suffix == ".xcodeproj":
                    internal_workspaces.append(relative)
                elif entry.suffix in (".xcodeproj", ".xcworkspace"):
                    projects.append(relative)
                if depth < 3:
                    folders.append(relative)
                if depth < 6:
                    stack.append((entry, depth + 1))
                else:
                    depth_limited.append(relative)
                continue
            if entry.suffix == ".xcscheme" and "xcshareddata" in entry.parts:
                schemes.append(relative)
            elif entry.suffix in (".md", ".xctestplan") or entry.name in ("Package.swift", "Package.resolved", "codemagic.yaml", "Makefile"):
                docs.append(relative)
            if (entry.suffix in (".xcconfig", ".xctestplan", ".pbxproj", ".xcproj")
                    or entry.name in ("Package.swift", "Package.resolved", "Podfile.lock", "Cartfile.resolved",
                                      "Makefile", "codemagic.yaml", ".gitlab-ci.yml", "Jenkinsfile")
                    or entry.parent.parts[-2:] == (".github", "workflows")
                    or "scripts" in entry.relative_to(root).parts[:-1]):
                build_files.append(relative)
    report = {"root": str(root), "containers": projects, "shared_schemes": schemes,
              "internal_workspaces": internal_workspaces, "instruction_files": instructions,
              "build_files": build_files, "directories": folders, "context_files": docs[:120],
              "context_files_omitted": max(0, len(docs) - 120),
              "depth_limited": depth_limited, "unreadable": unreadable,
              "tools": {name: shutil.which(name) for name in (
                  "xcodebuild", "xcrun", "swiftformat", "swiftlint", "xcbeautify", "python3",
                  "git", "node", "npm", "openspec", "xcodebuildmcp", "mobilebuildmcp")}}
    report["git"] = command(["git", "--no-optional-locks", "status", "--short", "--branch"], root)
    if report["tools"]["xcodebuild"]:
        report["xcode"] = command(["xcodebuild", "-version"], root)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
