"""Tests for the LitMatrix literature comparison tool."""
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "lit-matrix" / "scripts" / "lit_matrix.py"
spec = importlib.util.spec_from_file_location("lit_matrix", SCRIPT)
lm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lm)

COMPLETE = """---
key: a2024
title: Paper A
year: 2024
venue: Venue
method: MethodA
datasets: [D1, D2]
metrics: [acc, latency]
limitations: Synthetic only.
---
Notes.
"""


def run(args):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = lm.main(args)
    return code, out.getvalue(), err.getvalue()


class LitMatrixTests(unittest.TestCase):
    def test_parse_frontmatter_and_lists(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "a.md"
            path.write_text(COMPLETE, encoding="utf-8")
            entry = lm.parse_note(path)
        self.assertEqual(entry["key"], "a2024")
        self.assertEqual(entry["title"], "Paper A")
        self.assertEqual(entry["datasets"], ["D1", "D2"])
        self.assertEqual(entry["metrics"], ["acc", "latency"])
        self.assertEqual(entry["limitations"], "Synthetic only.")

    def test_parse_fallback_bullet_metadata(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "wang2022.md"
            path.write_text("# Wang\n\n- key: wang\n- title: T\n- year: 2022\n- method: M\n- datasets: A，B\n- metrics: m1; m2\n", encoding="utf-8")
            entry = lm.parse_note(path)
        self.assertEqual(entry["key"], "wang")
        self.assertEqual(entry["datasets"], ["A", "B"])
        self.assertEqual(entry["metrics"], ["m1", "m2"])

    def test_split_list_variants(self):
        self.assertEqual(lm.split_list("[a, b]"), ["a", "b"])
        self.assertEqual(lm.split_list("a，b、c；d;e"), ["a", "b", "c", "d", "e"])
        self.assertEqual(lm.split_list(" single "), ["single"])

    def test_audit_clean_and_missing_fields(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.md").write_text(COMPLETE, encoding="utf-8")
            report = lm.audit_entries(lm.collect_notes(root))
            self.assertEqual(report["issues"], [])
            self.assertEqual(report["summary"]["notes"], 1)

            (root / "b.md").write_text("---\nkey: b\ntitle: B\nyear: 2023\n---\n", encoding="utf-8")
            report = lm.audit_entries(lm.collect_notes(root))
        codes = [item["code"] for item in report["issues"]]
        self.assertEqual(codes.count("MISSING_FIELD"), 3)
        self.assertIn("MISSING_LIMITATIONS", codes)

    def test_missing_title_error_and_duplicates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.md").write_text("---\nkey: a\ntitle: Same\nyear: 2024\nmethod: M\ndatasets: D\nmetrics: m\nlimitations: L\n---\n", encoding="utf-8")
            (root / "b.md").write_text("---\nkey: b\ntitle: Same\nyear: 2023\nmethod: M\ndatasets: D\nmetrics: m\nlimitations: L\n---\n", encoding="utf-8")
            (root / "c.md").write_text("---\nkey: a\ntitle: C\nyear: 2022\nmethod: M\ndatasets: D\nmetrics: m\nlimitations: L\n---\n", encoding="utf-8")
            (root / "d.md").write_text("---\nkey: d\ntitle: \nyear: 2022\nmethod: M\ndatasets: D\nmetrics: m\nlimitations: L\n---\n", encoding="utf-8")
            report = lm.audit_entries(lm.collect_notes(root))
        codes = [item["code"] for item in report["issues"]]
        self.assertIn("DUPLICATE_KEY", codes)
        self.assertIn("MISSING_TITLE", codes)
        self.assertIn("DUPLICATE_TITLE", codes)

    def test_duplicate_title_and_invalid_year(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.md").write_text(COMPLETE, encoding="utf-8")
            (root / "b.md").write_text(COMPLETE.replace("key: a2024", "key: b2024").replace("title: Paper A", "title: paper a!").replace("2024", "1888"), encoding="utf-8")
            report = lm.audit_entries(lm.collect_notes(root))
        codes = [item["code"] for item in report["issues"]]
        self.assertIn("DUPLICATE_TITLE", codes)
        self.assertIn("INVALID_YEAR", codes)

    def test_markdown_and_csv_escaping(self):
        entries = [{"key": "k", "year": "2024", "venue": "V", "method": "M",
                    "datasets": ["D|1"], "metrics": ["m1"], "limitations": "line1\nline2", "file": "k.md"}]
        md = lm.render_markdown(entries)
        self.assertIn("D\\|1", md)
        self.assertNotIn("line1\nline2", md)
        csv_text = lm.render_csv(entries)
        self.assertIn("D|1", csv_text)

    def test_latex_escaping(self):
        entries = [{"key": "k_1", "year": "2024", "venue": "A&B", "method": "50%",
                    "datasets": ["D"], "metrics": ["m"], "limitations": "x_y", "file": "k.md"}]
        latex = lm.render_latex(entries)
        self.assertIn("k\\_1", latex)
        self.assertIn("A\\&B", latex)
        self.assertIn("50\\%", latex)
        self.assertIn("x\\_y", latex)

    def test_html_escaping(self):
        entries = [{"key": "<k>", "title": "T", "year": "2024", "venue": "<script>alert(1)</script>",
                    "method": "M", "datasets": ["D"], "metrics": ["m"],
                    "limitations": "L", "file": "k.md"}]
        report = lm.audit_entries(entries)
        html = lm.render_html(report)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
        self.assertNotIn("<script>alert(1)</script>", html)

    def test_cli_exit_codes_and_outputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            good = root / "good"
            good.mkdir()
            (good / "a.md").write_text(COMPLETE, encoding="utf-8")
            out = root / "out"
            code, stdout, _ = run(["audit", str(good), "--out", str(out)])
            self.assertEqual(code, 0, stdout)
            for name in ("matrix.md", "matrix.csv", "matrix.tex", "report.json", "report.html"):
                self.assertTrue((out / name).exists(), name)
            report = json.loads((out / "report.json").read_text(encoding="utf-8"))
            self.assertEqual(set(report["summary"]), {"notes", "errors", "warnings", "infos"})

            warn = root / "warn"
            warn.mkdir()
            (warn / "a.md").write_text(COMPLETE.replace("limitations: Synthetic only.", ""), encoding="utf-8")
            code, stdout, _ = run(["audit", str(warn), "--out", str(root / "out2")])
            self.assertEqual(code, 1, stdout)

            bad = root / "bad"
            bad.mkdir()
            (bad / "a.md").write_text(COMPLETE.replace("title: Paper A", "title: "), encoding="utf-8")
            code, stdout, _ = run(["audit", str(bad), "--out", str(root / "out3")])
            self.assertEqual(code, 2, stdout)

    def test_scan_and_matrix_formats(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.md").write_text(COMPLETE, encoding="utf-8")
            code, stdout, _ = run(["scan", str(root)])
            self.assertEqual(code, 0)
            self.assertIn("Notes: 1", stdout)
            code, stdout, _ = run(["matrix", str(root), "--format", "csv"])
            self.assertEqual(code, 0)
            self.assertIn("key,year,venue,method,datasets,metrics,limitations", stdout)
            code, stdout, _ = run(["matrix", str(root), "--format", "latex"])
            self.assertEqual(code, 0)
            self.assertIn("\\begin{tabular}", stdout)

    def test_invalid_and_empty_input(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(run(["audit", str(root / "missing")])[0], 2)
            self.assertEqual(run(["audit", str(root)])[0], 2)
            (root / ".git").mkdir()
            (root / ".git" / "x.md").write_text(COMPLETE, encoding="utf-8")
            self.assertEqual(run(["audit", str(root)])[0], 2)

    def test_scan_ignored_dirs_and_non_md(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "notes").mkdir()
            (root / "notes" / "a.md").write_text(COMPLETE, encoding="utf-8")
            (root / "notes" / "readme.txt").write_text("ignored", encoding="utf-8")
            (root / "notes" / "__pycache__").mkdir()
            (root / "notes" / "__pycache__" / "b.md").write_text(COMPLETE.replace("a2024", "b2024"), encoding="utf-8")
            code, stdout, _ = run(["scan", str(root / "notes")])
            self.assertEqual(code, 0)
            self.assertIn("Notes: 1", stdout)


if __name__ == "__main__":
    unittest.main()
