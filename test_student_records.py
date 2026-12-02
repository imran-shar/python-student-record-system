"""Tests for the Day 10 Student Record System (SQLite). Stdlib only — no network."""

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from student_records import (
    add_student,
    class_average,
    delete_student,
    grade_for_marks,
    init_db,
    list_students,
    search_students,
    top_students,
    update_student,
    validate_class_name,
    validate_marks,
    validate_name,
    validate_roll,
)


class TempDbTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "test.db")
        self.conn = init_db(self.db_path)
        self.imran = add_student(self.conn, "Imran Shar", "AI-001", "BS AI", 88)
        self.saeed = add_student(self.conn, "M. Saeed", "AI-002", "BS AI", 74)
        self.shafique = add_student(self.conn, "Shafique Ahmed", "AI-003", "BS CS", 95)

    def tearDown(self):
        self.conn.close()
        self.tmp.cleanup()


class TestGrades(unittest.TestCase):
    def test_grade_boundaries(self):
        self.assertEqual(grade_for_marks(100), "A")
        self.assertEqual(grade_for_marks(90), "A")
        self.assertEqual(grade_for_marks(89.9), "B")
        self.assertEqual(grade_for_marks(80), "B")
        self.assertEqual(grade_for_marks(79.9), "C")
        self.assertEqual(grade_for_marks(70), "C")
        self.assertEqual(grade_for_marks(69.9), "D")
        self.assertEqual(grade_for_marks(60), "D")
        self.assertEqual(grade_for_marks(59.9), "F")
        self.assertEqual(grade_for_marks(0), "F")


class TestValidation(unittest.TestCase):
    def test_name_stripped_and_empty_rejected(self):
        self.assertEqual(validate_name("  Imran  "), "Imran")
        for bad in ["", "   ", None, 123]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_name(bad)

    def test_roll_stripped_and_empty_rejected(self):
        self.assertEqual(validate_roll(" AI-001 "), "AI-001")
        for bad in ["", "   ", None]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_roll(bad)

    def test_class_stripped_and_empty_rejected(self):
        self.assertEqual(validate_class_name(" BS AI "), "BS AI")
        for bad in ["", "   ", None]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_class_name(bad)

    def test_marks_valid(self):
        self.assertEqual(validate_marks(0), 0.0)
        self.assertEqual(validate_marks(100), 100.0)
        self.assertEqual(validate_marks("88.5"), 88.5)

    def test_marks_rejected(self):
        for bad in [-1, 100.1, "abc", None, "", "ninety", float("nan"), float("inf")]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    validate_marks(bad)


class TestCrud(TempDbTestCase):
    def test_add_returns_id_and_list_shows_grade(self):
        students = list_students(self.conn)
        self.assertEqual(len(students), 3)
        self.assertEqual(students[0]["name"], "Imran Shar")
        self.assertEqual(students[0]["grade"], "B")
        self.assertEqual(students[2]["grade"], "A")

    def test_duplicate_roll_rejected(self):
        with self.assertRaises(ValueError):
            add_student(self.conn, "Someone Else", "AI-001", "BS AI", 50)
        self.assertEqual(len(list_students(self.conn)), 3)

    def test_bad_add_writes_nothing(self):
        with self.assertRaises(ValueError):
            add_student(self.conn, "Bad Marks", "AI-009", "BS AI", 150)
        self.assertEqual(len(list_students(self.conn)), 3)

    def test_search_by_name_is_case_insensitive_and_partial(self):
        found = search_students(self.conn, name="imran")
        self.assertEqual([s["roll"] for s in found], ["AI-001"])
        found = search_students(self.conn, name="a")
        self.assertEqual(len(found), 3)

    def test_search_by_roll(self):
        found = search_students(self.conn, roll="AI-002")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["name"], "M. Saeed")

    def test_search_no_match(self):
        self.assertEqual(search_students(self.conn, name="zzz"), [])
        self.assertEqual(search_students(self.conn, roll="AI-999"), [])

    def test_search_needs_a_criterion(self):
        with self.assertRaises(ValueError):
            search_students(self.conn)

    def test_update_marks_changes_grade(self):
        self.assertTrue(update_student(self.conn, self.saeed, marks=91))
        found = search_students(self.conn, roll="AI-002")
        self.assertEqual(found[0]["marks"], 91.0)
        self.assertEqual(found[0]["grade"], "A")

    def test_update_name_and_class(self):
        self.assertTrue(update_student(self.conn, self.imran, name="Imran S.", class_name="BS AI 8th"))
        found = search_students(self.conn, roll="AI-001")
        self.assertEqual(found[0]["name"], "Imran S.")
        self.assertEqual(found[0]["class"], "BS AI 8th")

    def test_update_to_duplicate_roll_rejected(self):
        with self.assertRaises(ValueError):
            update_student(self.conn, self.saeed, roll="AI-001")

    def test_update_missing_id_returns_false(self):
        self.assertFalse(update_student(self.conn, 999, marks=50))

    def test_update_with_no_fields_rejected(self):
        with self.assertRaises(ValueError):
            update_student(self.conn, self.imran)

    def test_delete_removes_only_that_student(self):
        self.assertTrue(delete_student(self.conn, self.saeed))
        self.assertEqual([s["roll"] for s in list_students(self.conn)], ["AI-001", "AI-003"])

    def test_delete_missing_id_returns_false(self):
        self.assertFalse(delete_student(self.conn, 999))

    def test_records_persist_across_connections(self):
        self.conn.close()
        conn2 = init_db(self.db_path)
        try:
            self.assertEqual(len(list_students(conn2)), 3)
        finally:
            conn2.close()


