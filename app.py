"""Streamlit interface for MEMENTO student onboarding and diagnostic quiz."""

from datetime import date, timedelta
import pandas as pd
import streamlit as st

import database
from models import LearningManager, Student
import planner


def count_unanswered(topics, selected_answers):
    """Count how many diagnostic quiz questions have not been answered."""
    missing = 0
    for topic in topics:
        for idx in range(len(topic.quiz_questions)):
            key = f"{topic.topic_id}_{idx}"
            if selected_answers.get(key) is None:
                missing += 1
    return missing


def evaluate_and_save_diagnostic(
    student, topics, selected_answers, date_taken=None, db_path=database.DB_PATH
):
    """Grade selected quiz answers, evaluate gaps, and save results to SQLite."""
    missing = count_unanswered(topics, selected_answers)
    if missing > 0:
        raise ValueError(
            f"Please answer all diagnostic questions before submitting ({missing} unanswered)."
        )

    date_str = str(date_taken or date.today().isoformat())

    correctness_by_topic = {}
    for topic in topics:
        checks = []
        for idx, question in enumerate(topic.quiz_questions):
            key = f"{topic.topic_id}_{idx}"
            chosen = selected_answers.get(key)
            checks.append(chosen == question["answer"])
        correctness_by_topic[topic.topic_id] = checks

    manager = LearningManager(student, topics)
    results = manager.evaluate_diagnostic(correctness_by_topic)

    for topic_id, info in results.items():
        database.save_quiz_result(
            student_id=student.id,
            topic_id=topic_id,
            quiz_type="diagnostic",
            score=info["score"],
            date_taken=date_str,
            db_path=db_path,
        )

    return results


def render_profile_page():
    """Render the welcome page and student profile form."""
    st.title("MEMENTO")
    st.subheader("Adaptive Personalized Learning Journey System")
    st.write(
        "Welcome! Set up your student profile below so MEMENTO can tailor your "
        "Python learning roadmap and examples around your interests."
    )

    with st.form("student_profile_form"):
        name = st.text_input("Student Name", placeholder="Enter your name")
        goal = st.selectbox("Learning Goal", ["Python"])
        hobby = st.selectbox(
            "Hobby / Interest", ["Gaming", "Music", "Sports", "Default"]
        )
        level = st.selectbox("Current Level", ["Beginner", "Intermediate"])
        daily_minutes = st.number_input(
            "Daily Study Availability (minutes)",
            min_value=10,
            max_value=240,
            value=30,
            step=5,
        )
        submitted = st.form_submit_button("Save Profile")

    if submitted:
        try:
            student = Student(
                name=name,
                goal=goal,
                hobby=hobby,
                level=level,
                daily_minutes=daily_minutes,
            )
            student_id = database.save_student_model(student)
            st.success(f"Profile saved for {student.name} (ID: {student_id})!")
        except ValueError as err:
            st.error(str(err))

    students = database.load_students()
    if students:
        st.divider()
        st.subheader("Saved Student Profiles")
        for s in students:
            st.write(
                f"**{s.name}** (ID: {s.id}) — Goal: {s.goal} | "
                f"Hobby: {s.hobby} | Level: {s.level} | "
                f"Daily Study: {s.daily_minutes} min"
            )


def _render_diagnostic_summary(topics, results):
    """Display topic-by-topic diagnostic quiz scores and gap status."""
    st.subheader("Diagnostic Summary")
    for topic in topics:
        info = results[topic.topic_id]
        status = "Knowledge Gap (< 70%)" if info["is_gap"] else "Mastered (>= 70%)"
        st.write(f"- **{topic.title}:** {info['score']}% — {status}")


