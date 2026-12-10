#!/usr/bin/env python3
"""Reproducible iOS checks; resources belong to a checkout and one invocation."""

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ElementTree


ROOT = Path(__file__).resolve().parents[1]


FOREIGN_WAIT_ENV = "IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS"
FOREIGN_POLL_SECONDS = 15
BUNDLE_KINDS = {"Unit test bundle": "unit", "UI test bundle": "ui"}
# Levels: what each action runs. The xcodebuild part of a level holds the machine slot; the rest does not.
PREFLIGHT_ACTIONS = ("preflight", "quick", "verify")
PACKAGE_ACTIONS = ("test-core", "quick", "verify")
SIMULATOR_ACTIONS = ("test", "quick", "verify")
COMPILE_ACTIONS = ("build", "build-release", *SIMULATOR_ACTIONS)
SLOT_ACTIONS = ("resolve", *COMPILE_ACTIONS)
ACTIONS = ("doctor", "resolve", "preflight", "test-core", "build", "build-release", "test", "quick", "verify")
SOURCE_WARNING = re.compile(r"^(?P<path>/.+?\.(?:swift|m|mm|c|cc|cpp|h|hpp)):\d+(?::\d+)?:\s*warning:\s+")
OTHER_WARNING = re.compile(r"(?:^|\s)warning:\s+")
SOURCE_EXCERPT = re.compile(r"^\d*\s*\|")


class CheckFailed(RuntimeError):
    pass


class CommandStalled(CheckFailed):
    pass


@contextlib.contextmanager
def build_slot(path, timeout, owner):
    """Kernel releases the lock after crashes; never unlink the lock inode."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+") as handle:
        asked = time.monotonic()
        deadline = asked + timeout
        waiting = False
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if not waiting:
                    print("Waiting for the machine build/test slot…", flush=True)
                    waiting = True
                if time.monotonic() >= deadline:
                    raise CheckFailed("Build/test slot timed out; its owner was not interrupted")
                time.sleep(0.2)
        try:
            handle.seek(0)
            handle.truncate()
            json.dump(owner, handle)
            handle.flush()
            yield round(time.monotonic() - asked, 2)
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def capture(args, cwd=ROOT, timeout=None):
    return subprocess.check_output(args, cwd=cwd, text=True, stderr=subprocess.PIPE, timeout=timeout).strip()


def version_tuple(value):
    return tuple(int(x) for x in value.split("."))


def choose_runtime(runtimes, minimum, requested=None):
    available = [r for r in runtimes if r.get("isAvailable")
                 and ".iOS-" in r["identifier"]
                 and version_tuple(r["version"]) >= version_tuple(minimum)]
    if requested:
        available = [r for r in available if requested in (r["identifier"], r["version"])]
    if not available:
        raise CheckFailed(f"No available iOS runtime >= {minimum} matching {requested or 'latest'}")
    return max(available, key=lambda r: version_tuple(r["version"]))


def source_fingerprint(root):
    digest = hashlib.sha256()
    paths = capture(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], root)
    for name in sorted(set(paths.split("\0"))):
        p = root / name
        if name and p.suffix.lower() != ".md":
            digest.update(name.encode())
            digest.update(p.read_bytes() if p.is_file() else b"MISSING")
    return digest.hexdigest()


def simulator_listing():
    return json.loads(capture(["xcrun", "simctl", "list", "devices", "-j"]))


def foreign_simulators(listing, own=None):
    """Booted simulators that are not this run's own; a second one starves the tests of memory."""
    found = [{"name": device.get("name"), "udid": device.get("udid")}
             for devices in listing.get("devices", {}).values() for device in devices
             if device.get("state") == "Booted" and device.get("udid") != own]
    return sorted(found, key=lambda device: (str(device["name"]), str(device["udid"])))


def configured_targets(cfg):
    """(unit, ui, split): the test targets, and whether the configuration tells the two kinds apart."""
    if "unit_test_targets" in cfg or "ui_test_targets" in cfg:
        return cfg.get("unit_test_targets", []), cfg.get("ui_test_targets", []), True
    return cfg.get("test_targets", []), [], False


