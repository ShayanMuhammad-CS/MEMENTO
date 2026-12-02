"""Core OOP classes for the MEMENTO learning system."""

from datetime import date, datetime, timedelta
import numpy as np
import pandas as pd


class Student:
    """Represents a student profile and their study preferences."""

    def __init__(
        self,
        name,
        goal="Python",
        hobby="Default",
        level="Beginner",
        daily_minutes=30,
        student_id=None,
    ):
        if not str(name).strip():
            raise ValueError("Student name cannot be empty.")
        if int(daily_minutes) <= 0:
            raise ValueError("daily_minutes must be greater than 0.")

        self.id = student_id
        self.name = str(name).strip()
        self.goal = goal
        self.hobby = hobby or "Default"
        self.level = level
        self.daily_minutes = int(daily_minutes)

    def to_dict(self):
        """Return the student profile as a dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "goal": self.goal,
            "hobby": self.hobby,
            "level": self.level,
            "daily_minutes": self.daily_minutes,
        }


class Topic:
    """Represents a Python learning topic with hobby-themed examples."""

    def __init__(
        self,
        topic_id,
        title,
        objective,
        lesson_text,
        hobby_examples=None,
        exercise=None,
        quiz_questions=None,
        estimated_minutes=20,
    ):
        if int(estimated_minutes) <= 0:
            raise ValueError("estimated_minutes must be greater than 0.")

        self.topic_id = topic_id
        self.title = title
        self.objective = objective
        self.lesson_text = lesson_text
        self.hobby_examples = hobby_examples or {}
        self.exercise = exercise or {}
        self.quiz_questions = quiz_questions or []
        self.estimated_minutes = int(estimated_minutes)

    def get_example(self, hobby):
        """Return an example themed around the student's hobby or a default."""
        if hobby in self.hobby_examples:
            return self.hobby_examples[hobby]
        return self.hobby_examples.get("Default", "")


class StudyTask:
    """Represents a single scheduled study task on the student's calendar."""

    VALID_STATUSES = {"pending", "completed", "missed"}

    def __init__(
        self,
        student_id,
        topic_id,
        scheduled_date,
        task_type,
        duration_minutes,
        status="pending",
        task_id=None,
    ):
        if int(duration_minutes) <= 0:
            raise ValueError("duration_minutes must be greater than 0.")
        if status not in self.VALID_STATUSES:
            raise ValueError(f"status must be one of {sorted(self.VALID_STATUSES)}.")

        self.id = task_id
        self.student_id = student_id
        self.topic_id = topic_id
        self.scheduled_date = str(scheduled_date)
        self.task_type = task_type
        self.duration_minutes = int(duration_minutes)
        self.status = status

    def mark_completed(self):
        """Mark this study task as completed."""
        self.status = "completed"

    def mark_missed(self):
        """Mark this study task as missed."""
        self.status = "missed"

    def to_dict(self):
        """Return the study task as a dictionary."""
        return {
            "id": self.id,
            "student_id": self.student_id,
            "topic_id": self.topic_id,
            "scheduled_date": self.scheduled_date,
            "task_type": self.task_type,
            "duration_minutes": self.duration_minutes,
            "status": self.status,
        }


class LearningManager:
    """Coordinates diagnostic evaluation, calendar scheduling, and revision rules."""

    def __init__(self, student, topics=None, tasks=None):
        self.student = student
        self.topics = topics or []
        self.tasks = tasks or []

    def evaluate_diagnostic(self, answers):
        """Calculate per-topic accuracy (%) and flag topics below 70% as gaps."""
        if not answers:
            return {}

        results = {}
        for topic_id, correctness_list in answers.items():
            if not correctness_list:
                score = 0.0
            else:
                score = float(np.mean(correctness_list) * 100.0)
            results[topic_id] = {
                "score": round(score, 2),
                "is_gap": score < 70.0,
            }
        return results

    def generate_calendar(self, start_date, gap_topic_ids=None):
        """Schedule topics across days without exceeding daily study minutes."""
        if isinstance(start_date, str):
            current_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        elif isinstance(start_date, date):
            current_date = start_date
        else:
            raise ValueError("start_date must be a date object or YYYY-MM-DD string.")

        topics_to_schedule = [
            topic
            for topic in self.topics
            if gap_topic_ids is None or topic.topic_id in gap_topic_ids
        ]

        generated_tasks = []
        minutes_used_today = 0

        for topic in topics_to_schedule:
            duration = topic.estimated_minutes
            if (
                minutes_used_today > 0
                and minutes_used_today + duration > self.student.daily_minutes
            ):
                current_date += timedelta(days=1)
                minutes_used_today = 0

            task = StudyTask(
                student_id=self.student.id,
                topic_id=topic.topic_id,
                scheduled_date=current_date.isoformat(),
                task_type="lesson",
                duration_minutes=duration,
            )
            generated_tasks.append(task)
            minutes_used_today += duration

        self.tasks = generated_tasks
        return generated_tasks

    def get_revision_recommendations(self, results_df):
        """Recommend topics for revision based on quiz scores and missed tasks."""
        if results_df is None or results_df.empty:
            return []
        if "topic_id" not in results_df.columns or "score" not in results_df.columns:
            return []

        recommendations = []
        for topic_id, group in results_df.groupby("topic_id", sort=False):
            raw_score = group["score"].iloc[-1]
            latest_score = 0.0 if pd.isna(raw_score) else float(raw_score)

            if "missed_tasks" in group.columns:
                missed_series = pd.to_numeric(
                    group["missed_tasks"], errors="coerce"
                ).fillna(0)
                missed_count = int(missed_series.max())
            else:
                missed_count = 0

            if latest_score < 70.0:
                status = "High Priority Revision"
            elif missed_count >= 2:
                status = "Recommended Review"
            else:
                status = "On Track"

            recommendations.append(
                {
                    "topic_id": topic_id,
                    "latest_score": latest_score,
                    "missed_tasks": missed_count,
                    "status": status,
                }
            )

        return recommendations
