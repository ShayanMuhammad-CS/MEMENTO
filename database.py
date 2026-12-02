"""Basic SQLite database setup and helper functions for MEMENTO."""

from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "memento.db"


def get_connection(db_path=DB_PATH):
    """Connect to the SQLite database and return the connection."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_tables(db_path=DB_PATH):
    """Create the four core tables if they do not already exist."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                goal TEXT NOT NULL,
                hobby TEXT NOT NULL,
                level TEXT NOT NULL,
                daily_minutes INTEGER NOT NULL
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS study_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                topic_id TEXT NOT NULL,
                scheduled_date TEXT NOT NULL,
                task_type TEXT NOT NULL,
                duration_minutes INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                FOREIGN KEY (student_id) REFERENCES students (id)
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                topic_id TEXT NOT NULL,
                quiz_type TEXT NOT NULL,
                score REAL NOT NULL,
                date_taken TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students (id)
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS exercise_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                topic_id TEXT NOT NULL,
                passed INTEGER NOT NULL,
                date_attempted TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students (id)
            );
            """
        )

        conn.commit()


def save_student(name, goal, hobby, level, daily_minutes, db_path=DB_PATH):
    """Save a new student profile and return its generated ID."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO students (name, goal, hobby, level, daily_minutes)
            VALUES (?, ?, ?, ?, ?);
            """,
            (name, goal, hobby, level, daily_minutes),
        )
        conn.commit()
        return cursor.lastrowid


def save_quiz_result(
    student_id, topic_id, quiz_type, score, date_taken, db_path=DB_PATH
):
    """Save a quiz result for a student and return its generated ID."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO quiz_results (student_id, topic_id, quiz_type, score, date_taken)
            VALUES (?, ?, ?, ?, ?);
            """,
            (student_id, topic_id, quiz_type, score, date_taken),
        )
        conn.commit()
        return cursor.lastrowid


def save_study_task(
    student_id,
    topic_id,
    scheduled_date,
    task_type,
    duration_minutes,
    status="pending",
    db_path=DB_PATH,
):
    """Save a scheduled study task for a student and return its generated ID."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO study_tasks (
                student_id, topic_id, scheduled_date, task_type, duration_minutes, status
            )
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (student_id, topic_id, scheduled_date, task_type, duration_minutes, status),
        )
        conn.commit()
        return cursor.lastrowid


def get_students(db_path=DB_PATH):
    """Retrieve all student records as a list of dictionaries."""
    with get_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM students;")
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
