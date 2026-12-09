import importlib.util
from pathlib import Path
import tempfile
import textwrap
import unittest


spec = importlib.util.spec_from_file_location(
    "check_problems", Path(__file__).parents[1] / "check_problems.py")
check_problems = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_problems)

HEADER = check_problems.REGISTRY_HEADER + "\n| --- | --- | --- | --- | --- | --- | --- |\n"
ENTRY = textwrap.dedent(
    """\
    ### {id} · environment

    - Symptom: step, SHA, run id, log line.
    - Cause: the cause.
    - Attempts: one; repeats: 0.
    - Cost: 2 min measured.
    - State: closed.
    - Prevention: the rule; owner: the integrator.
    - Repeat of: {repeat}
    """
)


class ProblemLogTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        self.settings = {}
        self.registry("")

    def tearDown(self):
        self.directory.cleanup()

    def registry(self, rows):
        (self.root / "Docs").mkdir(exist_ok=True)
        (self.root / "Docs/problems.md").write_text("# Registry\n\n" + HEADER + rows)

    def change(self, name, log, status="done"):
        change = self.root / "Docs/changes" / name
        change.mkdir(parents=True, exist_ok=True)
        (change / "spec.md").write_text(f"Status: {status}\n")
        (change / "verification.md").write_text(f"# V\n\n## Problems and attempts\n\n{log}\n")

    def entry(self, entry_id, repeat="none"):
        return ENTRY.format(id=entry_id, repeat=repeat)

    def errors(self):
        return check_problems.check(self.root, self.settings)

    def assert_error(self, fragment):
        errors = self.errors()
        self.assertTrue(any(fragment in error for error in errors), (fragment, errors))

    def test_no_problems_passes_and_a_done_change_needs_its_entries_registered(self):
        self.change("0001-start", "No problems.")
        self.change("0002-login", self.entry("0002-P1"))
        self.assert_error("0002-P1 is not registered")
        self.registry("| 0002-P1 | environment | Lock | 0002-P1 | closed | — | Rule |\n")
        self.assertEqual(self.errors(), [])

    def test_an_active_change_is_checked_but_not_yet_registered(self):
        self.change("0002-login", self.entry("0002-P1"), status="active")
        self.assertEqual(self.errors(), [])
        self.change("0002-login", "- Something broke.", status="active")
        self.assert_error("the log is 'No problems.' or entries")

    def test_entry_format(self):
        log = self.entry("0002-P1").replace("- Cost: 2 min measured.\n", "- Cause: again.\n")
        self.change("0002-login", log.replace("environment", "weather"))
        self.assert_error("0002-P1: needs '- Cost: …'")
        self.assert_error("0002-P1: repeats '- Cause:'")
        self.assert_error("category 'weather'")
        self.change("0003-sync", self.entry("0002-P7"))
        self.assert_error("entry id 0002-P7 must be 0003-P<n>")

    def test_a_malformed_heading_is_never_merged_into_the_entry_above(self):
        second = self.entry("0002-P2").replace(" · ", " - ")
        self.change("0002-login", self.entry("0002-P1") + "\n" + second)
        self.assert_error("heading '### 0002-P2 - environment' is not")
        self.change("0002-login", self.entry("0002-P1") + "\n## " + self.entry("0002-P2")[4:])
        self.assert_error("an entry heading sits outside the section or not at level ###")

    def test_headings_inside_a_code_block_are_not_headings(self):
        block = "```sh\n# retry\n## retry\n### 0002-P9 · tool\nscripts/verify\n```\n"
        log = self.entry("0002-P1").replace("- Cause:", block + "- Cause:")
        self.change("0002-login", log, status="active")
        self.assertEqual(self.errors(), [])

    def test_a_duplicate_entry_is_reported_as_such(self):
        self.change("0002-login", self.entry("0002-P1") + "\n" + self.entry("0002-P1"), status="active")
        self.assert_error("duplicate entry 0002-P1")
        self.assertFalse(any("not at level ###" in error for error in self.errors()))

    def test_a_done_change_without_the_section_fails_and_legacy_logs_are_skipped(self):
        change = self.root / "Docs/changes/0002-login"
        change.mkdir(parents=True)
        (change / "spec.md").write_text("Status: done\n")
        (change / "verification.md").write_text("# V\n")
        self.assert_error("needs '## Problems and attempts'")
        self.settings = {"legacy": ["0002"]}
        self.assertEqual(self.errors(), [])

    def test_a_status_table_decides_registration(self):
        (self.root / "Docs/plan.md").parent.mkdir(exist_ok=True)
        (self.root / "Docs/plan.md").write_text(
            "| Change | Status |\n| --- | --- |\n| 0002-login | active |\n")
        self.settings = {"status_table": "Docs/plan.md"}
        self.change("0002-login", self.entry("0002-P1"))
        self.change("0009-own-fix", self.entry("0009-P1"))
        errors = self.errors()
        self.assertFalse(any("0002-P1 is not registered" in error for error in errors), errors)
        self.assertTrue(any("0009-P1 is not registered" in error for error in errors), errors)

    def test_done_requires_file_and_section_from_the_effective_status(self):
        self.settings = {"status_table": "Docs/status.md"}
        table = self.root / "Docs/status.md"
        self.change("0001-login", "No problems.")
        verification = self.root / "Docs/changes/0001-login/verification.md"
        verification.unlink()
        table.write_text("")
        self.assert_error("missing verification file")
        table.write_text("| 0001-login | active |\n")
        self.assertEqual(self.errors(), [])
        self.change("0001-login", "No problems.", status="active")
        table.write_text("| 0001-login | done |\n")
        verification.write_text("# Verification\n")
        self.assert_error("needs '## Problems and attempts'")
        verification.unlink()
        self.assert_error("missing verification file")
        self.settings["legacy"] = ["0001"]
        self.assertEqual(self.errors(), [])

    def test_repeats_name_a_known_entry_and_join_the_row_of_their_cause(self):
        self.change("0002-login", self.entry("0002-P1"), status="active")
        self.change("0003-sync", self.entry("0003-P1", repeat="0001-P9"), status="active")
        self.assert_error("'Repeat of' 0001-P9 is no entry and no cause")
        self.change("0003-sync", self.entry("0003-P1", repeat="0002-P1"), status="active")
        self.registry(
            "| 0002-P1 | environment | Lock | 0002-P1 | closed | — | Rule |\n"
            "| 0003-P1 | environment | Lock | 0003-P1 | closed | — | Rule |\n"
        )
        self.assert_error("0003-P1 repeats 0002-P1 under another cause")
        self.registry("| 0002-P1 | environment | Lock | 0002-P1, 0003-P1 | open | me | Rule |\n")
        self.assertEqual(self.errors(), [])

    def test_registry_rows(self):
        self.change("0002-login", self.entry("0002-P1"), status="active")
        self.registry(
            "| 0002-P1 | environment | Lock | 0002-P1, 0002-P2 | open | — | Rule |\n"
            "| 0002-P3 | tool | Slow | 0002-P4, 0002-P3 | stuck | — | — |\n"
            "| 0007-P1 | tool | Slow | 0007-P1, 0002-P1 | closed | — | Rule |\n"
        )
        for fragment in (
            "0002-P1: an open cause needs an owner",
            "0002-P2 is not an entry of its change",
            "0002-P3: 'Seen in' lists entry ids, the cause first",
            "0002-P3: state is open or closed",
            "0002-P3: needs a summary and a prevention",
            "0007-P1 names no change folder",
            "0002-P1 is listed under two causes",
        ):
            self.assert_error(fragment)

    def test_an_archived_folder_keeps_the_id_prefix_of_its_change(self):
        self.settings = {"changes": ["openspec/changes/*", "openspec/changes/archive/*"]}
        change = self.root / "openspec/changes/archive/2026-12-09-add-login"
        change.mkdir(parents=True)
        (change / "verification.md").write_text(
            "Status: done\n\n## Problems and attempts\n\n" + self.entry("add-login-P1"))
        self.settings["spec"] = "verification.md"
        self.registry("| add-login-P1 | tool | Lock | add-login-P1 | closed | — | Rule |\n")
        self.assertEqual(self.errors(), [])

    def test_named_change_folders_use_their_name_as_the_id_prefix(self):
        self.settings = {"changes": "openspec/changes/*"}
        change = self.root / "openspec/changes/add-login"
        change.mkdir(parents=True)
        (change / "spec.md").write_text("Status: active\n")
        (change / "verification.md").write_text(
            "## Problems and attempts\n\n" + self.entry("add-login-P1"))
        self.assertEqual(self.errors(), [])


if __name__ == "__main__":
    unittest.main()
