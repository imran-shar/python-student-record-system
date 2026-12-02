"""Student Record System (SQLite) — Day 10.

A small CLI that stores student records in a local SQLite database
(stdlib ``sqlite3`` — no third-party packages, no network, no server).

Each record: name, unique roll number, class, and marks (0-100).
Grades are derived from marks, not stored: A >= 90, B >= 80, C >= 70,
D >= 60, otherwise F.

Usage:
    python student_records.py add --name "Imran Shar" --roll AI-001 --class "BS AI" --marks 88
    python student_records.py list
    python student_records.py search --name imran
    python student_records.py search --roll AI-001
    python student_records.py update 1 --marks 92
    python student_records.py delete 1
    python student_records.py average --class "BS AI"
    python student_records.py top --limit 3

Use ``--db my-students.db`` with any command to use a different
database file. Default file: ``students.db`` in the current directory.
"""

import argparse
import sqlite3
import sys

DEFAULT_DB = "students.db"


def grade_for_marks(marks):
    """Grade letter for a marks value (0-100)."""
    if marks >= 90:
        return "A"
    if marks >= 80:
        return "B"
    if marks >= 70:
        return "C"
    if marks >= 60:
        return "D"
    return "F"


def validate_name(name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name must not be empty")
    return name.strip()


def validate_roll(roll):
    if not isinstance(roll, str) or not roll.strip():
        raise ValueError("roll number must not be empty")
    return roll.strip()


def validate_class_name(class_name):
    if not isinstance(class_name, str) or not class_name.strip():
        raise ValueError("class must not be empty")
    return class_name.strip()


def validate_marks(marks):
    try:
        value = float(marks)
    except (TypeError, ValueError):
        raise ValueError("marks must be a number between 0 and 100")
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("marks must be a number between 0 and 100")
    if value < 0 or value > 100:
        raise ValueError("marks must be between 0 and 100")
    return value


def init_db(db_path):
    """Create the students table if it does not exist; return a connection."""
    conn = sqlite3.connect(db_path)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll TEXT NOT NULL UNIQUE,
            class_name TEXT NOT NULL,
            marks REAL NOT NULL CHECK (marks >= 0 AND marks <= 100)
        )"""
    )
    conn.commit()
    return conn


def _row_to_dict(row):
    student = {
        "id": row[0],
        "name": row[1],
        "roll": row[2],
        "class": row[3],
        "marks": row[4],
    }
    student["grade"] = grade_for_marks(row[4])
    return student


def add_student(conn, name, roll, class_name, marks):
    """Insert one student; raises ValueError on bad input or duplicate roll."""
    name = validate_name(name)
    roll = validate_roll(roll)
    class_name = validate_class_name(class_name)
    marks = validate_marks(marks)
    try:
        cur = conn.execute(
            "INSERT INTO students (name, roll, class_name, marks) VALUES (?, ?, ?, ?)",
            (name, roll, class_name, marks),
        )
    except sqlite3.IntegrityError:
        raise ValueError(f"roll number {roll!r} already exists")
    conn.commit()
    return cur.lastrowid


def list_students(conn):
    cur = conn.execute(
        "SELECT id, name, roll, class_name, marks FROM students ORDER BY id"
    )
    return [_row_to_dict(row) for row in cur.fetchall()]


def search_students(conn, name=None, roll=None):
    """Search by part of a name (case-insensitive) and/or exact roll."""
    if name is not None and roll is not None:
        cur = conn.execute(
            "SELECT id, name, roll, class_name, marks FROM students"
            " WHERE name LIKE ? AND roll = ? ORDER BY id",
            (f"%{name}%", roll),
        )
    elif name is not None:
        cur = conn.execute(
            "SELECT id, name, roll, class_name, marks FROM students"
            " WHERE name LIKE ? ORDER BY id",
            (f"%{name}%",),
        )
    elif roll is not None:
        cur = conn.execute(
            "SELECT id, name, roll, class_name, marks FROM students"
            " WHERE roll = ? ORDER BY id",
            (roll,),
        )
    else:
        raise ValueError("search needs --name or --roll")
    return [_row_to_dict(row) for row in cur.fetchall()]


def update_student(conn, student_id, name=None, roll=None, class_name=None, marks=None):
    """Update the given fields of one student; returns True if a row changed."""
    if name is None and roll is None and class_name is None and marks is None:
        raise ValueError("update needs at least one field to change")
    fields, values = [], []
    if name is not None:
        fields.append("name = ?")
        values.append(validate_name(name))
    if roll is not None:
        fields.append("roll = ?")
        values.append(validate_roll(roll))
    if class_name is not None:
        fields.append("class_name = ?")
        values.append(validate_class_name(class_name))
    if marks is not None:
        fields.append("marks = ?")
        values.append(validate_marks(marks))
    values.append(student_id)
    try:
        cur = conn.execute(
            f"UPDATE students SET {', '.join(fields)} WHERE id = ?", values
        )
    except sqlite3.IntegrityError:
        raise ValueError(f"roll number {roll!r} already exists")
    conn.commit()
    return cur.rowcount > 0


def delete_student(conn, student_id):
    """Delete one student by id; returns True if a row was removed."""
    cur = conn.execute("DELETE FROM students WHERE id = ?", (student_id,))
    conn.commit()
    return cur.rowcount > 0


def class_average(conn, class_name):
    """Average marks for a class, or None when the class has no students."""
    class_name = validate_class_name(class_name)
    cur = conn.execute(
        "SELECT AVG(marks) FROM students WHERE class_name = ?", (class_name,)
    )
    value = cur.fetchone()[0]
    return None if value is None else round(value, 2)


def top_students(conn, limit=5):
    """Highest-scoring students first, up to ``limit`` rows."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("limit must be a positive whole number")
    cur = conn.execute(
        "SELECT id, name, roll, class_name, marks FROM students"
        " ORDER BY marks DESC, id ASC LIMIT ?",
        (limit,),
    )
    return [_row_to_dict(row) for row in cur.fetchall()]


