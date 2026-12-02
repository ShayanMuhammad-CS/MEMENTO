"""Streamlit interface for MEMENTO student onboarding and diagnostic quiz."""

from datetime import date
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


def main():
    """Configure the Streamlit app and route between pages."""
    st.set_page_config(page_title="MEMENTO", layout="centered")
    database.create_tables()

    page = st.sidebar.radio("Navigation", ["Profile Setup", "Diagnostic Quiz"])
    if page == "Profile Setup":
        render_profile_page()
    else:
        render_diagnostic_quiz_page()


if __name__ == "__main__":
    main()
