"""Basic SQLite database setup, safe migration, and helpers for MEMENTO."""

from datetime import date
from pathlib import Path
import sqlite3

from models import Student, StudyTask

DB_PATH = Path(__file__).resolve().parent / "memento.db"


def get_connection(db_path=DB_PATH):
    """Connect to the SQLite database and return the connection."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def _ensure_column(cursor, table_name, column_name, column_def):
    """Safely add a column to an existing SQLite table if missing."""
    cols = {
        row["name"]
        for row in cursor.execute(f"PRAGMA table_info({table_name});").fetchall()
    }
    if column_name not in cols:
        cursor.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def};"
        )


def _backfill_default_journeys(cursor):
    """Ensure every existing student has at least one journey and linked records."""
    students = cursor.execute("SELECT * FROM students;").fetchall()
    today_str = date.today().isoformat()

    for s in students:
        existing = cursor.execute(
            "SELECT id FROM learning_journeys WHERE student_id = ? ORDER BY id ASC LIMIT 1;",
            (s["id"],),
        ).fetchone()
        if existing:
            journey_id = existing["id"]
        else:
            cursor.execute(
                """
                INSERT INTO learning_journeys (student_id, skill, level, daily_minutes, created_at)
                VALUES (?, ?, ?, ?, ?);
                """,
                (s["id"], s["goal"], s["level"], s["daily_minutes"], today_str),
            )
            journey_id = cursor.lastrowid

        for table in ("study_tasks", "quiz_results", "exercise_attempts"):
            cursor.execute(
                f"UPDATE {table} SET journey_id = ? WHERE student_id = ? AND journey_id IS NULL;",
                (journey_id, s["id"]),
            )


def create_tables(db_path=DB_PATH):
    """Create core tables and safely migrate existing schemas for multi-skill journeys."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL CHECK (length(trim(name)) > 0),
                goal TEXT NOT NULL,
                hobby TEXT NOT NULL,
                level TEXT NOT NULL,
                daily_minutes INTEGER NOT NULL CHECK (daily_minutes > 0)
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS learning_journeys (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                skill TEXT NOT NULL,
                level TEXT NOT NULL,
                daily_minutes INTEGER NOT NULL CHECK (daily_minutes > 0),
                created_at TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students (id)
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS study_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                journey_id INTEGER,
                topic_id TEXT NOT NULL,
                scheduled_date TEXT NOT NULL,
                task_type TEXT NOT NULL,
                duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'completed', 'missed')),
                FOREIGN KEY (student_id) REFERENCES students (id),
                FOREIGN KEY (journey_id) REFERENCES learning_journeys (id)
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                journey_id INTEGER,
                topic_id TEXT NOT NULL,
                quiz_type TEXT NOT NULL,
                score REAL NOT NULL CHECK (score >= 0 AND score <= 100),
                date_taken TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students (id),
                FOREIGN KEY (journey_id) REFERENCES learning_journeys (id)
            );
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS exercise_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                journey_id INTEGER,
                topic_id TEXT NOT NULL,
                passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
                date_attempted TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students (id),
                FOREIGN KEY (journey_id) REFERENCES learning_journeys (id)
            );
            """
        )

        for table in ("study_tasks", "quiz_results", "exercise_attempts"):
            _ensure_column(
                cursor,
                table,
                "journey_id",
                "INTEGER REFERENCES learning_journeys (id)",
            )

        _backfill_default_journeys(cursor)
        conn.commit()
    finally:
        conn.close()


def save_student(name, goal, hobby, level, daily_minutes, db_path=DB_PATH):
    """Save a new student profile, create its initial journey, and return student ID."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO students (name, goal, hobby, level, daily_minutes)
            VALUES (?, ?, ?, ?, ?);
            """,
            (name, goal, hobby, level, daily_minutes),
        )
        student_id = cursor.lastrowid
        cursor.execute(
            """
            INSERT INTO learning_journeys (student_id, skill, level, daily_minutes, created_at)
            VALUES (?, ?, ?, ?, ?);
            """,
            (student_id, goal, level, daily_minutes, date.today().isoformat()),
        )
        conn.commit()
        return student_id
    finally:
        conn.close()


def save_student_model(student, db_path=DB_PATH):
    """Save a Student object to SQLite, set its id, and return the id."""
    student_id = save_student(
        name=student.name,
        goal=student.goal,
        hobby=student.hobby,
        level=student.level,
        daily_minutes=student.daily_minutes,
        db_path=db_path,
    )
    student.id = student_id
    return student_id


def create_journey(
    student_id, skill, level, daily_minutes, created_at=None, db_path=DB_PATH
):
    """Create a new independent learning journey for an existing student."""
    if int(daily_minutes) <= 0:
        raise ValueError("daily_minutes must be greater than 0.")
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO learning_journeys (student_id, skill, level, daily_minutes, created_at)
            VALUES (?, ?, ?, ?, ?);
            """,
            (
                student_id,
                skill,
                level,
                int(daily_minutes),
                str(created_at or date.today().isoformat()),
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_journeys(student_id, db_path=DB_PATH):
    """Retrieve all learning journeys for a student."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM learning_journeys WHERE student_id = ? ORDER BY id ASC;",
            (student_id,),
        )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def save_quiz_result(
    student_id,
    topic_id,
    quiz_type,
    score,
    date_taken,
    journey_id=None,
    db_path=DB_PATH,
):
    """Save a quiz result for a student (and optional journey) and return its ID."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO quiz_results (student_id, journey_id, topic_id, quiz_type, score, date_taken)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (student_id, journey_id, topic_id, quiz_type, score, date_taken),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def save_study_task(
    student_id,
    topic_id,
    scheduled_date,
    task_type,
    duration_minutes,
    status="pending",
    journey_id=None,
    db_path=DB_PATH,
):
    """Save a scheduled study task and return its generated ID."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO study_tasks (
                student_id, journey_id, topic_id, scheduled_date, task_type, duration_minutes, status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (
                student_id,
                journey_id,
                topic_id,
                scheduled_date,
                task_type,
                duration_minutes,
                status,
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def save_study_task_model(task, journey_id=None, db_path=DB_PATH):
    """Save a StudyTask object to SQLite, set its id, and return the id."""
    task_id = save_study_task(
        student_id=task.student_id,
        topic_id=task.topic_id,
        scheduled_date=task.scheduled_date,
        task_type=task.task_type,
        duration_minutes=task.duration_minutes,
        status=task.status,
        journey_id=journey_id,
        db_path=db_path,
    )
    task.id = task_id
    return task_id


def get_students(db_path=DB_PATH):
    """Retrieve all student records as a list of dictionaries."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM students;")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def load_students(db_path=DB_PATH):
    """Retrieve all student records as Student objects."""
    return [
        Student(
            name=row["name"],
            goal=row["goal"],
            hobby=row["hobby"],
            level=row["level"],
            daily_minutes=row["daily_minutes"],
            student_id=row["id"],
        )
        for row in get_students(db_path=db_path)
    ]


