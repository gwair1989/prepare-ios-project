"""Exercise the installed runner against an actual Swift package on a Mac with Xcode."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


RUNNER = Path(__file__).resolve().parents[1] / "assets/harness/scripts/agent.py"


class SwiftPackageIntegrationTests(unittest.TestCase):
    def test_custom_test_target(self):
        with tempfile.TemporaryDirectory(prefix="ios package checks ") as directory:
            root = Path(directory)
            for name in ("config", "scripts", "Core/Sources/Core", "Core/Checks"):
                (root / name).mkdir(parents=True)
            shutil.copy2(RUNNER, root / "scripts/agent.py")
            (root / ".gitignore").write_text(".agent-local/\n")
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            (root / "config/agent-build.json").write_text(json.dumps({
                "packages": ["Core"], "command_timeout_seconds": 180}))
            (root / "Core/Package.swift").write_text(
                '// swift-tools-version: 6.0\nimport PackageDescription\n'
                'let package = Package(name: "Core", targets: [\n'
                '    .target(name: "Core"),\n'
                '    .testTarget(name: "CoreTests", dependencies: ["Core"], path: "Checks")\n'
                '])\n')
            (root / "Core/Sources/Core/Value.swift").write_text("public enum Value {}\n")
            source = root / "Core/Checks/ValueTests.swift"
            for assertion, expected in [('XCTFail("audit marker")', 1), ("XCTAssertTrue(true)", 0), (None, 0)]:
                with self.subTest(assertion=assertion):
                    if assertion:
                        source.write_text("import XCTest\nfinal class ValueTests: XCTestCase {\n"
                                          f"    func testValue() {{ {assertion} }}\n}}\n")
                    else:
                        source.unlink()
                    run = subprocess.run([sys.executable, "scripts/agent.py", "test-core"], cwd=root,
                                         text=True, capture_output=True, timeout=300)
                    self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
                    manifest_path = next(line[7:] for line in run.stdout.splitlines() if line.startswith("REPORT "))
                    report = json.loads(Path(manifest_path).read_text())
                    if expected:
                        self.assertEqual(report["commands"][-1]["name"], "package-test-Core")
                        self.assertIn("audit marker", Path(report["commands"][-1]["log"]).read_text())
                    else:
                        self.assertEqual(report["package_tests"]["Core"]["tests"], int(assertion is not None))


if __name__ == "__main__":
    unittest.main()