def only_testing(selectors, targets):
    """xcodebuild selectors; each must start with a configured target, none means every target."""
    if not targets:
        raise CheckFailed("No configured test targets; test success cannot be claimed")
    for selector in selectors:
        if selector.split("/")[0] not in targets:
            raise CheckFailed(f"--only {selector}: start with one of {', '.join(targets)}")
    return ["-only-testing:" + selector for selector in (selectors or targets)]


def result_cases(tree):
    """Test cases of `xcresulttool get test-results tests`, each with its bundle kind and seconds."""
    cases = []

    def walk(node, path, kind):
        kind = BUNDLE_KINDS.get(node.get("nodeType"), kind)
        if node.get("nodeType") == "Test Case":
            seconds = node.get("durationInSeconds")
            cases.append({"name": "/".join(path + [node.get("name", "")]), "kind": kind,
                          "seconds": None if seconds is None else float(seconds)})
            return
        named = node.get("nodeType") in (*BUNDLE_KINDS, "Test Suite")
        for child in node.get("children", []):
            walk(child, path + [node.get("name", "")] if named else path, kind)

    for node in tree.get("testNodes", []):
        walk(node, [], "unit")
    return cases


def package_cases(report):
    """Test cases of a `swift test --xunit-output` report."""
    return [{"name": f"{case.get('classname')}/{case.get('name')}", "kind": "package",
             "seconds": float(case.get("time")) if case.get("time") else None}
            for case in ElementTree.fromstring(report).iter("testcase")]


def scan_warnings(log, root):
    """Read distinct diagnostics in order from the raw Xcode log."""
    local = (root / ".agent-local").resolve()
    warnings = {"source": [], "other": []}
    with log.open(errors="replace") as stream:
        for raw_line in stream:
            line = raw_line.strip()
            if SOURCE_EXCERPT.match(line):
                continue
            match = SOURCE_WARNING.match(line)
            if match:
                parents = Path(match["path"]).resolve().parents
                if root in parents and local not in parents:
                    warnings["source"].append(line)
                    continue
            elif not OTHER_WARNING.search(line):
                continue
            warnings["other"].append(line)
    return {kind: list(dict.fromkeys(lines)) for kind, lines in warnings.items()}


