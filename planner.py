"""Planning logic for loading multi-skill topics, prioritizing gaps, and saving tasks."""

import json
from pathlib import Path

import database
from models import LearningManager, Topic

CONTENT_PATH = Path(__file__).resolve().parent / "content.json"
SUPPORTED_SKILLS = [
    "Python",
    "LLMs / AI",
    "C++",
    "Web Design & Development",
    "Rust",
]


def get_available_skills(content_path=CONTENT_PATH):
    """Return the list of available learning skills in content.json."""
    with open(content_path, "r", encoding="utf-8") as file:
        data = json.load(file)
    if isinstance(data, dict):
        return list(data.keys())
    return ["Python"]


def load_topics(content_path=CONTENT_PATH, skill="Python"):
    """Load topics for a given skill from content.json as Topic objects."""
    with open(content_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        items = data.get(skill)
        if items is None:
            raise ValueError(f"Unsupported skill '{skill}' in {content_path}.")
    else:
        raise ValueError("Invalid content.json format.")

    return [Topic(**item) for item in items]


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
    skill=None,
    journey_id=None,
    content_path=CONTENT_PATH,
    db_path=database.DB_PATH,
):
    """Generate a personalized study calendar and save tasks to SQLite."""
    target_skill = skill or student.goal
    topics = load_topics(content_path=content_path, skill=target_skill)

    if student.id is None:
        database.save_student_model(student, db_path=db_path)

    if journey_id is None:
        journeys = database.get_journeys(student.id, db_path=db_path)
        matching = [j for j in journeys if j["skill"] == target_skill]
        if matching:
            journey_id = matching[0]["id"]
        else:
            journey_id = database.create_journey(
                student.id,
                target_skill,
                student.level,
                student.daily_minutes,
                db_path=db_path,
            )

    manager = LearningManager(student, topics)
    diagnostic_results = manager.evaluate_diagnostic(diagnostic_answers)

    prioritized_topics, gap_ids, mastered_ids = prioritize_topics(
        topics, diagnostic_results
    )

    plan_manager = LearningManager(student, prioritized_topics)
    tasks = plan_manager.generate_calendar(start_date)

    for task in tasks:
        database.save_study_task_model(task, journey_id=journey_id, db_path=db_path)

    return {
        "tasks": tasks,
        "journey_id": journey_id,
        "skill": target_skill,
        "diagnostic_results": diagnostic_results,
        "gap_topic_ids": gap_ids,
        "mastered_topic_ids": mastered_ids,
    }
