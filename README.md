# Student Record System (SQLite) — Day 10

Store student records in a local SQLite database — no server, no paid
API, stdlib only. Each record has a name, a unique roll number, a class,
and marks (0–100). Grades are worked out from marks: A ≥ 90, B ≥ 80,
C ≥ 70, D ≥ 60, otherwise F.

## How to run

```bash
# Add students
python student_records.py add --name "Imran Shar" --roll AI-001 --class "BS AI" --marks 88
python student_records.py add --name "M. Saeed" --roll AI-002 --class "BS AI" --marks 74

# List all students (with grades)
python student_records.py list

# Search by part of a name, or by exact roll number
python student_records.py search --name imran
python student_records.py search --roll AI-001

# Update a student by id (any field, or several at once)
python student_records.py update 2 --marks 91

# Delete a student by id
python student_records.py delete 2

# Average marks for a class
python student_records.py average --class "BS AI"

# Highest-scoring students
python student_records.py top --limit 3
```

Use `--db my-students.db` with any command to use a different database
file. Default file: `students.db` in the current directory.

Bad input is rejected with a clear error and nothing is written: empty
names, duplicate roll numbers, and marks outside 0–100 are all refused.

## Run the tests

```bash
python -m unittest test_student_records
# 30 tests, stdlib only, no network
```

## What you learn

- SQLite with Python's `sqlite3` module (tables, UNIQUE + CHECK constraints)
- CRUD: create, read, update, delete — with parameterised queries
- Validating input before it reaches the database
- Deriving values (grades) instead of storing them
- Summaries with SQL: `AVG`, `ORDER BY ... LIMIT` for top students
- Building a small CLI with `argparse` subcommands
