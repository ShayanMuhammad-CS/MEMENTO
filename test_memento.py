"""Unit tests for MEMENTO core OOP models, database, and edge cases."""

from pathlib import Path
import sqlite3
import tempfile
import unittest

import pandas as pd

import app
import database
import planner
from models import LearningManager, Student, StudyTask, Topic


class TestStudent(unittest.TestCase):
    """Tests for the Student class."""

    def test_valid_student(self):
        student = Student("  Ali  ", hobby="Gaming", daily_minutes=45, student_id=1)
        self.assertEqual(student.name, "Ali")
        self.assertEqual(student.daily_minutes, 45)
        self.assertEqual(student.to_dict()["hobby"], "Gaming")

    def test_invalid_student_inputs(self):
        with self.assertRaises(ValueError):
            Student("   ")
        with self.assertRaises(ValueError):
            Student("Ali", daily_minutes=0)


class TestTopic(unittest.TestCase):
    """Tests for the Topic class."""

    def test_hobby_example_and_fallback(self):
        topic = Topic(
            "vars",
            "Variables",
            "Store values",
            "Lesson text",
            hobby_examples={"Gaming": "hp = 100", "Default": "x = 10"},
        )
        self.assertEqual(topic.get_example("Gaming"), "hp = 100")
        self.assertEqual(topic.get_example("Cooking"), "x = 10")
        self.assertEqual(topic.get_example(None), "x = 10")

    def test_invalid_estimated_minutes(self):
        with self.assertRaises(ValueError):
            Topic("vars", "Variables", "Store values", "Text", estimated_minutes=0)


class TestStudyTask(unittest.TestCase):
    """Tests for the StudyTask class."""

    def test_task_status_updates(self):
        task = StudyTask(1, "vars", "2026-12-03", "lesson", 20)
        self.assertEqual(task.status, "pending")

        task.mark_completed()
        self.assertEqual(task.status, "completed")

        task.mark_missed()
        self.assertEqual(task.status, "missed")

    def test_invalid_task_inputs(self):
        with self.assertRaises(ValueError):
            StudyTask(1, "vars", "2026-12-03", "lesson", 0)
        with self.assertRaises(ValueError):
            StudyTask(1, "vars", "2026-12-03", "lesson", 20, status="invalid")


class TestLearningManager(unittest.TestCase):
    """Tests for LearningManager diagnostic, calendar, and revision logic."""

    def setUp(self):
        self.student = Student("Sara", hobby="Music", daily_minutes=30, student_id=1)
        self.topics = [
            Topic("vars", "Variables", "Store data", "Intro", estimated_minutes=20),
            Topic("loops", "Loops", "Repeat code", "Intro", estimated_minutes=20),
            Topic("funcs", "Functions", "Reuse code", "Intro", estimated_minutes=40),
        ]
        self.manager = LearningManager(self.student, self.topics)

    def test_empty_diagnostic_answers(self):
        self.assertEqual(self.manager.evaluate_diagnostic({}), {})
        self.assertEqual(self.manager.evaluate_diagnostic(None), {})

        result = self.manager.evaluate_diagnostic({"vars": [], "loops": [True, True]})
        self.assertEqual(result["vars"], {"score": 0.0, "is_gap": True})
        self.assertEqual(result["loops"], {"score": 100.0, "is_gap": False})

    def test_daily_calendar_limits(self):
        tasks = self.manager.generate_calendar("2026-12-03")
        self.assertEqual(len(tasks), 3)
        # Day 1: vars (20 min). loops (20 min) would exceed 30 min -> Day 2.
        # Day 2: loops (20 min). funcs (40 min) would exceed 30 min -> Day 3.
        self.assertEqual(tasks[0].scheduled_date, "2026-12-03")
        self.assertEqual(tasks[1].scheduled_date, "2026-12-04")
        self.assertEqual(tasks[2].scheduled_date, "2026-12-05")

    def test_empty_gap_list_schedules_nothing(self):
        tasks = self.manager.generate_calendar("2026-12-03", gap_topic_ids=[])
        self.assertEqual(tasks, [])

    def test_missing_revision_data(self):
        self.assertEqual(self.manager.get_revision_recommendations(None), [])
        self.assertEqual(self.manager.get_revision_recommendations(pd.DataFrame()), [])

        bad_df = pd.DataFrame([{"other_col": 123}])
        self.assertEqual(self.manager.get_revision_recommendations(bad_df), [])

        nan_df = pd.DataFrame(
            [{"topic_id": "vars", "score": None, "missed_tasks": None}]
        )
        recs = self.manager.get_revision_recommendations(nan_df)
        self.assertEqual(recs[0]["latest_score"], 0.0)
        self.assertEqual(recs[0]["missed_tasks"], 0)
        self.assertEqual(recs[0]["status"], "High Priority Revision")

    def test_revision_rules(self):
        df = pd.DataFrame(
            [
                {"topic_id": "vars", "score": 85, "missed_tasks": 0},
                {"topic_id": "loops", "score": 75, "missed_tasks": 2},
                {"topic_id": "funcs", "score": 55, "missed_tasks": 0},
            ]
        )
        recs = self.manager.get_revision_recommendations(df)
        statuses = {item["topic_id"]: item["status"] for item in recs}
        self.assertEqual(statuses["vars"], "On Track")
        self.assertEqual(statuses["loops"], "Recommended Review")
        self.assertEqual(statuses["funcs"], "High Priority Revision")