class Runner:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()
        self.config = json.loads((self.root / "config/agent-build.json").read_text())
        self.run_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:10]
        self.output = self.root / ".agent-local/runs" / self.run_id
        self.output.mkdir(parents=True)
        xcode = capture(["xcodebuild", "-version"])
        cache_key = hashlib.sha256(xcode.encode()).hexdigest()[:12]
        self.cache = self.root / ".agent-local/cache" / cache_key
        self.cache.mkdir(parents=True, exist_ok=True)
        self.strict_warnings = False
        self.simulator = None
        self.cases = []
        try:
            revision = capture(["git", "rev-parse", "--verify", "HEAD"], self.root)
        except subprocess.CalledProcessError:
            revision = "unborn"
        self.report = {
            "run_id": self.run_id, "checkout": str(self.root), "pid": os.getpid(),
            "revision": revision,
            "source_fingerprint": source_fingerprint(self.root), "xcode": xcode,
            "commands": [], "status": "running",
        }

    def save(self):
        (self.output / "manifest.json").write_text(json.dumps(self.report, indent=2) + "\n")

    def run(self, name, args, timeout=None):
        log = self.output / f"{name}.log"
        print(f"START {name}\nLOG {log}", flush=True)
        started = time.monotonic()
        with log.open("w") as stream:
            process = subprocess.Popen(args, cwd=self.root, stdout=stream,
                                       stderr=subprocess.STDOUT, start_new_session=True)
            outcome = "completed"
            limit = timeout or self.config["command_timeout_seconds"]
            stall = self.config.get("stall_seconds")
            size, changed = -1, started
            try:
                while True:
                    try:
                        code = process.wait(timeout=0.2)
                        break
                    except subprocess.TimeoutExpired:
                        now, written = time.monotonic(), log.stat().st_size
                        if written != size:
                            size, changed = written, now
                        if stall is not None and now - changed >= stall:
                            # A hung xcodebuild or simulator writes nothing; do not wait for the long timeout.
                            raise CommandStalled(f"{name} stalled: no output for {stall} s; see {log}")
                        if now - started >= limit:
                            raise subprocess.TimeoutExpired(args, limit)
            except BaseException as error:
                outcome = ("stalled" if isinstance(error, CommandStalled) else
                           "timed_out" if isinstance(error, subprocess.TimeoutExpired) else "interrupted")
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGTERM)
                with contextlib.suppress(subprocess.TimeoutExpired):
                    process.wait(timeout=10)
                # A parent can exit before its children; still kill our remaining group.
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                raise
            finally:
                self.report["commands"].append({"name": name, "argv": args,
                    "exit_code": process.returncode, "status": outcome,
                    "seconds": round(time.monotonic() - started, 2), "log": str(log)})
                self.save()
        if args[0] == "xcodebuild":
            self.readable(name, log)
        print(f"END {name}: exit {code}", flush=True)
        if code:
            with contextlib.suppress(OSError):
                lines = log.read_text(errors="replace").splitlines()
                useful = [line for line in lines if re.search(r"error:|failed|Error|must be enabled", line)]
                print("\n".join((useful or lines[-30:])[-40:]), flush=True)
            raise CheckFailed(f"{name} failed ({code}); see {log}")

    def readable(self, name, log):
        """Presentation is separate; it can neither replace the producer's exit status nor hold the run."""
        if not shutil.which("xcbeautify"):
            return
        try:
            with log.open() as source, (self.output / f"{name}.readable.log").open("w") as target:
                subprocess.run(["xcbeautify"], stdin=source, stdout=target, stderr=subprocess.STDOUT,
                               check=False, timeout=self.config.get("formatter_timeout_seconds", 120))
        except subprocess.TimeoutExpired:
            print(f"NOTE {name}: readable log abandoned; the raw log is complete", flush=True)
        except OSError as error:
            print(f"NOTE {name}: readable log unavailable: {error}", flush=True)

    def compile(self, name, args):
        try:
            self.run(name, args)
        except BaseException:
            self.record_warnings(name)
            raise
        warnings = self.record_warnings(name)
        if not self.strict_warnings:
            return
        if "error" in warnings:
            raise CheckFailed(f"Cannot check compiler warnings for {name}: {warnings['error']}")
        source = warnings["source"]
        if source:
            raise CheckFailed(f"{name}: {len(source)} compiler warning(s) in project sources; see {warnings['log']}")

    def record_warnings(self, name):
        log = self.output / f"{name}.log"
        warnings = {"enforced": self.strict_warnings, "log": str(log)}
        self.report["warnings"] = warnings
        try:
            warnings.update(scan_warnings(log, self.root))
        except (OSError, RuntimeError) as error:
            warnings["error"] = str(error)
            print(f"WARNINGS {name}: warnings unavailable: {error}", flush=True)
            return warnings
        source = warnings["source"]
        print(f"WARNINGS {name}: {len(source)} source, {len(warnings['other'])} other", flush=True)
        for line in source[:8]:
            print(line, flush=True)
        return warnings

    @property
    def derived_data(self):
        return (self.output if self.strict_warnings else self.cache) / "DerivedData"

    def xcode_arguments(self, configuration=None):
        cfg = self.config
        container = ["-workspace", cfg["workspace"]] if cfg.get("workspace") else ["-project", cfg["project"]]
        args = ["xcodebuild", *container, "-scheme", cfg["scheme"],
                "-configuration", configuration or cfg["configuration"], "-derivedDataPath", str(self.derived_data),
                "-clonedSourcePackagesDirPath", str(self.cache / "SourcePackages"),
                "-onlyUsePackageVersionsFromResolvedFile"]
        if cfg.get("trust_locked_macros"):
            args.append("-skipMacroValidation")
        return args

    def build_settings(self):
        # A generic simulator destination builds arm64 and x86_64; tests run on this machine only.
        return ["-jobs", str(self.config["xcode_jobs"]), "CODE_SIGNING_ALLOWED=NO",
                "ARCHS=" + platform.machine(), "ONLY_ACTIVE_ARCH=NO"]

    def resolve(self):
        self.run("resolve", self.xcode_arguments() + ["-resolvePackageDependencies"])

    def build_for_testing(self):
        """The one compilation of a run: the app and both test bundles."""
        self.compile("build-for-testing", self.test_plan_arguments() + self.build_settings() + [
            "-destination", "generic/platform=iOS Simulator", "build-for-testing"])

    def build_app(self):
        """A project with no test targets has no test bundles to build."""
        self.compile("build", self.xcode_arguments() + self.build_settings() + [
            "-destination", "generic/platform=iOS Simulator", "build"])

    def build_release(self):
        """The app a user gets: Release configuration, no test bundles, no Debug-only switches."""
        self.compile("build-release", self.xcode_arguments("Release") + self.build_settings() + [
            "-destination", "generic/platform=iOS Simulator", "build"])
        products = self.derived_data / "Build/Products/Release-iphonesimulator"
        self.report["release_app"] = str(products / (self.config["scheme"] + ".app"))
        print(f"APP {self.report['release_app']}", flush=True)

    def test_plan_arguments(self):
        args = self.xcode_arguments()
        if self.config.get("test_plan"):
            self.report["test_plan"] = self.config["test_plan"]
            args.extend(["-testPlan", self.config["test_plan"]])
        return args

    def test_arguments(self, result, only):
        return self.test_plan_arguments() + self.build_settings() + [
            "-destination", "platform=iOS Simulator,id=" + self.simulator, "-destination-timeout", "120",
            "-resultBundlePath", str(result), "-parallel-testing-enabled", "NO",
            "-maximum-concurrent-test-simulator-destinations", "1", *only, "test-without-building"]

    def simulator_tests(self, selectors):
        cfg = self.config
        unit, ui, _ = configured_targets(cfg)
        only = only_testing(selectors, unit + ui)
        runtimes = json.loads(capture(["xcrun", "simctl", "list", "runtimes", "-j"]))["runtimes"]
        runtime = choose_runtime(runtimes, cfg["minimum_ios"], os.getenv("IOS_TEST_RUNTIME"))
        candidate = capture(["xcrun", "simctl", "create", "Agent-" + self.run_id,
                             cfg["simulator_device_type"], runtime["identifier"]])
        try:
            uuid.UUID(candidate)
        except ValueError:
            raise CheckFailed("simctl did not return a simulator UUID")
        self.simulator = candidate
        self.report["simulator"] = {"id": self.simulator, "runtime": runtime["version"], "owned": True}
        self.save()
        self.run("simulator-boot", ["xcrun", "simctl", "bootstatus", self.simulator, "-b"], timeout=240)
        result = self.output / "tests.xcresult"
        self.run("test", self.test_arguments(result, only))
        summary = json.loads(capture(["xcrun", "xcresulttool", "get", "test-results", "summary",
                                      "--path", str(result), "--format", "json"]))
        (self.output / "test-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
        self.report["test_summary"] = summary
        total = summary.get("totalTestCount", 0)
        if not total or summary.get("failedTests", 0) or summary.get("skippedTests", 0):
            raise CheckFailed("Required tests were absent, failed, or skipped; inspect test-summary.json")
        print(f"TESTS: {total} total; {summary.get('passedTests')} passed", flush=True)
        cases = result_cases(json.loads(capture(
            ["xcrun", "xcresulttool", "get", "test-results", "tests", "--path", str(result), "--format", "json"])))
        if not cases:
            self.report["unlisted_simulator_tests"] = total
        self.cases.extend(cases)

    def package_tests(self, pattern=None):
        """Pure-logic packages: built and tested on this Mac, no simulator, outside the machine slot."""
        record = self.report.setdefault("package_tests", {})
        for name in self.config.get("packages", []):
            # A package may live in a subfolder; its logs and reports stay flat in the run folder.
            label = name.strip("/").replace("/", "-")
            common = ["--package-path", name, "--scratch-path", str(self.cache / "packages" / name)]
            self.run(f"package-build-{label}", ["swift", "build", *common, "--build-tests"])
            try:
                description = capture(["swift", "package", *common, "describe", "--type", "json"],
                                      self.root, timeout=self.config["command_timeout_seconds"])
            except subprocess.CalledProcessError as error:
                raise CheckFailed(f"Could not describe package {name}: {error.stderr.strip()}") from error
            targets = json.loads(description)["targets"]
            if not any(t["type"] == "test" and t["sources"] for t in targets):
                record[name] = {"tests": 0}
                print(f"PACKAGE {name}: no test files; nothing is claimed for it", flush=True)
                continue
            report = self.output / f"package-{label}.xml"
            # SwiftPM's XCTest runner emits xUnit in parallel mode. Use one worker for serial execution.
            args = ["swift", "test", *common, "--skip-build", "--parallel", "--num-workers", "1",
                    "--xunit-output", str(report)]
            self.run(f"package-test-{label}", args + (["--filter", pattern] if pattern else []))
            # Swift Testing writes its cases beside the XCTest report.
            reports = [report, report.with_name(f"package-{label}-swift-testing.xml")]
            cases = [case for path in reports if path.exists() for case in package_cases(path.read_text())]
            if not cases and not pattern:
                raise CheckFailed(f"Package {name} has test files but ran no test; success cannot be claimed")
            record[name] = {"tests": len(cases)}
            self.cases += cases
            print(f"PACKAGE {name}: tests passed: {len(cases)}", flush=True)
        if pattern and not any(entry["tests"] for entry in record.values()):
            raise CheckFailed(f"--filter {pattern}: no package test matched; nothing was tested")

    def foreign_gate(self, refuse, listing=simulator_listing, clock=time.monotonic, sleep=time.sleep):
        """The gate waits for foreign booted simulators, then refuses; working levels only record them."""
        configured = os.getenv(FOREIGN_WAIT_ENV, self.config.get("foreign_simulator_wait_seconds"))
        # A configuration that names no wait predates the refusal: its gate records and runs, as it did.
        refuse = refuse and configured is not None
        try:
            limit = float(configured or 0)
        except ValueError:
            raise CheckFailed(f"{FOREIGN_WAIT_ENV} must be a number of seconds")
        # One allowance for the run: a later check waits only what the earlier ones left.
        wait = max(0, limit - self.report.get("foreign_wait_seconds", 0))
        started = clock()
        found = foreign_simulators(listing(), self.simulator)
        while found and refuse and clock() - started < wait:
            print(f"Waiting for {len(found)} foreign booted simulator(s) to shut down…", flush=True)
            sleep(min(FOREIGN_POLL_SECONDS, wait - (clock() - started)))
            found = foreign_simulators(listing(), self.simulator)
        self.report["foreign_simulators"] = found
        waited = self.report.get("foreign_wait_seconds", 0) + clock() - started
        self.report["foreign_wait_seconds"] = round(waited, 2)
        if not found:
            return
        names = "; ".join(f"{device['name']} ({device['udid']})" for device in found)
        if refuse:
            raise CheckFailed(f"REFUSED: foreign booted simulator: {names}. Its owner shuts it down "
                              "(Simulator.app, or `xcrun simctl shutdown <udid>`); this run never stops "
                              "a simulator it does not own")
        print(f"WARNING foreign booted simulator: {names}; a load failure of this run is not a finding",
              flush=True)

    def check_budgets(self):
        """A slow test or a slow run fails: time is a property of the suite, like correctness."""
        budgets = self.config.get("budgets", {})
        timed = [case for case in self.cases if case["seconds"] is not None]
        untimed = [case for case in self.cases if case["seconds"] is None]
        slowest = sorted(timed, key=lambda case: -case["seconds"])
        violations = [f"{case['name']} took {case['seconds']:.2f} s; a {case['kind']} test has {limit:g} s"
                      for case in slowest
                      for limit in [budgets.get(case["kind"] + "_test_seconds")]
                      if limit is not None and case["seconds"] > limit]
        limit = budgets.get("simulator_tests_seconds")
        for command in self.report["commands"]:
            if command["name"] == "test" and limit is not None and command["seconds"] > limit:
                violations.append(f"simulator tests took {command['seconds']:.0f} s; the run has {limit:g} s")
        if self.report.get("unlisted_simulator_tests") and any(
            budgets.get(key) is not None for key in ("unit_test_seconds", "ui_test_seconds")
        ):
            violations.append("xcresult lists no test cases to check against the simulator per-test budgets")
        if untimed:
            self.report["untimed_tests"] = len(untimed)
            self.report["untimed_test_names"] = [case["name"] for case in untimed]
            for case in untimed:
                if budgets.get(case["kind"] + "_test_seconds") is not None:
                    violations.append(f"{case['name']} has no recorded duration for its {case['kind']} budget")
        enforced = bool(budgets) and budgets.get("enforced", True)
        self.report["slowest_tests"] = slowest[:10]
        self.report["budget_violations"] = violations
        self.report["budgets_enforced"] = enforced
        for case in slowest[:5]:
            print(f"SLOWEST {case['seconds']:8.2f} s  {case['name']}", flush=True)
        if violations and enforced:
            raise CheckFailed("Time budget exceeded (config/agent-build.json, budgets):\n" + "\n".join(violations))
        for violation in violations:
            # A project that starts with slow tests reports them until its owner turns enforcement on.
            print(f"WARNING over budget, not enforced: {violation}", flush=True)

    def preflight(self):
        dirs = self.config["source_directories"]
        self.run("format-check", ["swiftformat", *dirs, "--lint"])
        self.run("lint", ["swiftlint", "lint", "--strict", "--quiet", "--no-cache", "--config", ".swiftlint.yml"])
        self.run("harness-tests", [sys.executable, "-m", "unittest", "discover", "-s", "scripts/tests", "-v"])
        if self.config.get("spec_command"):
            self.run("specs", self.config["spec_command"])
        if self.config.get("problem_log"):
            self.run("problems", [sys.executable, "scripts/check_problems.py"])
        change = os.getenv("OPENSPEC_CHANGE")
        if change and self.config.get("sdd") == "openspec":
            self.run("change", ["scripts/spec", "validate", change, "--type", "change", "--strict", "--json", "--no-interactive"])

    def perform(self, action, slot, only=(), pattern=None, strict_warnings=False):
        cfg = self.config
        warnings = cfg.get("warnings")
        self.strict_warnings = strict_warnings or (action == "verify" and isinstance(warnings, dict)
                                                   and warnings.get("enforced") is True)
        unit, ui, split = configured_targets(cfg)
        if action == "quick" and not split:
            raise CheckFailed("quick: name `unit_test_targets` and `ui_test_targets` in config/agent-build.json; "
                              "`test_targets` does not tell which tests to leave out")
        if action == "quick" and not unit:
            raise CheckFailed("quick: `unit_test_targets` in config/agent-build.json is empty; "
                              "the level has no test to run")
        if action == "test-core" and not cfg.get("packages"):
            raise CheckFailed("test-core: no `packages` in config/agent-build.json; nothing was tested")
        selectors = list(only) or (unit if action == "quick" else unit + ui)
        self.report["action"] = action
        if only:
            self.report["only"] = list(only)
        if action in SIMULATOR_ACTIONS:
            only_testing(selectors, unit + ui)
        if action in PREFLIGHT_ACTIONS:
            self.preflight()
        if action in PACKAGE_ACTIONS:
            self.package_tests(pattern)
        if action in SLOT_ACTIONS:
            with slot() as waited:
                self.report["lock_wait_seconds"] = waited
                try:
                    if action == "resolve":
                        self.resolve()
                    elif action == "build-release":
                        self.build_release()
                    else:
                        if action in SIMULATOR_ACTIONS:
                            self.foreign_gate(action == "verify")
                        if action == "build" and not unit + ui:
                            self.build_app()
                        else:
                            self.build_for_testing()
                        if action in SIMULATOR_ACTIONS:
                            # A simulator opened during the build would otherwise run beside the tests.
                            self.foreign_gate(action == "verify")
                            self.simulator_tests(selectors)
                finally:
                    self.cleanup()
        if action in PACKAGE_ACTIONS or action in SIMULATOR_ACTIONS:
            self.check_budgets()

    def cleanup(self):
        if not self.simulator:
            return
        # This UUID was returned by our own successful create; never use 'all'.
        for operation in ("shutdown", "delete"):
            result = subprocess.run(["xcrun", "simctl", operation, self.simulator],
                                    capture_output=True, text=True, timeout=60)
            self.report.setdefault("cleanup", {})[operation] = result.returncode
        if self.report["cleanup"]["delete"]:
            raise CheckFailed(f"Could not remove owned simulator {self.simulator}")


def doctor():
    cfg = json.loads((ROOT / "config/agent-build.json").read_text())
    missing = []
    for name in ("xcodebuild", "xcrun", *cfg.get("prerequisites", []), *cfg["tools"]):
        path = shutil.which(name)
        print(f"{name}: {path or 'MISSING'}")
        if not path:
            missing.append(name)
    for name, expected in cfg["tools"].items():
        if shutil.which(name):
            actual = capture([name, "version" if name == "swiftlint" else "--version"])
            print(f"{name} version: {actual} (expected {expected})")
            if actual != expected:
                missing.append(f"{name} version mismatch")
    for name in (cfg.get("workspace") or cfg["project"], cfg["scheme_path"]):
        if not (ROOT / name).exists():
            missing.append(name)
    print(capture(["xcodebuild", "-version"]))
    if missing:
        raise CheckFailed("Prerequisites: " + ", ".join(missing))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=ACTIONS)
    parser.add_argument("--only", action="append", default=[], metavar="TARGET[/SUITE[/TEST]]",
                        help="test: run only this target, suite or test; repeatable")
    parser.add_argument("--filter", metavar="REGEX", help="test-core: run only the package tests that match")
    parser.add_argument("--strict-warnings", action="store_true",
                        help="compile with fresh DerivedData and fail on warnings in project sources")
    options = parser.parse_args()
    action = options.action
    if options.only and action != "test":
        parser.error("--only belongs to the test action")
    if options.filter and action != "test-core":
        parser.error("--filter belongs to the test-core action")
    if options.strict_warnings and action not in COMPILE_ACTIONS:
        parser.error("--strict-warnings requires build, build-release, test, quick or verify")
    if action == "doctor":
        doctor()
        return
    runner = Runner()
    coordination = Path(os.environ.get("IOS_AGENT_COORDINATION_DIR", Path.home() / "Library/Caches/ios-agent-harness"))

    def slot():
        return build_slot(coordination / "build.lock", runner.config["lock_timeout_seconds"],
                          {"pid": os.getpid(), "run_id": runner.run_id, "checkout": str(ROOT)})

    print(f"RUN {runner.output}", flush=True)
    try:
        runner.perform(action, slot, options.only, options.filter, strict_warnings=options.strict_warnings)
        if source_fingerprint(ROOT) != runner.report["source_fingerprint"]:
            raise CheckFailed("Inputs changed during verification; rerun after edits finish")
        runner.report["status"] = "passed"
    except BaseException as error:
        runner.report["status"] = "failed"
        runner.report["error"] = str(error)
        raise
    finally:
        runner.save()
        print(f"REPORT {runner.output / 'manifest.json'}", flush=True)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        main()
    except (CheckFailed, subprocess.SubprocessError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