def render_diagnostic_quiz_page():
    """Render the Python diagnostic quiz and save topic-level results."""
    st.title("Python Diagnostic Quiz")
    st.write(
        "Answer the questions below so MEMENTO can identify your strengths and "
        "knowledge gaps (topics scoring below 70%)."
    )

    students = database.load_students()
    if not students:
        st.info("Please create a student profile first on the Profile Setup page.")
        return

    selected_student = st.selectbox(
        "Select Student",
        students,
        format_func=lambda s: f"{s.name} (ID: {s.id})",
    )

    topics = planner.load_topics()
    submitted_key = f"diagnostic_submitted_{selected_student.id}"
    results_key = f"diagnostic_results_{selected_student.id}"

    if st.session_state.get(submitted_key):
        st.info(f"Diagnostic quiz already submitted for {selected_student.name}.")
        _render_diagnostic_summary(topics, st.session_state[results_key])
        if st.button("Retake Diagnostic Quiz"):
            st.session_state.pop(submitted_key, None)
            st.session_state.pop(results_key, None)
            st.rerun()
        return

    with st.form("diagnostic_quiz_form"):
        selected_answers = {}
        for topic in topics:
            st.subheader(topic.title)
            for idx, question in enumerate(topic.quiz_questions):
                key = f"{topic.topic_id}_{idx}"
                selected_answers[key] = st.radio(
                    question["question"],
                    question["options"],
                    index=None,
                    key=key,
                )

        submitted = st.form_submit_button("Submit Diagnostic Quiz")

    if submitted:
        missing = count_unanswered(topics, selected_answers)
        if missing > 0:
            st.warning(
                f"Please answer all questions before submitting ({missing} unanswered)."
            )
            return

        results = evaluate_and_save_diagnostic(
            selected_student, topics, selected_answers
        )
        st.session_state[submitted_key] = True
        st.session_state[results_key] = results
        st.success(f"Diagnostic quiz results saved for {selected_student.name}!")
        _render_diagnostic_summary(topics, results)


def generate_plan_if_missing(student, start_date=None, db_path=database.DB_PATH):
    """Generate and save a personalized study plan only if one does not exist."""
    existing_tasks = database.load_study_tasks(student.id, db_path=db_path)
    if existing_tasks:
        return {"created": False, "tasks": existing_tasks, "reason": "exists"}

    scores = database.get_latest_diagnostic_scores(student.id, db_path=db_path)
    if not scores:
        return {"created": False, "tasks": [], "reason": "no_diagnostic"}

    diagnostic_answers = {tid: [score / 100.0] for tid, score in scores.items()}
    plan = planner.create_and_save_study_plan(
        student,
        start_date=start_date or date.today().isoformat(),
        diagnostic_answers=diagnostic_answers,
        db_path=db_path,
    )
    return {
        "created": True,
        "tasks": plan["tasks"],
        "gap_topic_ids": plan["gap_topic_ids"],
        "mastered_topic_ids": plan["mastered_topic_ids"],
        "reason": "created",
    }


def build_plan_dataframe(tasks, topics, hobby):
    """Build a Pandas DataFrame of scheduled study tasks for display."""
    topic_map = {t.topic_id: t for t in topics}
    rows = []
    for task in tasks:
        topic = topic_map.get(task.topic_id)
        rows.append(
            {
                "Date": task.scheduled_date,
                "Topic": topic.title if topic else task.topic_id,
                "Hobby Theme": hobby,
                "Duration (min)": task.duration_minutes,
                "Status": task.status.capitalize(),
            }
        )
    return pd.DataFrame(rows)


def render_study_plan_page():
    """Render the Personalized Study Plan and daily schedule table."""
    st.title("Personalized Study Plan")
    st.write(
        "View your study calendar tailored to your diagnostic gaps, hobby theme, "
        "and daily study time limit."
    )

    students = database.load_students()
    if not students:
        st.info("Please create a student profile first on the Profile Setup page.")
        return

    selected_student = st.selectbox(
        "Select Student",
        students,
        format_func=lambda s: f"{s.name} (ID: {s.id})",
    )
    st.caption(
        f"Hobby Theme: **{selected_student.hobby}** | "
        f"Daily Limit: **{selected_student.daily_minutes} min/day**"
    )

    topics = planner.load_topics()
    existing_tasks = database.load_study_tasks(selected_student.id)

    if existing_tasks:
        st.info("Showing your existing saved study plan.")
        plan_df = build_plan_dataframe(existing_tasks, topics, selected_student.hobby)
        st.dataframe(plan_df, width="stretch", hide_index=True)
        return

    diagnostic_scores = database.get_latest_diagnostic_scores(selected_student.id)
    if not diagnostic_scores:
        st.info(
            "Please complete the Diagnostic Quiz first to generate your personalized study plan."
        )
        return

    start_date = st.date_input("Start Date", value=date.today())
    if st.button("Generate Personalized Study Plan"):
        result = generate_plan_if_missing(selected_student, start_date=start_date)
        if result["created"]:
            if result["tasks"]:
                st.success(
                    f"Created {len(result['tasks'])} study tasks for {selected_student.name}!"
                )
                plan_df = build_plan_dataframe(
                    result["tasks"], topics, selected_student.hobby
                )
                st.dataframe(plan_df, width="stretch", hide_index=True)
            else:
                st.success(
                    "Great job! You mastered all diagnostic topics—no gap tasks needed."
                )