def get_study_tasks(student_id, journey_id=None, db_path=DB_PATH):
    """Retrieve study tasks for a student (optionally filtered by journey_id)."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        if journey_id is not None:
            cursor.execute(
                """
                SELECT * FROM study_tasks
                WHERE student_id = ? AND journey_id = ?
                ORDER BY scheduled_date, id;
                """,
                (student_id, journey_id),
            )
        else:
            cursor.execute(
                "SELECT * FROM study_tasks WHERE student_id = ? ORDER BY scheduled_date, id;",
                (student_id,),
            )
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def load_study_tasks(student_id, journey_id=None, db_path=DB_PATH):
    """Retrieve study tasks for a student as StudyTask objects."""
    return [
        StudyTask(
            student_id=row["student_id"],
            topic_id=row["topic_id"],
            scheduled_date=row["scheduled_date"],
            task_type=row["task_type"],
            duration_minutes=row["duration_minutes"],
            status=row["status"],
            task_id=row["id"],
        )
        for row in get_study_tasks(student_id, journey_id=journey_id, db_path=db_path)
    ]


def update_study_task_status(task_id, status, db_path=DB_PATH):
    """Update the status of an existing study task in SQLite."""
    if status not in StudyTask.VALID_STATUSES:
        raise ValueError(
            f"status must be one of {sorted(StudyTask.VALID_STATUSES)}."
        )

    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE study_tasks SET status = ? WHERE id = ?;",
            (status, task_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def save_exercise_attempt(
    student_id,
    topic_id,
    passed,
    date_attempted,
    journey_id=None,
    db_path=DB_PATH,
):
    """Save an exercise attempt (passed: bool/int) and return its generated ID."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO exercise_attempts (student_id, journey_id, topic_id, passed, date_attempted)
            VALUES (?, ?, ?, ?, ?);
            """,
            (student_id, journey_id, topic_id, 1 if passed else 0, str(date_attempted)),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_exercise_attempts(
    student_id, topic_id=None, journey_id=None, db_path=DB_PATH
):
    """Retrieve exercise attempts for a student as a list of dictionaries."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        query = "SELECT * FROM exercise_attempts WHERE student_id = ?"
        params = [student_id]
        if journey_id is not None:
            query += " AND journey_id = ?"
            params.append(journey_id)
        if topic_id is not None:
            query += " AND topic_id = ?"
            params.append(topic_id)
        query += " ORDER BY id DESC;"
        cursor.execute(query, tuple(params))
        return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


def reschedule_study_task(task_id, new_date, db_path=DB_PATH):
    """Update a study task's scheduled_date and reset status to pending."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE study_tasks SET scheduled_date = ?, status = 'pending' WHERE id = ?;",
            (str(new_date), task_id),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def get_latest_diagnostic_scores(student_id, journey_id=None, db_path=DB_PATH):
    """Return a dict of {topic_id: latest_score} from diagnostic quiz results."""
    conn = get_connection(db_path)
    try:
        cursor = conn.cursor()
        if journey_id is not None:
            cursor.execute(
                """
                SELECT topic_id, score
                FROM quiz_results
                WHERE student_id = ? AND journey_id = ? AND quiz_type = 'diagnostic'
                ORDER BY id ASC;
                """,
                (student_id, journey_id),
            )
        else:
            cursor.execute(
                """
                SELECT topic_id, score
                FROM quiz_results
                WHERE student_id = ? AND quiz_type = 'diagnostic'
                ORDER BY id ASC;
                """,
                (student_id,),
            )
        rows = cursor.fetchall()
        return {row["topic_id"]: float(row["score"]) for row in rows}
    finally:
        conn.close()
