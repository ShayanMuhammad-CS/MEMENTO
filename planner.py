"""Planning logic for loading topics, prioritizing gaps, and saving study tasks."""

import json
from pathlib import Path

import database
from models import LearningManager, Student, StudyTask, Topic

CONTENT_PATH = Path(__file__).resolve().parent / "content.json"


def load_topics(content_path=CONTENT_PATH):
    """Load Python topics from content.json as Topic objects."""
    with open(content_path, "r", encoding="utf-8") as file:
        data = json.load(file)
    return [Topic(**item) for item in data]


def prioritize_topics(topics, diagnostic_results):
    """Put diagnostic knowledge-gap topics first and skip mastered topics."""
    if not diagnostic_results:
        return list(topics), [t.topic_id for t in topics], []

    gap_ids = []
    mastered_ids = []
    for topic in topics:
        result = diagnostic_results.get(topic.topic_id)
        if result is None or result["is_gap"]:
            gap_ids.append(topic.topic_id)
        else:
            mastered_ids.append(topic.topic_id)

    prioritized = [t for t in topics if t.topic_id in gap_ids]
    return prioritized, gap_ids, mastered_ids


def create_and_save_study_plan(
    student,
    start_date,
    diagnostic_answers=None,
    content_path=CONTENT_PATH,
    db_path=database.DB_PATH,
):
    """Generate a personalized study calendar and save tasks to SQLite."""
    topics = load_topics(content_path)

    if student.id is None:
        database.save_student_model(student, db_path=db_path)

    manager = LearningManager(student, topics)
    diagnostic_results = manager.evaluate_diagnostic(diagnostic_answers)

    prioritized_topics, gap_ids, mastered_ids = prioritize_topics(
        topics, diagnostic_results
    )

    plan_manager = LearningManager(student, prioritized_topics)
    tasks = plan_manager.generate_calendar(start_date)

    for task in tasks:
        database.save_study_task_model(task, db_path=db_path)

    return {
        "tasks": tasks,
        "diagnostic_results": diagnostic_results,
        "gap_topic_ids": gap_ids,
        "mastered_topic_ids": mastered_ids,
    }