def get_lesson_view_data(topic, hobby):
    """Prepare lesson details and a hobby-themed example for display."""
    return {
        "title": topic.title,
        "objective": topic.objective,
        "estimated_minutes": topic.estimated_minutes,
        "lesson_text": topic.lesson_text,
        "example": topic.get_example(hobby),
    }


def complete_study_task(task, db_path=database.DB_PATH):
    """Mark a StudyTask completed and persist the status in SQLite."""
    task.mark_completed()
    return database.update_study_task_status(task.id, task.status, db_path=db_path)


def render_lesson_learning_page():
    """Render the Lesson Learning page for scheduled topics."""
    st.title("Lesson Learning")
    st.write(
        "Select a topic from your study plan to read the lesson, see an example "
        "tailored to your hobby, and mark it completed."
    )

    students = database.load_students()
    if not students:
        st.info("Please create a student profile first on the Profile Setup page.")
        return

    selected_student = st.selectbox(
        "Select Student",
        students,
        format_func=lambda s: f"{s.name} (ID: {s.id})",
    )

    tasks = database.load_study_tasks(selected_student.id)
    if not tasks:
        st.info(
            "No scheduled study tasks found. Generate a Personalized Study Plan first."
        )
        return

    topics = planner.load_topics()
    topic_map = {t.topic_id: t for t in topics}

    selected_task = st.selectbox(
        "Select Scheduled Topic",
        tasks,
        format_func=lambda t: (
            f"{topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id} "
            f"({t.scheduled_date} — {t.status.capitalize()})"
        ),
    )

    topic = topic_map.get(selected_task.topic_id)
    if not topic:
        st.error(f"Topic '{selected_task.topic_id}' was not found in content.json.")
        return

    lesson = get_lesson_view_data(topic, selected_student.hobby)
    st.subheader(lesson["title"])
    st.caption(
        f"Estimated Duration: **{lesson['estimated_minutes']} minutes** | "
        f"Hobby Theme: **{selected_student.hobby}** | "
        f"Status: **{selected_task.status.capitalize()}**"
    )
    st.markdown(f"**Learning Objective:** {lesson['objective']}")
    st.write(lesson["lesson_text"])

    st.markdown(f"**Example ({selected_student.hobby} Theme):**")
    st.code(lesson["example"], language="python")

    if selected_task.status == "completed":
        st.success("This lesson is marked as completed.")
    elif st.button("Mark Lesson as Completed"):
        complete_study_task(selected_task)
        st.success(f"Marked '{lesson['title']}' as completed!")
        st.rerun()


def get_exercise_prompt(topic, hobby):
    """Return the hobby-themed exercise prompt or default prompt."""
    hobby_prompts = topic.exercise.get("hobby_prompts", {})
    if hobby in hobby_prompts:
        return hobby_prompts[hobby]
    if "Default" in hobby_prompts:
        return hobby_prompts["Default"]
    return topic.exercise.get("prompt", "")


def check_exercise_submission(topic, student_input):
    """Compare student input against expected_output without executing code."""
    submitted = (student_input or "").replace("\r\n", "\n").strip()
    expected = str(topic.exercise.get("expected_output", "")).replace("\r\n", "\n").strip()
    if not submitted or not expected:
        return False
    if submitted.lower() == expected.lower():
        return True
    lines = [line.strip().lower() for line in submitted.splitlines() if line.strip()]
    return expected.lower() in lines


def submit_exercise_attempt(
    student, topic, student_input, date_attempted=None, db_path=database.DB_PATH
):
    """Validate, check, and save an exercise attempt to exercise_attempts."""
    if not (student_input or "").strip():
        raise ValueError("Please enter your answer before submitting.")

    passed = check_exercise_submission(topic, student_input)
    date_str = str(date_attempted or date.today().isoformat())
    attempt_id = database.save_exercise_attempt(
        student_id=student.id,
        topic_id=topic.topic_id,
        passed=passed,
        date_attempted=date_str,
        db_path=db_path,
    )
    return {
        "attempt_id": attempt_id,
        "passed": passed,
        "expected_output": topic.exercise.get("expected_output", ""),
    }