def format_student(student):
    return (
        f"{student['id']}. {student['name']} ({student['roll']}) — "
        f"{student['class']}: {student['marks']:.1f} [{student['grade']}]"
    )


def build_parser():
    parser = argparse.ArgumentParser(
        description="Student Record System — store student records in SQLite."
    )
    parser.add_argument("--db", default=DEFAULT_DB, help="database file to use")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="add a student")
    p_add.add_argument("--name", required=True)
    p_add.add_argument("--roll", required=True)
    p_add.add_argument("--class", dest="class_name", required=True)
    p_add.add_argument("--marks", required=True, type=float)

    sub.add_parser("list", help="list all students")

    p_search = sub.add_parser("search", help="search students")
    p_search.add_argument("--name")
    p_search.add_argument("--roll")

    p_update = sub.add_parser("update", help="update a student by id")
    p_update.add_argument("id", type=int)
    p_update.add_argument("--name")
    p_update.add_argument("--roll")
    p_update.add_argument("--class", dest="class_name")
    p_update.add_argument("--marks", type=float)

    p_delete = sub.add_parser("delete", help="delete a student by id")
    p_delete.add_argument("id", type=int)

    p_avg = sub.add_parser("average", help="average marks for a class")
    p_avg.add_argument("--class", dest="class_name", required=True)

    p_top = sub.add_parser("top", help="highest-scoring students")
    p_top.add_argument("--limit", type=int, default=5)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    conn = init_db(args.db)
    try:
        if args.command == "add":
            student_id = add_student(
                conn, args.name, args.roll, args.class_name, args.marks
            )
            print(f"Added student #{student_id}: {args.name} ({args.roll})")
        elif args.command == "list":
            students = list_students(conn)
            if not students:
                print("No students yet.")
            for student in students:
                print(format_student(student))
        elif args.command == "search":
            if args.name is None and args.roll is None:
                print("error: search needs --name or --roll", file=sys.stderr)
                return 2
            students = search_students(conn, name=args.name, roll=args.roll)
            if not students:
                print("No matching students.")
            for student in students:
                print(format_student(student))
        elif args.command == "update":
            if update_student(
                conn, args.id, args.name, args.roll, args.class_name, args.marks
            ):
                print(f"Updated student #{args.id}.")
            else:
                print(f"No student with id {args.id}.", file=sys.stderr)
                return 1
        elif args.command == "delete":
            if delete_student(conn, args.id):
                print(f"Deleted student #{args.id}.")
            else:
                print(f"No student with id {args.id}.", file=sys.stderr)
                return 1
        elif args.command == "average":
            average = class_average(conn, args.class_name)
            if average is None:
                print(f"No students in {args.class_name}.")
            else:
                print(f"Average for {args.class_name}: {average:.2f}")
        elif args.command == "top":
            students = top_students(conn, args.limit)
            if not students:
                print("No students yet.")
            for student in students:
                print(format_student(student))
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
