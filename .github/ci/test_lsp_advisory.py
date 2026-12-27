from collections import Counter
from pathlib import Path
import unittest
import tempfile
import sys
from unittest.mock import patch
from lsp_advisory import InvalidAnalysis, capture, parse_log, read_capture, report

ROOT = None
START = "[INFO] Loading definitions file: @roblox - /bin/globalTypes.d.luau\n"
WARN = "[WARN] client does not allow didChangeWatchedFiles registration - automatic updating on sourcemap changes disabled\n"


def diag(path="src/Main.luau", row=1, kind="TypeError", message="Expected number, got string"):
    return f"{path}({row},2): {kind}: {message}\n"


class AdvisoryTests(unittest.TestCase):
    def setUp(self):
        global ROOT
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        ROOT = Path(self.temp.name) / "source"
        self.other = Path(self.temp.name) / "other"
        for root in (ROOT, self.other):
            (root / "src").mkdir(parents=True)
            for file in ("Main.luau", "Different.luau"):
                (root / "src" / file).write_text("local a = 1\n" * 50)

    def test_line_and_absolute_checkout_shift(self):
        (ROOT / "src/Main.luau").write_text("function one()\nlocal value = 1\nreturn value\nend\n")
        (self.other / "src/Main.luau").write_text("-- new header\n" + (ROOT / "src/Main.luau").read_text())
        old = parse_log(START + WARN + diag(str(ROOT / "src/Main.luau"), 2), ROOT, 1)
        new = parse_log(START + WARN + diag(str(self.other / "src/Main.luau"), 3), self.other, 1)
        self.assertEqual(report(old, new), (Counter(), Counter()))

    def test_multiset_same_count_different_diagnostic_is_new(self):
        old = parse_log(START + diag(message="First"), ROOT, 1)
        new = parse_log(START + diag(message="Second"), ROOT, 1)
        added, removed = report(old, new)
        self.assertEqual((sum(added.values()), sum(removed.values())), (1, 1))

    def test_same_diagnostic_more_instances_is_new(self):
        old = parse_log(START + diag(), ROOT, 1)
        new = parse_log(START + diag() + diag(row=8), ROOT, 1)
        self.assertEqual(sum(report(old, new)[0].values()), 1)

    def test_removed_debt_succeeds(self):
        old = parse_log(START + diag() + diag(message="Second"), ROOT, 1)
        new = parse_log(START + diag(), ROOT, 1)
        self.assertFalse(report(old, new)[0])
        self.assertEqual(sum(report(old, new)[1].values()), 1)

    def test_full_multiline_details_matter(self):
        old = parse_log(START + diag(message="Expected type:") + "\t'number'\nbut got\n\t'string'\n", ROOT, 1)
        new = parse_log(START + diag(message="Expected type:") + "\t'number'\nbut got\n\t'boolean'\n", ROOT, 1)
        self.assertEqual(sum(report(old, new)[0].values()), 1)

    def test_same_message_different_source_line_is_new(self):
        old = parse_log(START + diag(), ROOT, 1)
        (ROOT / "src/Main.luau").write_text("local other = 2\n")
        new = parse_log(START + diag(), ROOT, 1)
        self.assertEqual(sum(report(old, new)[0].values()), 1)

    def test_unstable_type_graph_display_normalizes_only_graph(self):
        old = parse_log(START + diag(message="Expected this to be 't1 where t1 = { read a: T }... *TRUNCATED*', but got 'string'"), ROOT, 1)
        same = parse_log(START + diag(message="Expected this to be 't17 where t17 = { read z: U }... *TRUNCATED*', but got 'string'"), ROOT, 1)
        changed = parse_log(START + diag(message="Expected this to be 't17 where t17 = { read z: U }... *TRUNCATED*', but got 'number'"), ROOT, 1)
        self.assertEqual(report(old, same), (Counter(), Counter()))
        self.assertEqual(sum(report(old, changed)[0].values()), 1)

    def test_error_moves_between_distinct_functions(self):
        old_text = "function first(raw: string)\nlocal value: number = raw\nreturn value\nend\nfunction second(raw: number)\nlocal value: number = raw\nreturn value\nend\n"
        new_text = old_text.replace("first(raw: string)", "first(raw: number)").replace("second(raw: number)", "second(raw: string)")
        (ROOT / "src/Main.luau").write_text(old_text)
        (self.other / "src/Main.luau").write_text(new_text)
        old = parse_log(START + diag(row=2), ROOT, 1)
        new = parse_log(START + diag(row=6), self.other, 1)
        a, r = report(old, new)
        self.assertEqual((sum(a.values()), sum(r.values())), (1, 1))

    def test_exact_file_same_text_different_occurrence_not_equivalent(self):
        old = parse_log(START + diag(row=2), ROOT, 1)
        new = parse_log(START + diag(row=6), ROOT, 1)
        self.assertEqual(sum(report(old, new)[0].values()), 1)

    def test_ambiguous_duplicate_block_is_not_matched(self):
        old = parse_log(START + diag(row=8), ROOT, 1)
        (self.other / "src/Main.luau").write_text("local a = 1\n" * 51)
        new = parse_log(START + diag(row=9), self.other, 1)
        self.assertEqual(sum(report(old, new)[0].values()), 1)

    def test_different_paths_are_new(self):
        old = parse_log(START + diag(), ROOT, 1)
        new = parse_log(START + diag(path="src/Different.luau"), ROOT, 1)
        self.assertEqual(sum(report(old, new)[0].values()), 1)

    def test_clean_and_lint_only(self):
        self.assertFalse(parse_log(START, ROOT, 0).counts)
        self.assertEqual(sum(parse_log(START + diag(kind="LocalUnused"), ROOT, 0).counts.values()), 1)

    def test_capture_rejects_valid_prefix_even_with_diagnostic_exit(self):
        log = ROOT / "log"
        receipt = ROOT / "receipt"
        data = START + diag() + diag(row=2)
        self.assertEqual(capture(log, receipt, 3, [sys.executable, "-c", f"import sys; print({data!r}, end=''); sys.exit(1)"]), 0)
        text, rc = read_capture(log, receipt, Path.cwd())
        self.assertEqual((text, rc), (data, 1))
        # Valid complete diagnostic prefix, even with a final newline, cannot
        # pass the same independently captured byte-count and digest receipt.
        log.write_text(START + diag())
        with self.assertRaises(InvalidAnalysis):
            read_capture(log, receipt, Path.cwd())

    def test_capture_timeout_preserves_output_but_is_not_evidence(self):
        log = ROOT / "log"
        receipt = ROOT / "receipt"
        data = START + diag()
        self.assertEqual(capture(log, receipt, 1, [sys.executable, "-u", "-c", f"import time; print({data!r}, end=''); time.sleep(10)"]), 1)
        self.assertEqual(log.read_text(), data)
        with self.assertRaises(InvalidAnalysis):
            read_capture(log, receipt, Path.cwd())

    def test_capture_size_limit_never_accepts_partial_output(self):
        log = ROOT / "log"
        receipt = ROOT / "receipt"
        with patch("lsp_advisory.MAX_LOG_BYTES", 128):
            self.assertEqual(capture(log, receipt, 3, [sys.executable, "-c", "print('x' * 4096)"]), 1)
            self.assertEqual(log.stat().st_size, 128)
            with self.assertRaises(InvalidAnalysis):
                read_capture(log, receipt, Path.cwd())

    def test_missing_final_newline_fails_closed(self):
        with self.assertRaises(InvalidAnalysis):
            parse_log((START + diag()).rstrip("\n"), ROOT, 1)

    def test_real_failures_are_never_debt(self):
        for rc in (124, 126, 127, 137, 139):
            with self.subTest(rc=rc):
                with self.assertRaises(InvalidAnalysis):
                    parse_log(START + diag(), ROOT, rc)
        for data, rc in [
            ("", 0), (START, 1), (START + diag(), 0),
            (START + diag() + "[ERROR] Cannot load sourcemap\n", 1),
            (START + diag() + "Segmentation fault\n", 1),
            (START + diag() + "unexpected output\n", 1),
            (START + diag(kind="SyntaxError"), 1),
            (START + diag(path="/outside/file.luau"), 1),
            (START + diag(path="src/../file.luau"), 1),
        ]:
            with self.subTest(data=data, rc=rc):
                with self.assertRaises(InvalidAnalysis):
                    parse_log(data, ROOT, rc)


if __name__ == "__main__":
    unittest.main()