def render_exercise_practice_page():
    """Render the Exercise Practice page for scheduled topics."""
    st.title("Exercise Practice")
    st.write(
        "Select a scheduled topic, read the exercise prompt, and submit the "
        "expected output or your answer."
    )

    students = database.load_students()
    if not students:
        st.info("Please create a student profile first on the Profile Setup page.")
        return

    selected_student = st.selectbox(
        "Select Student",
        students,
        format_func=lambda s: f"{s.name} (ID: {s.id})",
    )

    tasks = database.load_study_tasks(selected_student.id)
    if not tasks:
        st.info(
            "No scheduled study tasks found. Generate a Personalized Study Plan first."
        )
        return

    topics = planner.load_topics()
    topic_map = {t.topic_id: t for t in topics}

    selected_task = st.selectbox(
        "Select Scheduled Topic",
        tasks,
        format_func=lambda t: (
            f"{topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id} "
            f"({t.scheduled_date})"
        ),
    )

    topic = topic_map.get(selected_task.topic_id)
    if not topic:
        st.error(f"Topic '{selected_task.topic_id}' was not found in content.json.")
        return

    st.subheader(f"{topic.title} — Exercise")
    st.caption(f"Hobby Theme: **{selected_student.hobby}**")
    st.write(get_exercise_prompt(topic, selected_student.hobby))

    with st.form("exercise_form"):
        student_input = st.text_area(
            "Your Answer / Expected Output",
            placeholder="Enter the expected output for this exercise...",
            height=120,
        )
        submitted = st.form_submit_button("Submit Exercise")

    if submitted:
        try:
            result = submit_exercise_attempt(selected_student, topic, student_input)
            if result["passed"]:
                st.success("Passed! Great job—your attempt has been saved.")
            else:
                st.error(
                    f"Not quite. Expected output: `{result['expected_output']}` "
                    "(attempt saved)."
                )
        except ValueError as err:
            st.warning(str(err))

    attempts = database.get_exercise_attempts(selected_student.id, topic.topic_id)
    if attempts:
        st.divider()
        st.subheader("Recent Attempts")
        for att in attempts[:5]:
            outcome = "Passed" if att["passed"] == 1 else "Failed"
            st.write(f"- {att['date_attempted']}: **{outcome}**")


def compute_progress_summary(student, topics, db_path=database.DB_PATH):
    """Calculate student progress metrics and diagnostic summary using Pandas."""
    tasks = database.get_study_tasks(student.id, db_path=db_path)
    attempts = database.get_exercise_attempts(student.id, db_path=db_path)
    diag_scores = database.get_latest_diagnostic_scores(student.id, db_path=db_path)

    tasks_df = pd.DataFrame(tasks)
    if tasks_df.empty:
        total_tasks = 0
        completed_lessons = 0
        pending_tasks = 0
        missed_by_topic = {}
    else:
        total_tasks = len(tasks_df)
        completed_lessons = int((tasks_df["status"] == "completed").sum())
        pending_tasks = int((tasks_df["status"] == "pending").sum())
        missed_df = tasks_df[tasks_df["status"] == "missed"]
        missed_by_topic = (
            missed_df.groupby("topic_id").size().to_dict()
            if not missed_df.empty
            else {}
        )

    overall_progress_pct = (
        round((completed_lessons / total_tasks) * 100.0, 1) if total_tasks > 0 else 0.0
    )

    attempts_df = pd.DataFrame(attempts)
    if attempts_df.empty:
        total_attempts = 0
        exercise_success_rate = None
    else:
        total_attempts = len(attempts_df)
        exercise_success_rate = round(float(attempts_df["passed"].mean()) * 100.0, 1)

    topic_titles = {t.topic_id: t.title for t in topics}
    diag_rows = [
        {"Topic": topic_titles.get(tid, tid), "Score (%)": score}
        for tid, score in diag_scores.items()
    ]
    diagnostic_df = pd.DataFrame(diag_rows)

    recommendations = []
    if diag_scores:
        rec_input_df = pd.DataFrame(
            [
                {
                    "topic_id": tid,
                    "score": score,
                    "missed_tasks": missed_by_topic.get(tid, 0),
                }
                for tid, score in diag_scores.items()
            ]
        )
        raw_recs = LearningManager(student, topics).get_revision_recommendations(
            rec_input_df
        )
        recommendations = [
            {
                "Topic": topic_titles.get(r["topic_id"], r["topic_id"]),
                "Score (%)": r["latest_score"],
                "Missed Tasks": r["missed_tasks"],
                "Recommendation": r["status"],
            }
            for r in raw_recs
        ]

    return {
        "total_tasks": total_tasks,
        "completed_lessons": completed_lessons,
        "pending_tasks": pending_tasks,
        "overall_progress_pct": overall_progress_pct,
        "total_attempts": total_attempts,
        "exercise_success_rate": exercise_success_rate,
        "diagnostic_df": diagnostic_df,
        "recommendations": recommendations,
    }


