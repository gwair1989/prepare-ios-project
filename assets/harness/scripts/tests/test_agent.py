import importlib.util
import io
import json
import multiprocessing
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import subprocess
import os
import sys


spec = importlib.util.spec_from_file_location("agent", Path(__file__).parents[1] / "agent.py")
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)


def hold_slot(path, ready, seconds=30):
    with agent.build_slot(Path(path), 2, {"owner": "child"}):
        ready.set()
        time.sleep(seconds)


class CoordinationTests(unittest.TestCase):
    def test_second_process_waits_and_crash_releases_slot(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "slot"
            context = multiprocessing.get_context("fork")
            ready = context.Event()
            process = context.Process(target=hold_slot, args=(str(path), ready))
            process.start()
            try:
                self.assertTrue(ready.wait(3))
                with self.assertRaises(agent.CheckFailed):
                    with agent.build_slot(path, 0.1, {"owner": "contender"}):
                        self.fail("A second process entered the occupied slot")
                process.terminate()
                process.join(3)
                with agent.build_slot(path, 1, {"owner": "next"}):
                    self.assertIn('"next"', path.read_text())
            finally:
                if process.is_alive():
                    process.kill()
                process.join()

    def test_runtime_selection_honors_minimum_and_explicit_version(self):
        runtimes = [
            {"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-18-5", "version": "18.5", "isAvailable": True},
            {"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-27-0", "version": "27.0", "isAvailable": True},
            {"identifier": "com.apple.CoreSimulator.SimRuntime.iOS-99-0", "version": "99.0", "isAvailable": False},
        ]
        self.assertEqual(agent.choose_runtime(runtimes, "18.0")["version"], "27.0")
        self.assertEqual(agent.choose_runtime(runtimes, "18.0", "18.5")["version"], "18.5")
        with self.assertRaises(agent.CheckFailed):
            agent.choose_runtime(runtimes, "27.0", "18.5")

    def test_failed_command_keeps_failure_and_raw_log(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = agent.Runner.__new__(agent.Runner)
            runner.root = Path(directory)
            runner.output = Path(directory)
            runner.config = {"command_timeout_seconds": 5}
            runner.report = {"commands": []}
            with self.assertRaises(agent.CheckFailed):
                runner.run("failure", ["/bin/sh", "-c", "echo deliberate-failure; exit 7"])
            self.assertEqual(runner.report["commands"][0]["exit_code"], 7)
            self.assertIn("deliberate-failure", (Path(directory) / "failure.log").read_text())

    def test_cleanup_only_uses_owned_uuid(self):
        runner = agent.Runner.__new__(agent.Runner)
        runner.simulator = "EF420D33-9E28-4B7B-9F62-EE2C4BA93DC2"
        runner.report = {}
        with patch.object(agent.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
            runner.cleanup()
        self.assertEqual([call.args[0] for call in run.call_args_list], [
            ["xcrun", "simctl", "shutdown", runner.simulator],
            ["xcrun", "simctl", "delete", runner.simulator],
        ])
        runner.simulator = None
        with patch.object(agent.subprocess, "run") as run:
            runner.cleanup()
        run.assert_not_called()

    def test_cleanup_failure_is_not_silently_ignored(self):
        runner = agent.Runner.__new__(agent.Runner)
        runner.simulator = "EF420D33-9E28-4B7B-9F62-EE2C4BA93DC2"
        runner.report = {}
        with patch.object(agent.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)):
            with self.assertRaises(agent.CheckFailed):
                runner.cleanup()

    def test_timeout_records_command_and_kills_surviving_child(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = agent.Runner.__new__(agent.Runner)
            runner.root = runner.output = Path(directory)
            runner.config = {"command_timeout_seconds": 1}
            runner.report = {"commands": []}
            child_code = "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); print('ready',flush=True); time.sleep(30)"
            parent_code = (
                "import subprocess,sys,time,pathlib; "
                f"p=subprocess.Popen([sys.executable,'-c',{child_code!r}],stdout=subprocess.PIPE,text=True); "
                "p.stdout.readline(); pathlib.Path('child.pid').write_text(str(p.pid)); time.sleep(30)"
            )
            try:
                with self.assertRaises(subprocess.TimeoutExpired):
                    runner.run("timeout", [sys.executable, "-c", parent_code])
                self.assertEqual(runner.report["commands"][0]["status"], "timed_out")
                child = int((Path(directory) / "child.pid").read_text())
                deadline = time.monotonic() + 3
                while time.monotonic() < deadline:
                    state = subprocess.run(["ps", "-o", "stat=", "-p", str(child)], capture_output=True, text=True)
                    if not state.stdout.strip() or state.stdout.strip().startswith("Z"):
                        break
                    time.sleep(0.1)
                else:
                    self.fail("A child survived timeout cleanup")
            finally:
                pidfile = Path(directory) / "child.pid"
                if pidfile.exists():
                    try:
                        os.kill(int(pidfile.read_text()), 9)
                    except ProcessLookupError:
                        pass

    def test_fingerprint_detects_plist_and_xcconfig_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            for name in ("Info.plist", "Debug.xcconfig"):
                path = root / name
                path.write_text("first")
                before = agent.source_fingerprint(root)
                path.write_text("second")
                self.assertNotEqual(before, agent.source_fingerprint(root))

    def test_slot_reports_how_long_the_run_waited(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "slot"
            with agent.build_slot(path, 1, {"owner": "alone"}) as waited:
                self.assertLess(waited, 0.3)
            context = multiprocessing.get_context("fork")
            ready = context.Event()
            process = context.Process(target=hold_slot, args=(str(path), ready, 0.6))
            process.start()
            try:
                self.assertTrue(ready.wait(3))
                with agent.build_slot(path, 10, {"owner": "contender"}) as waited:
                    self.assertGreater(waited, 0.3)
            finally:
                process.join()


BOOTED = {"devices": {"com.apple.CoreSimulator.SimRuntime.iOS-27-2": [
    {"name": "iPhone 18 Pro", "udid": "FOREIGN", "state": "Booted"},
    {"name": "Agent-own", "udid": "OWN", "state": "Booted"},
    {"name": "iPhone 17", "udid": "OFF", "state": "Shutdown"},
]}}
FOREIGN = [{"name": "iPhone 18 Pro", "udid": "FOREIGN"}]
BUDGETS = {"unit_test_seconds": 1, "ui_test_seconds": 60, "package_test_seconds": 1,
           "simulator_tests_seconds": 420}


def new_runner(directory="/nonexistent", **config):
    runner = agent.Runner.__new__(agent.Runner)
    runner.root = runner.output = Path(directory)
    runner.cache = runner.root / "cache"
    runner.config = {"command_timeout_seconds": 30, **config}
    runner.report = {"commands": []}
    runner.strict_warnings = False
    runner.simulator = None
    runner.cases = []
    return runner


class PreflightTests(unittest.TestCase):
    def steps(self, **config):
        runner = new_runner(source_directories=["App"], **config)
        names = []
        runner.run = lambda name, args, **options: names.append(name)
        runner.preflight()
        return names

    def test_problem_log_check_runs_only_when_configured(self):
        self.assertNotIn("problems", self.steps())
        self.assertEqual(self.steps(problem_log={"registry": "Docs/problems.md"})[-1], "problems")


def gate_runner(**config):
    runner = new_runner(**config)
    runner.simulator = "OWN"
    return runner


class FakeTime:
    def __init__(self):
        self.now = 0.0

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class LadderTests(unittest.TestCase):
    def recording(self):
        runner = new_runner(unit_test_targets=["ExampleTests"], ui_test_targets=["ExampleUITests"],
                            packages=["ExampleCore"])
        events = []
        runner.preflight = lambda: events.append("preflight")
        runner.package_tests = lambda pattern=None: events.append("package-tests")
        runner.foreign_gate = lambda refuse: events.append("foreign-gate:" + ("refuse" if refuse else "record"))
        runner.build_for_testing = lambda: events.append("build-for-testing")
        runner.build_app = lambda: events.append("build-app")
        runner.build_release = lambda: events.append("build-release")
        runner.simulator_tests = lambda selectors: events.append("simulator-tests:" + ",".join(selectors))
        runner.check_budgets = lambda: events.append("budgets")
        runner.cleanup = lambda: events.append("cleanup")

        @agent.contextlib.contextmanager
        def slot():
            events.append("slot-taken")
            try:
                yield 0.0
            finally:
                events.append("slot-released")

        return runner, events, slot

    def perform(self, action, **options):
        runner, events, slot = self.recording()
        runner.perform(action, slot, **options)
        return events, runner

    def test_gate_runs_cheap_checks_before_it_takes_the_machine_slot(self):
        events, runner = self.perform("verify")
        self.assertEqual(events, [
            "preflight", "package-tests", "slot-taken", "foreign-gate:refuse", "build-for-testing",
            "foreign-gate:refuse", "simulator-tests:ExampleTests,ExampleUITests", "cleanup",
            "slot-released", "budgets"])
        self.assertEqual(runner.report["action"], "verify")
        self.assertEqual(runner.report["lock_wait_seconds"], 0.0)

    def test_quick_level_leaves_ui_tests_out_and_only_records_foreign_simulators(self):
        events, runner = self.perform("quick")
        self.assertEqual(events, [
            "preflight", "package-tests", "slot-taken", "foreign-gate:record", "build-for-testing",
            "foreign-gate:record", "simulator-tests:ExampleTests", "cleanup", "slot-released", "budgets"])
        self.assertEqual(runner.report["action"], "quick")

    def test_preflight_and_package_levels_never_take_the_slot(self):
        self.assertEqual(self.perform("preflight")[0], ["preflight"])
        self.assertEqual(self.perform("test-core")[0], ["package-tests", "budgets"])

    def test_test_level_runs_only_the_named_tests(self):
        events, runner = self.perform("test", only=["ExampleTests/AppConfigurationTests"])
        self.assertIn("simulator-tests:ExampleTests/AppConfigurationTests", events)
        self.assertNotIn("preflight", events)
        self.assertEqual(runner.report["only"], ["ExampleTests/AppConfigurationTests"])

    def test_unknown_test_target_is_refused_before_any_work(self):
        runner, events, slot = self.recording()
        with self.assertRaises(agent.CheckFailed):
            runner.perform("test", slot, only=["AppConfigurationTests"])
        self.assertEqual(events, [])

    def test_old_configuration_with_test_targets_still_runs_the_gate(self):
        runner, events, slot = self.recording()
        runner.config = {"test_targets": ["ExampleTests", "ExampleUITests"]}
        runner.perform("verify", slot)
        self.assertIn("simulator-tests:ExampleTests,ExampleUITests", events)

    def test_quick_level_needs_the_split_into_unit_and_ui_targets(self):
        runner, events, slot = self.recording()
        runner.config = {"test_targets": ["ExampleTests", "ExampleUITests"]}
        with self.assertRaises(agent.CheckFailed) as refusal:
            runner.perform("quick", slot)
        self.assertIn("unit_test_targets", str(refusal.exception))
        self.assertEqual(events, [])

    def test_package_level_without_a_configured_package_fails(self):
        runner, events, slot = self.recording()
        del runner.config["packages"]
        with self.assertRaises(agent.CheckFailed) as refusal:
            runner.perform("test-core", slot)
        self.assertIn("packages", str(refusal.exception))

    def test_failure_inside_the_slot_cleans_up_releases_it_and_checks_no_budget(self):
        runner, events, slot = self.recording()

        def broken_build():
            events.append("build-for-testing")
            raise agent.CheckFailed("build-for-testing failed (65)")

        runner.build_for_testing = broken_build
        with self.assertRaises(agent.CheckFailed):
            runner.perform("verify", slot)
        self.assertEqual(events, ["preflight", "package-tests", "slot-taken", "foreign-gate:refuse",
                                  "build-for-testing", "cleanup", "slot-released"])

    def test_options_of_another_level_are_refused_before_a_run_starts(self):
        for arguments in (["verify", "--only", "ExampleTests"], ["test", "--filter", "Math"],
                          ["test-core", "--strict-warnings"], ["resolve", "--strict-warnings"]):
            with patch.object(sys, "argv", ["agent.py", *arguments]), \
                    patch.object(agent, "Runner", side_effect=AssertionError("a run started")), \
                    agent.contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                agent.main()

    def test_build_level_compiles_without_a_simulator(self):
        self.assertEqual(self.perform("build")[0],
                         ["slot-taken", "build-for-testing", "cleanup", "slot-released"])

    def test_build_level_of_a_project_without_test_targets_builds_the_app_alone(self):
        runner, events, slot = self.recording()
        runner.config = {}
        runner.perform("build", slot)
        self.assertEqual(events, ["slot-taken", "build-app", "cleanup", "slot-released"])

    def test_app_alone_is_built_with_the_plain_build_action(self):
        runner = new_runner(project="Example.xcodeproj", scheme="Example", configuration="Debug",
                            xcode_jobs=2)
        calls = []
        runner.compile = lambda name, args: calls.append((name, args))
        runner.build_app()
        self.assertEqual([name for name, _ in calls], ["build"])
        self.assertEqual(calls[0][1][-1], "build")
        self.assertNotIn("build-for-testing", calls[0][1])

    def test_quick_level_without_a_unit_test_target_is_refused(self):
        runner, events, slot = self.recording()
        runner.config = {"unit_test_targets": [], "ui_test_targets": ["ExampleUITests"]}
        with self.assertRaises(agent.CheckFailed) as refusal:
            runner.perform("quick", slot)
        self.assertIn("unit_test_targets", str(refusal.exception))
        self.assertEqual(events, [])

    def test_release_level_builds_the_app_a_user_gets(self):
        self.assertEqual(self.perform("build-release")[0],
                         ["slot-taken", "build-release", "cleanup", "slot-released"])
        runner = new_runner(project="Example.xcodeproj", scheme="Example", configuration="Debug",
                            xcode_jobs=4)
        calls = []
        runner.compile = lambda name, args: calls.append((name, args))
        with patch.object(agent.platform, "machine", return_value="arm64"):
            runner.build_release()
        name, args = calls[0]
        self.assertEqual((name, args[-1]), ("build-release", "build"))
        self.assertEqual(args[args.index("-configuration") + 1], "Release")
        self.assertNotIn("Debug", args)
        self.assertIn("ARCHS=arm64", args)
        self.assertTrue(runner.report["release_app"].endswith("Release-iphonesimulator/Example.app"))

    def test_only_filter_must_start_with_a_configured_test_target(self):
        targets = ["ExampleTests", "ExampleUITests"]
        self.assertEqual(agent.only_testing(["ExampleTests/AppConfigurationTests"], targets),
                         ["-only-testing:ExampleTests/AppConfigurationTests"])
        self.assertEqual(agent.only_testing([], targets),
                         ["-only-testing:ExampleTests", "-only-testing:ExampleUITests"])
        with self.assertRaises(agent.CheckFailed):
            agent.only_testing(["AppConfigurationTests"], targets)
        with self.assertRaises(agent.CheckFailed):
            agent.only_testing([], [])

    def test_app_and_test_bundles_compile_once_for_the_host_architecture(self):
        runner = new_runner(project="Example.xcodeproj", scheme="Example", configuration="Debug",
                            xcode_jobs=4)
        runner.simulator = "EF420D33-9E28-4B7B-9F62-EE2C4BA93DC2"
        calls = []
        runner.compile = lambda name, args: calls.append((name, args))
        with patch.object(agent.platform, "machine", return_value="arm64"):
            runner.build_for_testing()
            tests = runner.test_arguments(Path("/out/tests.xcresult"), ["-only-testing:ExampleTests"])
        name, build = calls[0]
        self.assertEqual((name, build[-1]), ("build-for-testing", "build-for-testing"))
        self.assertIn("ARCHS=arm64", build)
        self.assertIn("generic/platform=iOS Simulator", build)
        self.assertEqual(tests[-1], "test-without-building")
        self.assertIn("ARCHS=arm64", tests)
        self.assertIn("platform=iOS Simulator,id=" + runner.simulator, tests)
        self.assertIn("-only-testing:ExampleTests", tests)
        self.assertNotIn("-testPlan", build + tests)
        runner.config["test_plan"] = "Full CI"
        runner.build_for_testing()
        for args in (calls[-1][1], runner.test_arguments(Path("/out/full.xcresult"), [])):
            self.assertEqual(args[args.index("-testPlan") + 1], "Full CI")
        self.assertEqual(runner.report["test_plan"], "Full CI")
        self.assertEqual([word for word in build + tests if word in ("build", "test")], [])


class WarningTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="warning tests [iOS] ")
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.source = f"{self.root}/App Sources/Main.swift:8:9: warning: unused constant"
        self.calls = []

    def build_runner(self, lines, name="run", failure=None, **config):
        runner = new_runner(self.root, project="Example.xcodeproj", scheme="Example", configuration="Debug",
                            xcode_jobs=2, **config)
        runner.output = self.root / ".agent-local/runs" / name
        runner.output.mkdir(parents=True)
        runner.cache = self.root / ".agent-local/cache/test-toolchain"

        def run(command, args):
            self.calls.append(args)
            if lines is not None:
                (runner.output / f"{command}.log").write_text("\n".join(lines) + "\n")
            if failure:
                raise failure

        runner.run = run
        return runner

    def perform(self, runner, action="build", **options):
        with agent.contextlib.redirect_stdout(io.StringIO()) as output:
            runner.perform(action, lambda: agent.contextlib.nullcontext(0), **options)
        return output.getvalue()

    def test_ordinary_build_reports_source_and_other_without_enforcing_even_with_verify_enabled(self):
        dependency = f"{self.root}/.agent-local/cache/SourcePackages/checkouts/Lib/File.swift:3: warning: dependency"
        linker = f"{self.root}/Example.xcodeproj: Example: ld: warning: linker"
        sdk = "/Applications/Xcode.app/SDKs/System/header.h:9: warning: external"
        runner = self.build_runner([self.source, self.source, "8 | code", "  | `- warning: unused constant",
                                    linker, dependency, sdk], warnings={"enforced": True})

        output = self.perform(runner)

        self.assertIn("WARNINGS build: 1 source, 3 other", output)
        self.assertIn(self.source, output)
        warnings = runner.report["warnings"]
        self.assertIs(warnings["enforced"], False)
        self.assertEqual(warnings["source"], [self.source])
        self.assertEqual(warnings["other"], [linker, dependency, sdk])
        self.assertEqual(warnings["log"], str(runner.output / "build.log"))
        args = self.calls[0]
        self.assertEqual(args[args.index("-derivedDataPath") + 1], str(runner.cache / "DerivedData"))

    def test_two_strict_builds_fail_with_warning_and_the_corrected_build_passes_using_fresh_paths(self):
        runners = [self.build_runner([self.source], name) for name in ("first", "second")]
        for runner in runners:
            with self.assertRaisesRegex(agent.CheckFailed, "1 compiler warning.*in project sources"):
                self.perform(runner, strict_warnings=True)
            self.assertEqual(runner.report["warnings"]["source"], [self.source])
            self.assertIs(runner.report["warnings"]["enforced"], True)

        corrected = self.build_runner(["warning: AppIntents metadata skipped"], "corrected")
        self.perform(corrected, strict_warnings=True)
        self.assertEqual(corrected.report["warnings"]["source"], [])
        for runner, args in zip([*runners, corrected], self.calls):
            self.assertEqual(args[args.index("-derivedDataPath") + 1], str(runner.output / "DerivedData"))
            self.assertEqual(args[args.index("-clonedSourcePackagesDirPath") + 1], str(runner.cache / "SourcePackages"))

    def test_source_location_accepts_line_only_and_no_space_before_warning(self):
        source = f"{self.root}/App/Bridge.mm:4:warning: source diagnostic"
        runner = self.build_runner([source])
        self.perform(runner)
        self.assertEqual(runner.report["warnings"]["source"], [source])

    def test_verify_requires_explicit_boolean_and_uses_the_same_derived_data_for_build_and_test(self):
        for name, setting, enforced in [("enabled", {"enforced": True}, True),
                                        ("disabled", {"enforced": False}, False),
                                        ("unset", {}, False), ("string", {"enforced": "true"}, False)]:
            with self.subTest(name=name):
                runner = self.build_runner([], name, test_targets=["ExampleTests"], warnings=setting)
                runner.preflight = lambda: None
                runner.foreign_gate = lambda refuse: None
                runner.simulator = "OWN"
                runner.simulator_tests = lambda selectors: self.calls.append(runner.test_arguments(Path("test"), []))
                runner.cleanup = lambda: None
                self.perform(runner, "verify")

                self.assertIs(runner.report["warnings"]["enforced"], enforced)
                self.assertEqual(runner.report["warnings"]["log"], str(runner.output / "build-for-testing.log"))
                expected = str((runner.output if enforced else runner.cache) / "DerivedData")
                for args in self.calls[-2:]:
                    self.assertEqual(args[args.index("-derivedDataPath") + 1], expected)

    def test_unavailable_log_is_reported_and_only_blocks_a_strict_build(self):
        ordinary = self.build_runner(None, "ordinary")
        self.assertIn("warnings unavailable", self.perform(ordinary))
        self.assertIn("error", ordinary.report["warnings"])
        self.assertNotIn("source", ordinary.report["warnings"])

        strict = self.build_runner(None, "strict")
        with self.assertRaisesRegex(agent.CheckFailed, "Cannot check compiler warnings for build"):
            self.perform(strict, strict_warnings=True)
        self.assertIn("error", strict.report["warnings"])

    def test_failed_build_keeps_its_error_and_reports_diagnostics_or_scan_error(self):
        failure = agent.CheckFailed("build failed (65)")
        for name, lines, key in [("readable", [self.source], "source"), ("unreadable", None, "error")]:
            with self.subTest(name=name):
                runner = self.build_runner(lines, name, failure=failure)
                with self.assertRaisesRegex(agent.CheckFailed, r"build failed \(65\)"):
                    self.perform(runner, strict_warnings=True)
                self.assertIn(key, runner.report["warnings"])

    def test_strict_release_prints_the_app_built_in_fresh_derived_data(self):
        runner = self.build_runner([])
        self.perform(runner, "build-release", strict_warnings=True)
        self.assertEqual(runner.report["release_app"],
                         str(runner.output / "DerivedData/Build/Products/Release-iphonesimulator/Example.app"))


class ForeignSimulatorTests(unittest.TestCase):
    def test_foreign_simulators_are_the_booted_ones_this_run_does_not_own(self):
        self.assertEqual(agent.foreign_simulators(BOOTED, own="OWN"), FOREIGN)
        self.assertEqual(agent.foreign_simulators({"devices": {}}), [])

    def test_gate_waits_for_a_foreign_simulator_then_refuses(self):
        runner, fake = gate_runner(foreign_simulator_wait_seconds=30), FakeTime()
        with patch.dict(os.environ, clear=False) as environment:
            environment.pop("IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS", None)
            with self.assertRaises(agent.CheckFailed) as refusal:
                runner.foreign_gate(True, listing=lambda: BOOTED, clock=fake.clock, sleep=fake.sleep)
        self.assertIn("iPhone 18 Pro", str(refusal.exception))
        self.assertIn("FOREIGN", str(refusal.exception))
        self.assertGreaterEqual(fake.now, 30)
        self.assertEqual(runner.report["foreign_simulators"], FOREIGN)

    def test_gate_starts_when_the_foreign_simulator_leaves_during_the_wait(self):
        runner, fake = gate_runner(foreign_simulator_wait_seconds=600), FakeTime()
        answers = iter([BOOTED, BOOTED, {"devices": {}}])
        with patch.dict(os.environ, clear=False) as environment:
            environment.pop("IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS", None)
            runner.foreign_gate(True, listing=lambda: next(answers), clock=fake.clock, sleep=fake.sleep)
        self.assertEqual(runner.report["foreign_simulators"], [])
        self.assertGreater(runner.report["foreign_wait_seconds"], 0)
        self.assertLess(fake.now, 600)

    def test_second_check_of_a_run_adds_its_wait_to_the_first(self):
        runner, fake = gate_runner(foreign_simulator_wait_seconds=600), FakeTime()
        for _ in range(2):
            answers = iter([BOOTED, {"devices": {}}])
            with patch.dict(os.environ, clear=False) as environment:
                environment.pop("IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS", None)
                runner.foreign_gate(True, listing=lambda: next(answers), clock=fake.clock, sleep=fake.sleep)
        self.assertEqual(runner.report["foreign_wait_seconds"], fake.now)
        self.assertGreater(fake.now, 15)

    def test_second_check_of_a_run_has_only_the_wait_the_first_left(self):
        runner, fake = gate_runner(foreign_simulator_wait_seconds=40), FakeTime()
        answers = iter([BOOTED, {"devices": {}}])
        with patch.dict(os.environ, clear=False) as environment:
            environment.pop("IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS", None)
            runner.foreign_gate(True, listing=lambda: next(answers), clock=fake.clock, sleep=fake.sleep)
            with self.assertRaises(agent.CheckFailed):
                runner.foreign_gate(True, listing=lambda: BOOTED, clock=fake.clock, sleep=fake.sleep)
        self.assertEqual(fake.now, 40)

    def test_working_levels_record_a_foreign_simulator_and_go_on(self):
        runner, fake = gate_runner(foreign_simulator_wait_seconds=600), FakeTime()
        runner.foreign_gate(False, listing=lambda: BOOTED, clock=fake.clock, sleep=fake.sleep)
        self.assertEqual(runner.report["foreign_simulators"], FOREIGN)
        self.assertEqual(fake.now, 0.0)

    def test_configuration_that_names_no_wait_records_a_foreign_simulator_and_runs(self):
        runner, fake = gate_runner(), FakeTime()
        with patch.dict(os.environ, clear=False) as environment:
            environment.pop("IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS", None)
            runner.foreign_gate(True, listing=lambda: BOOTED, clock=fake.clock, sleep=fake.sleep)
        self.assertEqual(runner.report["foreign_simulators"], FOREIGN)
        self.assertEqual(fake.now, 0.0)

    def test_wait_from_the_environment_turns_the_refusal_on_without_the_key(self):
        runner, fake = gate_runner(), FakeTime()
        with patch.dict(os.environ, {"IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS": "30"}):
            with self.assertRaises(agent.CheckFailed):
                runner.foreign_gate(True, listing=lambda: BOOTED, clock=fake.clock, sleep=fake.sleep)
        self.assertEqual(fake.now, 30)

    def test_owner_can_shorten_the_wait_from_the_environment(self):
        runner, fake = gate_runner(foreign_simulator_wait_seconds=600), FakeTime()
        with patch.dict(os.environ, {"IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS": "0"}):
            with self.assertRaises(agent.CheckFailed):
                runner.foreign_gate(True, listing=lambda: BOOTED, clock=fake.clock, sleep=fake.sleep)
        self.assertEqual(fake.now, 0.0)


    def test_wait_from_the_environment_may_be_a_fraction(self):
        runner, fake = gate_runner(foreign_simulator_wait_seconds=600), FakeTime()
        with patch.dict(os.environ, {"IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS": "1.5"}):
            with self.assertRaises(agent.CheckFailed):
                runner.foreign_gate(True, listing=lambda: BOOTED, clock=fake.clock, sleep=fake.sleep)
        self.assertEqual(fake.now, 1.5)

    def test_wait_from_the_environment_that_is_no_number_is_refused_by_name(self):
        runner, fake = gate_runner(foreign_simulator_wait_seconds=600), FakeTime()
        with patch.dict(os.environ, {"IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS": "soon"}):
            with self.assertRaises(agent.CheckFailed) as refusal:
                runner.foreign_gate(True, listing=lambda: {"devices": {}}, clock=fake.clock, sleep=fake.sleep)
        self.assertIn("IOS_AGENT_FOREIGN_LOAD_WAIT_SECONDS", str(refusal.exception))


class BudgetTests(unittest.TestCase):
    def test_result_tree_gives_each_case_its_bundle_kind_and_seconds(self):
        tree = {"testNodes": [{"nodeType": "Test Plan", "name": "Example", "children": [
            {"nodeType": "Unit test bundle", "name": "ExampleTests", "children": [
                {"nodeType": "Test Suite", "name": "AppConfigurationTests", "children": [
                    {"nodeType": "Test Case", "name": "minimumIOSIs26()", "durationInSeconds": 0.25,
                     "nodeIdentifier": "AppConfigurationTests/minimumIOSIs26()"}]}]},
            {"nodeType": "UI test bundle", "name": "ExampleUITests", "children": [
                {"nodeType": "Test Suite", "name": "LaunchSmokeTests", "children": [
                    {"nodeType": "Test Case", "name": "testAppLaunchesToRootContent()",
                     "nodeIdentifier": "LaunchSmokeTests/testAppLaunchesToRootContent()",
                     "durationInSeconds": 6.5, "children": [
                         {"nodeType": "Device", "name": "Agent", "durationInSeconds": 6.5}]}]}]}]}]}
        self.assertEqual(agent.result_cases(tree), [
            {"name": "ExampleTests/AppConfigurationTests/minimumIOSIs26()", "kind": "unit", "seconds": 0.25},
            {"name": "ExampleUITests/LaunchSmokeTests/testAppLaunchesToRootContent()", "kind": "ui",
             "seconds": 6.5}])

    def test_result_tree_without_durations_is_told_apart_from_fast_tests(self):
        tree = {"testNodes": [{"nodeType": "Unit test bundle", "name": "ExampleTests", "children": [
            {"nodeType": "Test Case", "name": "first()", "result": "Passed"},
            {"nodeType": "Test Case", "name": "second()", "result": "Passed"}]}]}
        self.assertEqual([case["seconds"] for case in agent.result_cases(tree)], [None, None])

    def test_budgets_cannot_pass_on_results_that_carry_no_durations(self):
        runner = new_runner(budgets=BUDGETS)
        runner.cases = [{"name": "ExampleTests/first()", "kind": "unit", "seconds": None},
                        {"name": "ExampleTests/second()", "kind": "unit", "seconds": None}]
        with patch("sys.stdout", io.StringIO()), self.assertRaises(agent.CheckFailed) as failure:
            runner.check_budgets()
        self.assertIn("ExampleTests/second() has no recorded duration", str(failure.exception))

    def test_one_unknown_duration_is_reported_only_against_its_own_budget(self):
        runner = new_runner(budgets={"unit_test_seconds": 1, "enforced": False})
        runner.cases = [{"name": "unknown", "kind": "unit", "seconds": None},
                        {"name": "zero", "kind": "unit", "seconds": 0.0},
                        {"name": "fast", "kind": "unit", "seconds": 0.2},
                        {"name": "other", "kind": "ui", "seconds": None}]
        runner.check_budgets()
        self.assertEqual(runner.report["untimed_test_names"], ["unknown", "other"])
        self.assertEqual(runner.report["budget_violations"], ["unknown has no recorded duration for its unit budget"])
        self.assertEqual([case["seconds"] for case in runner.report["slowest_tests"]], [0.2, 0.0])
        runner.config["budgets"]["enforced"] = True
        with self.assertRaisesRegex(agent.CheckFailed, "unknown has no recorded duration"):
            runner.check_budgets()

    def test_package_report_gives_each_case_its_seconds(self):
        report = ('<?xml version="1.0" encoding="UTF-8"?><testsuites><testsuite name="TestResults" tests="2">'
                  '<testcase classname="CoreTests.MathTests" name="doubles()" time="0.25" />'
                  '<testcase classname="CoreTests.MathTests" name="slow()" time="1.5" />'
                  '</testsuite></testsuites>')
        self.assertEqual(agent.package_cases(report), [
            {"name": "CoreTests.MathTests/doubles()", "kind": "package", "seconds": 0.25},
            {"name": "CoreTests.MathTests/slow()", "kind": "package", "seconds": 1.5}])

    def test_unlisted_simulator_cases_only_affect_configured_per_test_budgets(self):
        runner = new_runner()
        runner.report["unlisted_simulator_tests"] = 3
        runner.check_budgets()
        self.assertEqual(runner.report["budget_violations"], [])
        runner.config["budgets"] = {"ui_test_seconds": 60}
        with self.assertRaisesRegex(agent.CheckFailed, "xcresult lists no test cases"):
            runner.check_budgets()

    def test_run_over_budget_fails_and_names_each_slow_test(self):
        runner = new_runner(budgets=BUDGETS)
        runner.cases = [
            {"name": "ExampleTests/A/fast()", "kind": "unit", "seconds": 0.2},
            {"name": "ExampleTests/A/slow()", "kind": "unit", "seconds": 1.4},
            {"name": "ExampleUITests/B/testFlow()", "kind": "ui", "seconds": 59.0},
            {"name": "ExampleUITests/B/testLongFlow()", "kind": "ui", "seconds": 61.5},
            {"name": "CoreTests.C/math()", "kind": "package", "seconds": 2.0},
        ]
        runner.report["commands"] = [{"name": "test", "seconds": 431.0}]
        with self.assertRaises(agent.CheckFailed):
            runner.check_budgets()
        self.assertEqual(runner.report["budget_violations"], [
            "ExampleUITests/B/testLongFlow() took 61.50 s; a ui test has 60 s",
            "CoreTests.C/math() took 2.00 s; a package test has 1 s",
            "ExampleTests/A/slow() took 1.40 s; a unit test has 1 s",
            "simulator tests took 431 s; the run has 420 s",
        ])
        self.assertEqual([case["name"] for case in runner.report["slowest_tests"]][:2],
                         ["ExampleUITests/B/testLongFlow()", "ExampleUITests/B/testFlow()"])

    def test_run_inside_budget_passes_and_still_lists_the_slowest_tests(self):
        runner = new_runner(budgets=BUDGETS)
        runner.cases = [{"name": "ExampleUITests/B/testFlow()", "kind": "ui", "seconds": 25.5}]
        runner.report["commands"] = [{"name": "test", "seconds": 103.0}]
        runner.check_budgets()
        self.assertEqual(runner.report["budget_violations"], [])
        self.assertEqual(runner.report["slowest_tests"], runner.cases)


    def test_budgets_that_are_not_enforced_report_every_violation_and_pass(self):
        runner = new_runner(budgets={**BUDGETS, "enforced": False})
        runner.cases = [{"name": "ExampleTests/A/slow()", "kind": "unit", "seconds": 1.4}]
        runner.report["commands"] = [{"name": "test", "seconds": 431.0}]
        with agent.contextlib.redirect_stdout(io.StringIO()) as printed:
            runner.check_budgets()
        self.assertEqual(runner.report["budget_violations"], [
            "ExampleTests/A/slow() took 1.40 s; a unit test has 1 s",
            "simulator tests took 431 s; the run has 420 s"])
        self.assertIs(runner.report["budgets_enforced"], False)
        self.assertIn("WARNING", printed.getvalue())
        self.assertIn("ExampleTests/A/slow()", printed.getvalue())

    def test_enforced_budgets_are_recorded_as_enforced(self):
        runner = new_runner(budgets=BUDGETS)
        runner.check_budgets()
        self.assertIs(runner.report["budgets_enforced"], True)

    def test_configuration_without_budgets_checks_none(self):
        runner = new_runner()
        runner.cases = [{"name": "ExampleUITests/B/testLongFlow()", "kind": "ui", "seconds": 900.0}]
        runner.report["commands"] = [{"name": "test", "seconds": 5000.0}]
        runner.check_budgets()
        self.assertEqual(runner.report["budget_violations"], [])


class WatchdogTests(unittest.TestCase):
    def test_silent_command_is_stopped_as_stalled(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = new_runner(directory, stall_seconds=0.5)
            code = "import time; print('started', flush=True); time.sleep(30)"
            with self.assertRaises(agent.CheckFailed) as stalled:
                runner.run("silent", [sys.executable, "-c", code])
            self.assertEqual(runner.report["commands"][0]["status"], "stalled")
            self.assertIn("no output for", str(stalled.exception))
            self.assertLess(runner.report["commands"][0]["seconds"], 10)

    def test_command_that_keeps_writing_outlives_the_stall_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = new_runner(directory, stall_seconds=0.6)
            code = "import time\nfor _ in range(6):\n  print('tick', flush=True)\n  time.sleep(0.2)"
            runner.run("chatty", [sys.executable, "-c", code])
            self.assertEqual(runner.report["commands"][0]["status"], "completed")

    def test_hanging_log_formatter_does_not_hang_or_fail_the_command(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = new_runner(directory)
            log = Path(directory) / "build.log"
            log.write_text("raw\n")
            limits = []

            def formatter(args, **options):
                limits.append(options.get("timeout"))
                raise subprocess.TimeoutExpired(args, options.get("timeout"))

            with patch.object(agent.shutil, "which", return_value="/usr/bin/xcbeautify"), \
                    patch.object(agent.subprocess, "run", side_effect=formatter):
                runner.readable("build", log)
            self.assertEqual(len(limits), 1)
            self.assertIsNotNone(limits[0])


class PackageTests(unittest.TestCase):
    def setUp(self):
        capture_patch = patch.object(agent, "capture")
        self.describe = capture_patch.start()
        self.addCleanup(capture_patch.stop)
        self.describe.return_value = json.dumps({"targets": [
            {"type": "test", "path": "Checks", "sources": ["MathTests.swift"]}]})

    def package(self, directory, with_tests):
        if not with_tests:
            self.describe.return_value = json.dumps({"targets": [
                {"type": "library", "sources": ["Core.swift"]}, {"type": "test", "sources": []}]})
        return new_runner(directory, packages=["Core"])

    def test_package_tests_build_and_run_on_the_host_without_xcodebuild(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.package(directory, with_tests=True)
            calls = []

            def run(name, args, timeout=None):
                calls.append((name, args))
                if name == "package-test-Core":
                    (runner.output / "package-Core-swift-testing.xml").write_text(
                        '<testsuites><testsuite tests="1">'
                        '<testcase classname="CoreTests.MathTests" name="doubles()" time="0.01" />'
                        '</testsuite></testsuites>')

            runner.run = run
            runner.package_tests("MathTests")
            self.describe.assert_called_once_with(
                ["swift", "package", "--package-path", "Core", "--scratch-path",
                 str(runner.cache / "packages/Core"), "describe", "--type", "json"],
                runner.root, timeout=30)
            self.assertEqual([name for name, _ in calls], ["package-build-Core", "package-test-Core"])
            build, test = calls[0][1], calls[1][1]
            self.assertEqual(build[:2], ["swift", "build"])
            self.assertIn("--build-tests", build)
            self.assertEqual(test[:2], ["swift", "test"])
            self.assertIn("--skip-build", test)
            self.assertIn("--parallel", test)
            self.assertEqual(test[test.index("--num-workers") + 1], "1")
            self.assertEqual(test[test.index("--filter") + 1], "MathTests")
            for args in (build, test):
                self.assertEqual(args[args.index("--package-path") + 1], "Core")
                self.assertTrue(args[args.index("--scratch-path") + 1].startswith(str(runner.cache)))
            self.assertEqual(runner.report["package_tests"], {"Core": {"tests": 1}})
            self.assertEqual(runner.cases, [
                {"name": "CoreTests.MathTests/doubles()", "kind": "package", "seconds": 0.01}])

    def two_packages(self, directory):
        root = Path(directory)
        runner = new_runner(directory, packages=["Packages/Core", "Packages/CoreUI"])
        runner.output = root / "run"
        runner.output.mkdir()
        return runner

    def reports(self, runner, counts):
        names = []

        def run(name, args, timeout=None):
            names.append(name)
            if name.startswith("package-test-"):
                cases = "".join(f'<testcase classname="T" name="t{index}()" time="0.01" />'
                                for index in range(counts[name]))
                Path(args[args.index("--xunit-output") + 1]).write_text(
                    f"<testsuites><testsuite>{cases}</testsuite></testsuites>")

        runner.run = run
        return names

    def test_package_in_a_subfolder_keeps_its_logs_and_reports_in_the_run_folder(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.two_packages(directory)
            names = self.reports(runner, {"package-test-Packages-Core": 2, "package-test-Packages-CoreUI": 3})
            runner.package_tests()
            self.assertEqual(names, ["package-build-Packages-Core", "package-test-Packages-Core",
                                     "package-build-Packages-CoreUI", "package-test-Packages-CoreUI"])
            self.assertEqual(sorted(path.name for path in runner.output.iterdir()),
                             ["package-Packages-Core.xml", "package-Packages-CoreUI.xml"])

    def test_package_counts_its_own_tests_beside_a_package_with_a_longer_name(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.two_packages(directory)
            runner.config["packages"].reverse()
            self.reports(runner, {"package-test-Packages-Core": 2, "package-test-Packages-CoreUI": 3})
            runner.package_tests()
            self.assertEqual(runner.report["package_tests"],
                             {"Packages/CoreUI": {"tests": 3}, "Packages/Core": {"tests": 2}})

    def test_filter_may_match_tests_of_one_package_only(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.two_packages(directory)
            self.reports(runner, {"package-test-Packages-Core": 0, "package-test-Packages-CoreUI": 1})
            with patch("sys.stdout", io.StringIO()):
                runner.package_tests("ButtonTests")
            self.assertEqual(runner.report["package_tests"],
                             {"Packages/Core": {"tests": 0}, "Packages/CoreUI": {"tests": 1}})

    def test_filter_that_matches_no_test_in_any_package_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.two_packages(directory)
            self.reports(runner, {"package-test-Packages-Core": 0, "package-test-Packages-CoreUI": 0})
            with patch("sys.stdout", io.StringIO()), self.assertRaises(agent.CheckFailed) as failure:
                runner.package_tests("NoSuchTests")
            self.assertIn("NoSuchTests", str(failure.exception))

    def test_package_without_test_files_is_built_and_claims_no_tests(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.package(directory, with_tests=False)
            names = []
            runner.run = lambda name, args, timeout=None: names.append(name)
            runner.package_tests()
            self.assertEqual(names, ["package-build-Core"])
            self.assertEqual(runner.report["package_tests"], {"Core": {"tests": 0}})

    def test_package_whose_test_files_run_no_test_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            runner = self.package(directory, with_tests=True)
            runner.run = lambda name, args, timeout=None: None
            with self.assertRaises(agent.CheckFailed):
                runner.package_tests()


if __name__ == "__main__":
    unittest.main()