class TestDatabase(unittest.TestCase):
    """Tests for SQLite table creation, model integration, and constraints."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_memento.db"
        database.create_tables(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_tables_created(self):
        conn = database.get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name;"
            ).fetchall()
            table_names = {row["name"] for row in rows}
        finally:
            conn.close()

        self.assertTrue(
            {"students", "study_tasks", "quiz_results", "exercise_attempts"}.issubset(
                table_names
            )
        )

    def test_save_and_retrieve_student_and_task_models(self):
        student = Student("Amina", hobby="Music", level="Beginner", daily_minutes=45)
        student_id = database.save_student_model(student, db_path=self.db_path)
        self.assertEqual(student.id, student_id)

        loaded_students = database.load_students(db_path=self.db_path)
        self.assertEqual(len(loaded_students), 1)
        self.assertEqual(loaded_students[0].name, "Amina")
        self.assertEqual(loaded_students[0].daily_minutes, 45)

        task = StudyTask(student_id, "vars", "2026-12-03", "lesson", 20)
        task.mark_completed()
        task_id = database.save_study_task_model(task, db_path=self.db_path)
        self.assertEqual(task.id, task_id)

        loaded_tasks = database.load_study_tasks(student_id, db_path=self.db_path)
        self.assertEqual(len(loaded_tasks), 1)
        self.assertEqual(loaded_tasks[0].topic_id, "vars")
        self.assertEqual(loaded_tasks[0].status, "completed")

    def test_foreign_key_and_check_constraints(self):
        # Foreign key constraint: student_id 999 does not exist
        with self.assertRaises(sqlite3.IntegrityError):
            database.save_study_task(
                999, "vars", "2026-12-03", "lesson", 20, db_path=self.db_path
            )

        # CHECK constraint: daily_minutes must be > 0
        with self.assertRaises(sqlite3.IntegrityError):
            database.save_student(
                "Ali", "Python", "Gaming", "Beginner", 0, db_path=self.db_path
            )

        student_id = database.save_student(
            "Ali", "Python", "Gaming", "Beginner", 30, db_path=self.db_path
        )

        # CHECK constraint: invalid study task status
        with self.assertRaises(sqlite3.IntegrityError):
            database.save_study_task(
                student_id,
                "vars",
                "2026-12-03",
                "lesson",
                20,
                status="unknown",
                db_path=self.db_path,
            )

        # CHECK constraint: quiz score must be between 0 and 100
        with self.assertRaises(sqlite3.IntegrityError):
            database.save_quiz_result(
                student_id, "vars", "diagnostic", 120.0, "2026-12-03", db_path=self.db_path
            )


class TestPlanner(unittest.TestCase):
    """Tests for loading content, prioritizing gaps, and saving study plans."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_planner.db"
        database.create_tables(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_load_topics_from_content_json(self):
        topics = planner.load_topics()
        self.assertEqual(len(topics), 8)
        self.assertTrue(all(isinstance(t, Topic) for t in topics))
        self.assertEqual(topics[0].topic_id, "variables")

    def test_plan_prioritizes_gaps_and_respects_daily_limit(self):
        student = Student("Zain", hobby="Gaming", level="Beginner", daily_minutes=30)
        diagnostic_answers = {
            "variables": [True, True],
            "data_types": [True, True],
            "operators": [True, True],
            "conditions": [True, True],
            "loops": [True, False],
            "functions": [False, False],
            "lists": [True, True],
            "dictionaries": [True, True],
        }

        plan = planner.create_and_save_study_plan(
            student,
            start_date="2026-12-03",
            diagnostic_answers=diagnostic_answers,
            db_path=self.db_path,
        )

        self.assertEqual(plan["gap_topic_ids"], ["loops", "functions"])
        self.assertNotIn("variables", [t.topic_id for t in plan["tasks"]])

        saved_tasks = database.load_study_tasks(student.id, db_path=self.db_path)
        self.assertEqual(len(saved_tasks), 2)
        self.assertEqual(saved_tasks[0].topic_id, "loops")
        self.assertEqual(saved_tasks[0].scheduled_date, "2026-12-03")
        self.assertEqual(saved_tasks[1].topic_id, "functions")
        self.assertEqual(saved_tasks[1].scheduled_date, "2026-12-04")

    def test_plan_without_diagnostic_schedules_all_topics(self):
        student = Student("Hina", hobby="Sports", level="Beginner", daily_minutes=40)
        plan = planner.create_and_save_study_plan(
            student, start_date="2026-12-03", db_path=self.db_path
        )
        saved_tasks = database.load_study_tasks(student.id, db_path=self.db_path)
        self.assertEqual(len(saved_tasks), 8)
        self.assertEqual(len(plan["tasks"]), 8)

    def test_end_to_end_task_persistence(self):
        topics = planner.load_topics()
        topic_durations = {t.topic_id: t.estimated_minutes for t in topics}

        student = Student("Omar", hobby="Music", level="Beginner", daily_minutes=40)
        plan = planner.create_and_save_study_plan(
            student, start_date="2026-12-03", db_path=self.db_path
        )
        generated_tasks = plan["tasks"]
        saved_tasks = database.load_study_tasks(student.id, db_path=self.db_path)

        self.assertEqual(len(saved_tasks), len(generated_tasks))
        self.assertEqual(
            [t.student_id for t in saved_tasks], [student.id] * len(generated_tasks)
        )
        self.assertEqual(
            [t.topic_id for t in saved_tasks], [t.topic_id for t in generated_tasks]
        )
        self.assertEqual(
            [t.scheduled_date for t in saved_tasks],
            [t.scheduled_date for t in generated_tasks],
        )
        self.assertEqual(
            [t.duration_minutes for t in saved_tasks],
            [topic_durations[t.topic_id] for t in saved_tasks],
        )


class TestDiagnosticQuiz(unittest.TestCase):
    """Tests for diagnostic quiz scoring, submission, and DB persistence."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_quiz.db"
        database.create_tables(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_quiz_scoring_and_database_persistence(self):
        student = Student("Bilal", hobby="Gaming", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)
        topics = planner.load_topics()

        selected_answers = {}
        for topic in topics:
            for idx, q in enumerate(topic.quiz_questions):
                key = f"{topic.topic_id}_{idx}"
                if topic.topic_id == "variables":
                    selected_answers[key] = q["answer"]
                elif topic.topic_id == "data_types":
                    selected_answers[key] = q["answer"] if idx == 0 else "wrong"
                else:
                    selected_answers[key] = "wrong"

        results = app.evaluate_and_save_diagnostic(
            student,
            topics,
            selected_answers,
            date_taken="2026-12-03",
            db_path=self.db_path,
        )

        self.assertEqual(results["variables"], {"score": 100.0, "is_gap": False})
        self.assertEqual(results["data_types"], {"score": 50.0, "is_gap": True})
        self.assertEqual(results["loops"], {"score": 0.0, "is_gap": True})

        conn = database.get_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM quiz_results WHERE student_id = ?;", (student.id,)
            ).fetchall()
        finally:
            conn.close()

        self.assertEqual(len(rows), len(topics))
        saved_scores = {row["topic_id"]: row["score"] for row in rows}
        self.assertEqual(saved_scores["variables"], 100.0)
        self.assertEqual(saved_scores["data_types"], 50.0)
        self.assertEqual(saved_scores["loops"], 0.0)
        self.assertTrue(all(row["quiz_type"] == "diagnostic" for row in rows))

    def test_unanswered_questions_rejected_without_saving(self):
        student = Student("Nadia", hobby="Music", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)
        topics = planner.load_topics()

        incomplete_answers = {"variables_0": topics[0].quiz_questions[0]["answer"]}
        self.assertEqual(app.count_unanswered(topics, incomplete_answers), 15)

        with self.assertRaises(ValueError):
            app.evaluate_and_save_diagnostic(
                student, topics, incomplete_answers, db_path=self.db_path
            )

        conn = database.get_connection(self.db_path)
        try:
            count = conn.execute(
                "SELECT COUNT(*) FROM quiz_results WHERE student_id = ?;", (student.id,)
            ).fetchone()[0]
        finally:
            conn.close()

        self.assertEqual(count, 0)


class TestStudyPlanPage(unittest.TestCase):
    """Tests for personalized study plan generation and duplicate prevention."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_plan_page.db"
        database.create_tables(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_no_plan_before_diagnostic(self):
        student = Student("Tariq", hobby="Sports", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)

        res = app.generate_plan_if_missing(
            student, start_date="2026-12-03", db_path=self.db_path
        )
        self.assertFalse(res["created"])
        self.assertEqual(res["reason"], "no_diagnostic")
        self.assertEqual(res["tasks"], [])

    def test_generate_plan_and_prevent_duplicate(self):
        student = Student("Sana", hobby="Gaming", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)
        topics = planner.load_topics()

        selected_answers = {}
        for topic in topics:
            for idx, q in enumerate(topic.quiz_questions):
                key = f"{topic.topic_id}_{idx}"
                selected_answers[key] = (
                    q["answer"] if topic.topic_id not in {"loops", "lists"} else "wrong"
                )

        app.evaluate_and_save_diagnostic(
            student,
            topics,
            selected_answers,
            date_taken="2026-12-03",
            db_path=self.db_path,
        )

        first = app.generate_plan_if_missing(
            student, start_date="2026-12-03", db_path=self.db_path
        )
        self.assertTrue(first["created"])
        self.assertEqual(first["reason"], "created")
        self.assertEqual([t.topic_id for t in first["tasks"]], ["loops", "lists"])
        self.assertEqual(first["tasks"][0].scheduled_date, "2026-12-03")
        self.assertEqual(first["tasks"][1].scheduled_date, "2026-12-04")

        # Calling again must not create duplicate tasks
        second = app.generate_plan_if_missing(
            student, start_date="2026-12-03", db_path=self.db_path
        )
        self.assertFalse(second["created"])
        self.assertEqual(second["reason"], "exists")
        self.assertEqual(
            len(database.load_study_tasks(student.id, db_path=self.db_path)), 2
        )

        df = app.build_plan_dataframe(second["tasks"], topics, student.hobby)
        self.assertEqual(
            list(df.columns),
            ["Date", "Topic", "Hobby Theme", "Duration (min)", "Status"],
        )
        self.assertEqual(len(df), 2)
        self.assertEqual(df["Hobby Theme"].iloc[0], "Gaming")


class TestLessonLearning(unittest.TestCase):
    """Tests for lesson display, hobby fallback, and task completion persistence."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_lesson.db"
        database.create_tables(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_lesson_display_with_hobby_and_fallback(self):
        topics = planner.load_topics()
        loops_topic = next(t for t in topics if t.topic_id == "loops")

        gaming_view = app.get_lesson_view_data(loops_topic, "Gaming")
        self.assertEqual(gaming_view["title"], "Loops")
        self.assertEqual(gaming_view["objective"], loops_topic.objective)
        self.assertEqual(gaming_view["estimated_minutes"], 25)
        self.assertIn("round_num", gaming_view["example"])

        fallback_view = app.get_lesson_view_data(loops_topic, "Photography")
        self.assertEqual(fallback_view["example"], loops_topic.hobby_examples["Default"])

    def test_task_completion_persistence(self):
        student = Student("Bilal", hobby="Music", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)

        task = StudyTask(student.id, "variables", "2026-12-03", "lesson", 15)
        database.save_study_task_model(task, db_path=self.db_path)
        self.assertEqual(task.status, "pending")

        updated = app.complete_study_task(task, db_path=self.db_path)
        self.assertTrue(updated)
        self.assertEqual(task.status, "completed")

        reloaded = database.load_study_tasks(student.id, db_path=self.db_path)
        self.assertEqual(len(reloaded), 1)
        self.assertEqual(reloaded[0].status, "completed")

        with self.assertRaises(ValueError):
            database.update_study_task_status(task.id, "invalid", db_path=self.db_path)


class TestExercisePractice(unittest.TestCase):
    """Tests for exercise prompts, rule-based checking, and DB persistence."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_exercise.db"
        database.create_tables(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_exercise_prompt_hobby_and_fallback(self):
        topics = planner.load_topics()
        vars_topic = next(t for t in topics if t.topic_id == "variables")
        self.assertIn("player_level", app.get_exercise_prompt(vars_topic, "Gaming"))
        self.assertIn("level", app.get_exercise_prompt(vars_topic, "Photography"))

    def test_rule_based_checking_without_code_execution(self):
        topics = planner.load_topics()
        vars_topic = next(t for t in topics if t.topic_id == "variables")
        loops_topic = next(t for t in topics if t.topic_id == "loops")
        cond_topic = next(t for t in topics if t.topic_id == "conditions")

        self.assertTrue(app.check_exercise_submission(vars_topic, " 2 "))
        self.assertFalse(app.check_exercise_submission(vars_topic, "1 + 1"))
        self.assertTrue(app.check_exercise_submission(loops_topic, "1\n2\n3"))
        self.assertTrue(app.check_exercise_submission(cond_topic, "pass"))
        self.assertFalse(app.check_exercise_submission(cond_topic, "Fail"))

    def test_submit_and_save_exercise_attempt(self):
        student = Student("Zara", hobby="Sports", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)
        topics = planner.load_topics()
        vars_topic = next(t for t in topics if t.topic_id == "variables")

        with self.assertRaises(ValueError):
            app.submit_exercise_attempt(
                student, vars_topic, "   ", db_path=self.db_path
            )

        pass_res = app.submit_exercise_attempt(
            student,
            vars_topic,
            "2",
            date_attempted="2026-12-03",
            db_path=self.db_path,
        )
        self.assertTrue(pass_res["passed"])

        fail_res = app.submit_exercise_attempt(
            student,
            vars_topic,
            "5",
            date_attempted="2026-12-03",
            db_path=self.db_path,
        )
        self.assertFalse(fail_res["passed"])

        attempts = database.get_exercise_attempts(
            student.id, vars_topic.topic_id, db_path=self.db_path
        )
        self.assertEqual(len(attempts), 2)
        self.assertEqual([a["passed"] for a in attempts], [0, 1])

    def test_topic_quiz_with_marks_scoring_and_persistence(self):
        student = Student("Noor", hobby="Gaming", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)
        journey_id = database.get_journeys(student.id, db_path=self.db_path)[0]["id"]
        vars_topic = planner.load_topics(skill="Python")[0]

        with self.assertRaises(ValueError):
            app.submit_topic_quiz_with_marks(
                student, vars_topic, {0: None}, journey_id=journey_id, db_path=self.db_path
            )

        full_marks = app.submit_topic_quiz_with_marks(
            student,
            vars_topic,
            {
                0: vars_topic.quiz_questions[0]["answer"],
                1: vars_topic.quiz_questions[1]["answer"],
            },
            date_taken="2026-12-03",
            journey_id=journey_id,
            db_path=self.db_path,
        )
        self.assertEqual(full_marks["marks_obtained"], 2)
        self.assertEqual(full_marks["total_marks"], 2)
        self.assertEqual(full_marks["score_pct"], 100.0)
        self.assertTrue(full_marks["passed"])

        half_marks = app.submit_topic_quiz_with_marks(
            student,
            vars_topic,
            {0: vars_topic.quiz_questions[0]["answer"], 1: "wrong"},
            date_taken="2026-12-03",
            journey_id=journey_id,
            db_path=self.db_path,
        )
        self.assertEqual(half_marks["marks_obtained"], 1)
        self.assertEqual(half_marks["score_pct"], 50.0)
        self.assertFalse(half_marks["passed"])

        attempts = database.get_exercise_attempts(
            student.id, vars_topic.topic_id, journey_id=journey_id, db_path=self.db_path
        )
        self.assertEqual([a["passed"] for a in attempts], [0, 1])


class TestProgressDashboard(unittest.TestCase):
    """Tests for Progress Dashboard calculations and empty-state handling."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_dashboard.db"
        database.create_tables(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_empty_activity_handled_cleanly(self):
        student = Student("Imran", hobby="Gaming", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)
        topics = planner.load_topics()

        summary = app.compute_progress_summary(student, topics, db_path=self.db_path)
        self.assertEqual(summary["total_tasks"], 0)
        self.assertEqual(summary["completed_lessons"], 0)
        self.assertEqual(summary["pending_tasks"], 0)
        self.assertEqual(summary["overall_progress_pct"], 0.0)
        self.assertIsNone(summary["exercise_success_rate"])
        self.assertTrue(summary["diagnostic_df"].empty)
        self.assertEqual(summary["recommendations"], [])

    def test_progress_calculations_with_activity(self):
        student = Student("Ayesha", hobby="Music", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)
        topics = planner.load_topics()

        t1 = StudyTask(student.id, "variables", "2026-12-03", "lesson", 15, "completed")
        t2 = StudyTask(student.id, "loops", "2026-12-04", "lesson", 25, "pending")
        database.save_study_task_model(t1, db_path=self.db_path)
        database.save_study_task_model(t2, db_path=self.db_path)

        database.save_exercise_attempt(
            student.id, "variables", True, "2026-12-03", db_path=self.db_path
        )
        database.save_exercise_attempt(
            student.id, "loops", False, "2026-12-03", db_path=self.db_path
        )

        database.save_quiz_result(
            student.id, "variables", "diagnostic", 100.0, "2026-12-03", db_path=self.db_path
        )
        database.save_quiz_result(
            student.id, "loops", "diagnostic", 50.0, "2026-12-03", db_path=self.db_path
        )

        summary = app.compute_progress_summary(student, topics, db_path=self.db_path)
        self.assertEqual(summary["total_tasks"], 2)
        self.assertEqual(summary["completed_lessons"], 1)
        self.assertEqual(summary["pending_tasks"], 1)
        self.assertEqual(summary["overall_progress_pct"], 50.0)
        self.assertEqual(summary["exercise_success_rate"], 50.0)
        self.assertEqual(len(summary["diagnostic_df"]), 2)
        self.assertEqual(len(summary["recommendations"]), 2)


class TestRevisionAndMissedTasks(unittest.TestCase):
    """Tests for missed task detection, revision data, and rescheduling."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_revision.db"
        database.create_tables(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_sync_missed_tasks_ignores_today_and_future(self):
        student = Student("Hamza", hobby="Gaming", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)

        past_pending = StudyTask(student.id, "variables", "2026-12-01", "lesson", 15)
        today_pending = StudyTask(student.id, "data_types", "2026-12-03", "lesson", 15)
        future_pending = StudyTask(student.id, "loops", "2026-12-05", "lesson", 25)
        past_done = StudyTask(
            student.id, "operators", "2026-12-01", "lesson", 20, status="completed"
        )
        for task in (past_pending, today_pending, future_pending, past_done):
            database.save_study_task_model(task, db_path=self.db_path)

        tasks = database.load_study_tasks(student.id, db_path=self.db_path)
        newly_missed = app.sync_missed_tasks(
            tasks, today="2026-12-03", db_path=self.db_path
        )
        self.assertEqual([t.topic_id for t in newly_missed], ["variables"])

        reloaded = {
            t.topic_id: t.status
            for t in database.load_study_tasks(student.id, db_path=self.db_path)
        }
        self.assertEqual(reloaded["variables"], "missed")
        self.assertEqual(reloaded["data_types"], "pending")
        self.assertEqual(reloaded["loops"], "pending")
        self.assertEqual(reloaded["operators"], "completed")

    def test_revision_data_and_reschedule_or_complete(self):
        student = Student("Mariam", hobby="Music", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)
        topics = planner.load_topics()

        t1 = StudyTask(student.id, "loops", "2026-12-01", "lesson", 25)
        t2 = StudyTask(student.id, "loops", "2026-12-02", "lesson", 25)
        database.save_study_task_model(t1, db_path=self.db_path)
        database.save_study_task_model(t2, db_path=self.db_path)

        database.save_quiz_result(
            student.id, "variables", "diagnostic", 90.0, "2026-12-01", db_path=self.db_path
        )
        database.save_quiz_result(
            student.id, "loops", "diagnostic", 55.0, "2026-12-01", db_path=self.db_path
        )

        data = app.get_revision_and_missed_data(
            student, topics, today="2026-12-03", db_path=self.db_path
        )
        self.assertEqual([item["topic_id"] for item in data["below_70"]], ["loops"])
        self.assertEqual(len(data["missed_tasks"]), 2)
        recs = {r["topic_id"]: r["Recommendation"] for r in data["recommendations"]}
        self.assertEqual(recs["loops"], "High Priority Revision")
        self.assertEqual(recs["variables"], "On Track")

        with self.assertRaises(ValueError):
            app.reschedule_task_to_future(
                data["missed_tasks"][0],
                "2026-12-03",
                today="2026-12-03",
                db_path=self.db_path,
            )

        app.reschedule_task_to_future(
            data["missed_tasks"][0],
            "2026-12-10",
            today="2026-12-03",
            db_path=self.db_path,
        )
        app.complete_study_task(data["missed_tasks"][1], db_path=self.db_path)

        reloaded = database.load_study_tasks(student.id, db_path=self.db_path)
        by_id = {t.id: t for t in reloaded}
        self.assertEqual(by_id[t1.id].status, "pending")
        self.assertEqual(by_id[t1.id].scheduled_date, "2026-12-10")
        self.assertEqual(by_id[t2.id].status, "completed")


class TestEndToEndStudentJourney(unittest.TestCase):
    """End-to-end integration test covering the full student workflow."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_e2e.db"
        database.create_tables(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_complete_student_journey_registration_to_revision(self):
        # 1. Registration
        student = Student("Ali", hobby="Gaming", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)
        self.assertIsNotNone(student.id)

        # 2. Diagnostic Quiz (2 gaps: loops, lists)
        topics = planner.load_topics()
        answers = {}
        for topic in topics:
            for idx, q in enumerate(topic.quiz_questions):
                key = f"{topic.topic_id}_{idx}"
                answers[key] = (
                    "wrong" if topic.topic_id in {"loops", "lists"} else q["answer"]
                )
        diag_results = app.evaluate_and_save_diagnostic(
            student, topics, answers, date_taken="2026-12-03", db_path=self.db_path
        )
        self.assertTrue(diag_results["loops"]["is_gap"])
        self.assertTrue(diag_results["lists"]["is_gap"])
        self.assertFalse(diag_results["variables"]["is_gap"])

        # 3. Personalized Study Plan
        plan = app.generate_plan_if_missing(
            student, start_date="2026-12-03", db_path=self.db_path
        )
        self.assertTrue(plan["created"])
        self.assertEqual([t.topic_id for t in plan["tasks"]], ["loops", "lists"])

        # 4. Lesson Learning (Gaming example + mark loops completed)
        loops_topic = next(t for t in topics if t.topic_id == "loops")
        lesson_view = app.get_lesson_view_data(loops_topic, student.hobby)
        self.assertIn("round_num", lesson_view["example"])
        app.complete_study_task(plan["tasks"][0], db_path=self.db_path)

        # 5. Exercise Practice (pass loops exercise)
        ex_res = app.submit_exercise_attempt(
            student,
            loops_topic,
            "1\n2\n3",
            date_attempted="2026-12-03",
            db_path=self.db_path,
        )
        self.assertTrue(ex_res["passed"])

        # 6. Progress Dashboard (before due date of lists)
        summary = app.compute_progress_summary(
            student, topics, today="2026-12-03", db_path=self.db_path
        )
        self.assertEqual(summary["completed_lessons"], 1)
        self.assertEqual(summary["pending_tasks"], 1)
        self.assertEqual(summary["overall_progress_pct"], 50.0)
        self.assertEqual(summary["exercise_success_rate"], 100.0)

        # 7. Revision & Missed Tasks (advance to 2026-12-05 -> lists is overdue)
        rev_data = app.get_revision_and_missed_data(
            student, topics, today="2026-12-05", db_path=self.db_path
        )
        self.assertEqual(
            [item["topic_id"] for item in rev_data["below_70"]], ["loops", "lists"]
        )
        self.assertEqual([t.topic_id for t in rev_data["missed_tasks"]], ["lists"])

        app.reschedule_task_to_future(
            rev_data["missed_tasks"][0],
            "2026-12-06",
            today="2026-12-05",
            db_path=self.db_path,
        )
        reloaded = database.load_study_tasks(student.id, db_path=self.db_path)
        lists_task = next(t for t in reloaded if t.topic_id == "lists")
        self.assertEqual(lists_task.status, "pending")
        self.assertEqual(lists_task.scheduled_date, "2026-12-06")


class TestMultiSkillJourneys(unittest.TestCase):
    """Tests for multi-skill curricula, schema migration, and independent journeys."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_multiskill.db"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_all_five_skills_load_cleanly(self):
        skills = planner.get_available_skills()
        self.assertEqual(
            skills,
            ["Python", "LLMs / AI", "C++", "Web Design & Development", "Rust"],
        )
        for skill in skills:
            topics = planner.load_topics(skill=skill)
            self.assertGreaterEqual(len(topics), 5)
            for topic in topics:
                self.assertTrue(topic.objective)
                self.assertTrue(topic.quiz_questions)
                self.assertTrue(topic.get_example("Gaming"))

    def test_legacy_schema_migration_preserves_existing_python_data(self):
        # Create legacy tables without learning_journeys or journey_id
        conn = database.get_connection(self.db_path)
        try:
            conn.executescript(
                """
                CREATE TABLE students (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    goal TEXT NOT NULL,
                    hobby TEXT NOT NULL,
                    level TEXT NOT NULL,
                    daily_minutes INTEGER NOT NULL
                );
                CREATE TABLE study_tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    topic_id TEXT NOT NULL,
                    scheduled_date TEXT NOT NULL,
                    task_type TEXT NOT NULL,
                    duration_minutes INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending'
                );
                CREATE TABLE quiz_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    topic_id TEXT NOT NULL,
                    quiz_type TEXT NOT NULL,
                    score REAL NOT NULL,
                    date_taken TEXT NOT NULL
                );
                CREATE TABLE exercise_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id INTEGER NOT NULL,
                    topic_id TEXT NOT NULL,
                    passed INTEGER NOT NULL,
                    date_attempted TEXT NOT NULL
                );
                INSERT INTO students (name, goal, hobby, level, daily_minutes)
                VALUES ('LegacyStudent', 'Python', 'Gaming', 'Beginner', 30);
                INSERT INTO study_tasks (student_id, topic_id, scheduled_date, task_type, duration_minutes, status)
                VALUES (1, 'variables', '2026-12-03', 'lesson', 15, 'completed');
                INSERT INTO quiz_results (student_id, topic_id, quiz_type, score, date_taken)
                VALUES (1, 'variables', 'diagnostic', 100.0, '2026-12-03');
                """
            )
            conn.commit()
        finally:
            conn.close()

        # Run migration
        database.create_tables(self.db_path)

        journeys = database.get_journeys(1, db_path=self.db_path)
        self.assertEqual(len(journeys), 1)
        self.assertEqual(journeys[0]["skill"], "Python")

        tasks = database.load_study_tasks(
            1, journey_id=journeys[0]["id"], db_path=self.db_path
        )
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].status, "completed")

        scores = database.get_latest_diagnostic_scores(
            1, journey_id=journeys[0]["id"], db_path=self.db_path
        )
        self.assertEqual(scores["variables"], 100.0)

    def test_multiple_independent_journeys_for_one_student(self):
        database.create_tables(self.db_path)
        student = Student("Sara", goal="Python", hobby="Music", level="Beginner", daily_minutes=30)
        database.save_student_model(student, db_path=self.db_path)

        python_journey = database.get_journeys(student.id, db_path=self.db_path)[0]
        rust_journey_id = database.create_journey(
            student.id, "Rust", "Beginner", 45, db_path=self.db_path
        )

        # Diagnostic for Python (all gaps) vs Rust (all gaps)
        py_topics = planner.load_topics(skill="Python")
        rust_topics = planner.load_topics(skill="Rust")

        app.evaluate_and_save_diagnostic(
            student,
            py_topics,
            {f"{t.topic_id}_{i}": "wrong" for t in py_topics for i in range(len(t.quiz_questions))},
            date_taken="2026-12-03",
            journey_id=python_journey["id"],
            db_path=self.db_path,
        )
        app.evaluate_and_save_diagnostic(
            student,
            rust_topics,
            {f"{t.topic_id}_{i}": "wrong" for t in rust_topics for i in range(len(t.quiz_questions))},
            date_taken="2026-12-03",
            journey_id=rust_journey_id,
            db_path=self.db_path,
        )

        py_plan = app.generate_plan_if_missing(
            student,
            start_date="2026-12-03",
            skill="Python",
            journey_id=python_journey["id"],
            db_path=self.db_path,
        )
        rust_plan = app.generate_plan_if_missing(
            student,
            start_date="2026-12-03",
            skill="Rust",
            journey_id=rust_journey_id,
            db_path=self.db_path,
        )

        self.assertEqual(len(py_plan["tasks"]), 8)
        self.assertEqual(len(rust_plan["tasks"]), 5)

        # Complete first Rust task only
        app.complete_study_task(rust_plan["tasks"][0], db_path=self.db_path)

        overview = app.build_all_journeys_overview(student.id, db_path=self.db_path)
        self.assertEqual(len(overview), 2)
        py_row = overview[overview["Skill"] == "Python"].iloc[0]
        rust_row = overview[overview["Skill"] == "Rust"].iloc[0]
        self.assertEqual(py_row["Progress (%)"], 0.0)
        self.assertEqual(rust_row["Progress (%)"], 20.0)


class TestThemeContrast(unittest.TestCase):
    """Regression tests ensuring light theme and dark text contrast are enforced."""

    def test_streamlit_config_enforces_light_theme(self):
        config_path = Path(__file__).resolve().parent / ".streamlit" / "config.toml"
        self.assertTrue(config_path.exists())
        content = config_path.read_text(encoding="utf-8")
        self.assertIn('base = "light"', content)
        self.assertIn('textColor = "#0F172A"', content)
        self.assertIn('backgroundColor = "#F8FAFC"', content)

    def test_inject_saas_theme_sets_dark_text_for_main_content(self):
        captured = []
        original_markdown = app.st.markdown
        app.st.markdown = lambda body, **kwargs: captured.append(body)
        try:
            app.inject_saas_theme()
        finally:
            app.st.markdown = original_markdown

        self.assertEqual(len(captured), 1)
        css = captured[0]
        self.assertIn('[data-testid="stMain"] [data-testid="stWidgetLabel"]', css)
        self.assertIn("color: #0F172A !important;", css)
        self.assertIn(".memento-card", css)


if __name__ == "__main__":
    unittest.main()