def render_progress_dashboard_page():
    """Render the Progress Dashboard using SQLite data and Pandas."""
    st.title("Progress Dashboard")
    st.write("Track your completed lessons, task progress, exercises, and quiz scores.")

    students = database.load_students()
    if not students:
        st.info("Please create a student profile first on the Profile Setup page.")
        return

    selected_student = st.selectbox(
        "Select Student",
        students,
        format_func=lambda s: f"{s.name} (ID: {s.id})",
    )

    topics = planner.load_topics()
    summary = compute_progress_summary(selected_student, topics)

    has_any_activity = (
        summary["total_tasks"] > 0
        or summary["total_attempts"] > 0
        or not summary["diagnostic_df"].empty
    )
    if not has_any_activity:
        st.info(
            "No activity recorded yet for this student. Complete the Diagnostic Quiz, "
            "generate a Personalized Study Plan, or try an Exercise to see your progress."
        )
        return

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Completed Lessons", summary["completed_lessons"])
    col2.metric("Pending Tasks", summary["pending_tasks"])
    col3.metric(
        "Exercise Success",
        (
            f"{summary['exercise_success_rate']}%"
            if summary["exercise_success_rate"] is not None
            else "N/A"
        ),
    )
    col4.metric("Overall Progress", f"{summary['overall_progress_pct']}%")

    st.progress(summary["overall_progress_pct"] / 100.0)

    st.subheader("Diagnostic Scores by Topic")
    if summary["diagnostic_df"].empty:
        st.info("No diagnostic quiz results recorded yet.")
    else:
        st.bar_chart(summary["diagnostic_df"].set_index("Topic")["Score (%)"])
        st.dataframe(summary["diagnostic_df"], width="stretch", hide_index=True)

    if summary["recommendations"]:
        st.subheader("Revision Recommendations")
        st.dataframe(
            pd.DataFrame(summary["recommendations"]),
            width="stretch",
            hide_index=True,
        )


def sync_missed_tasks(tasks, today=None, db_path=database.DB_PATH):
    """Mark overdue pending tasks (scheduled_date < today) as missed in SQLite."""
    today_str = str(today or date.today().isoformat())
    newly_missed = []
    for task in tasks:
        if task.status == "pending" and task.scheduled_date < today_str:
            task.mark_missed()
            database.update_study_task_status(task.id, task.status, db_path=db_path)
            newly_missed.append(task)
    return newly_missed


def reschedule_task_to_future(task, new_date, today=None, db_path=database.DB_PATH):
    """Reschedule a task to a future date and reset its status to pending."""
    today_str = str(today or date.today().isoformat())
    new_date_str = str(new_date)
    if new_date_str <= today_str:
        raise ValueError("Please choose a future date after today.")

    task.scheduled_date = new_date_str
    task.status = "pending"
    return database.reschedule_study_task(task.id, new_date_str, db_path=db_path)