class TestReports(TempDbTestCase):
    def test_class_average(self):
        self.assertEqual(class_average(self.conn, "BS AI"), 81.0)
        self.assertEqual(class_average(self.conn, "BS CS"), 95.0)

    def test_class_average_empty_class_is_none(self):
        self.assertIsNone(class_average(self.conn, "BS SE"))

    def test_top_students_order_and_limit(self):
        top = top_students(self.conn, limit=2)
        self.assertEqual([s["roll"] for s in top], ["AI-003", "AI-001"])
        self.assertEqual(len(top_students(self.conn)), 3)

    def test_top_limit_must_be_positive(self):
        for bad in [0, -1, "3", None]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    top_students(self.conn, limit=bad)


class TestCli(TempDbTestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "student_records.py", "--db", self.db_path, *args],
            cwd=os.path.dirname(os.path.abspath(__file__)),
            capture_output=True,
            text=True,
        )

    def test_cli_add_list_and_average(self):
        result = self.run_cli(
            "add", "--name", "Fahad Hassan", "--roll", "AI-004",
            "--class", "BS AI", "--marks", "82",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Added student #4", result.stdout)

        result = self.run_cli("list")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Fahad Hassan (AI-004) — BS AI: 82.0 [B]", result.stdout)

        result = self.run_cli("average", "--class", "BS AI")
        self.assertIn("Average for BS AI: 81.33", result.stdout)

    def test_cli_search_and_top(self):
        result = self.run_cli("search", "--name", "shafique")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Shafique Ahmed (AI-003)", result.stdout)

        result = self.run_cli("top", "--limit", "1")
        self.assertIn("Shafique Ahmed (AI-003) — BS CS: 95.0 [A]", result.stdout)

    def test_cli_bad_marks_exits_with_error(self):
        result = self.run_cli(
            "add", "--name", "Bad", "--roll", "AI-009",
            "--class", "BS AI", "--marks", "150",
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("error:", result.stderr)
        self.assertEqual(len(list_students(self.conn)), 3)

    def test_cli_update_and_delete(self):
        result = self.run_cli("update", str(self.saeed), "--marks", "91")
        self.assertEqual(result.returncode, 0)
        self.assertIn(f"Updated student #{self.saeed}.", result.stdout)

        result = self.run_cli("delete", str(self.shafique))
        self.assertEqual(result.returncode, 0)
        self.assertIn(f"Deleted student #{self.shafique}.", result.stdout)
        self.assertEqual(len(list_students(self.conn)), 2)

    def test_cli_unknown_id_exits_nonzero(self):
        result = self.run_cli("delete", "999")
        self.assertEqual(result.returncode, 1)
        self.assertIn("No student with id 999", result.stderr)


if __name__ == "__main__":
    unittest.main()