def get_revision_and_missed_data(
    student, topics, today=None, db_path=database.DB_PATH
):
    """Sync missed tasks and build revision recommendations without duplicating logic."""
    tasks = database.load_study_tasks(student.id, db_path=db_path)
    sync_missed_tasks(tasks, today=today, db_path=db_path)

    missed_tasks = [t for t in tasks if t.status == "missed"]
    diag_scores = database.get_latest_diagnostic_scores(student.id, db_path=db_path)

    missed_by_topic = {}
    for task in missed_tasks:
        missed_by_topic[task.topic_id] = missed_by_topic.get(task.topic_id, 0) + 1

    topic_titles = {t.topic_id: t.title for t in topics}
    all_topic_ids = list(dict.fromkeys(list(diag_scores.keys()) + list(missed_by_topic.keys())))

    recommendations = []
    if all_topic_ids:
        rec_df = pd.DataFrame(
            [
                {
                    "topic_id": tid,
                    "score": diag_scores.get(tid, 100.0),
                    "missed_tasks": missed_by_topic.get(tid, 0),
                }
                for tid in all_topic_ids
            ]
        )
        raw_recs = LearningManager(student, topics).get_revision_recommendations(rec_df)
        recommendations = [
            {
                "topic_id": r["topic_id"],
                "Topic": topic_titles.get(r["topic_id"], r["topic_id"]),
                "Score (%)": r["latest_score"],
                "Missed Tasks": r["missed_tasks"],
                "Recommendation": r["status"],
            }
            for r in raw_recs
        ]

    below_70 = [r for r in recommendations if r["Score (%)"] < 70.0]
    return {
        "below_70": below_70,
        "missed_tasks": missed_tasks,
        "recommendations": recommendations,
    }


def render_revision_and_missed_page():
    """Render the Revision & Missed Tasks page."""
    st.title("Revision & Missed Tasks")
    st.write(
        "Review topics scoring below 70%, see revision recommendations, and "
        "complete or reschedule overdue tasks."
    )

    students = database.load_students()
    if not students:
        st.info("Please create a student profile first on the Profile Setup page.")
        return

    selected_student = st.selectbox(
        "Select Student",
        students,
        format_func=lambda s: f"{s.name} (ID: {s.id})",
    )

    topics = planner.load_topics()
    topic_map = {t.topic_id: t for t in topics}
    data = get_revision_and_missed_data(selected_student, topics)

    st.subheader("Topics Below 70%")
    if not data["below_70"]:
        st.info("No topics are currently below 70%.")
    else:
        for item in data["below_70"]:
            st.write(f"- **{item['Topic']}:** {item['Score (%)']}%")

    st.subheader("Revision Recommendations")
    if not data["recommendations"]:
        st.info("No diagnostic scores or missed tasks recorded yet.")
    else:
        rec_df = pd.DataFrame(
            [
                {
                    "Topic": r["Topic"],
                    "Score (%)": r["Score (%)"],
                    "Missed Tasks": r["Missed Tasks"],
                    "Recommendation": r["Recommendation"],
                }
                for r in data["recommendations"]
            ]
        )
        st.dataframe(rec_df, width="stretch", hide_index=True)

    st.subheader("Missed Tasks")
    missed_tasks = data["missed_tasks"]
    if not missed_tasks:
        st.info("No missed tasks found.")
        return

    selected_task = st.selectbox(
        "Select Missed Task",
        missed_tasks,
        format_func=lambda t: (
            f"{topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id} "
            f"(Scheduled: {t.scheduled_date})"
        ),
    )

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Mark Missed Task Completed"):
            complete_study_task(selected_task)
            st.success("Missed task marked as completed!")
            st.rerun()

    with col2:
        tomorrow = date.today() + timedelta(days=1)
        new_date = st.date_input(
            "New Future Date", value=tomorrow, min_value=tomorrow
        )
        if st.button("Reschedule Task"):
            try:
                reschedule_task_to_future(selected_task, new_date)
                st.success(f"Task rescheduled to {new_date}!")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


def main():
    """Configure the Streamlit app and route between pages."""
    st.set_page_config(page_title="MEMENTO", layout="centered")
    database.create_tables()

    page = st.sidebar.radio(
        "Navigation",
        [
            "Profile Setup",
            "Diagnostic Quiz",
            "Personalized Study Plan",
            "Lesson Learning",
            "Exercise Practice",
            "Progress Dashboard",
            "Revision & Missed Tasks",
        ],
    )
    if page == "Profile Setup":
        render_profile_page()
    elif page == "Diagnostic Quiz":
        render_diagnostic_quiz_page()
    elif page == "Personalized Study Plan":
        render_study_plan_page()
    elif page == "Lesson Learning":
        render_lesson_learning_page()
    elif page == "Exercise Practice":
        render_exercise_practice_page()
    elif page == "Progress Dashboard":
        render_progress_dashboard_page()
    else:
        render_revision_and_missed_page()


if __name__ == "__main__":
    main()
