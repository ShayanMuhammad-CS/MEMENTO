"""Streamlit multi-skill education-platform UI for MEMENTO."""

import base64
from datetime import date, timedelta
import html
from pathlib import Path
import pandas as pd
import streamlit as st

import database
from models import LearningManager, Student
import planner

NAV_ITEMS = {
    "Getting Started": ":material/explore: Learning Guide",
    "Profile Setup": ":material/person: Profile Setup",
    "Diagnostic Quiz": ":material/quiz: Diagnostic Quiz",
    "Personalized Study Plan": ":material/calendar_month: Study Plan",
    "Lesson Learning": ":material/menu_book: Lesson Learning",
    "Exercise Practice": ":material/code: Exercise Practice",
    "Progress Dashboard": ":material/monitoring: Progress Dashboard",
    "Revision & Missed Tasks": ":material/replay: Revision & Missed",
}


def inject_saas_theme():
    """Apply consistent navy-sidebar education-platform styling."""
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #F8FAFC;
            color: #0F172A;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }
        .block-container {
            max-width: 1100px;
            margin: 0 auto;
            padding: 1.5rem 2rem 2.5rem 2rem;
        }
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0F172A 0%, #1E293B 100%);
            border-right: 1px solid #334155;
            min-width: 230px !important;
            max-width: 245px !important;
        }
        section[data-testid="stSidebar"] > div:first-child {
            padding: 1rem 0.85rem;
        }
        section[data-testid="stSidebar"] * {
            color: #E2E8F0 !important;
        }
        section[data-testid="stSidebar"] h2 {
            color: #FFFFFF !important;
            font-size: 1.2rem !important;
            margin: 0 !important;
        }
        section[data-testid="stSidebar"] hr {
            margin: 0.65rem 0 !important;
            border-color: rgba(148, 163, 184, 0.2) !important;
        }
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] {
            gap: 0.35rem;
            width: 100%;
        }
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label {
            width: 100%;
            display: flex;
            align-items: center;
            background-color: rgba(255, 255, 255, 0.04);
            border: 1px solid rgba(148, 163, 184, 0.14);
            border-radius: 9px;
            padding: 0.5rem 0.75rem;
            margin: 0 !important;
            font-size: 0.88rem;
            cursor: pointer;
            transition: all 0.15s ease-in-out;
        }
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label > div:first-child {
            display: none !important;
        }
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label:hover {
            background-color: rgba(79, 70, 229, 0.25);
            border-color: #6366F1;
        }
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label:has(input:checked) {
            background-color: #4F46E5;
            border-color: #6366F1;
            color: #FFFFFF !important;
            font-weight: 600;
        }
        h1 {
            font-size: 1.8rem !important;
            font-weight: 700 !important;
            margin-top: 0 !important;
            margin-bottom: 0.25rem !important;
            color: #0F172A !important;
        }
        h2, h3 {
            font-weight: 600 !important;
            margin-top: 0.4rem !important;
            margin-bottom: 0.65rem !important;
            color: #0F172A !important;
        }
        .memento-subtitle {
            color: #475569;
            font-size: 0.95rem;
            margin-top: 0;
            margin-bottom: 1.2rem;
        }
        .memento-card {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 1rem 1.15rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
            margin-bottom: 0.85rem;
        }
        .memento-kpi {
            background-color: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 4px solid #4F46E5;
            border-radius: 12px;
            padding: 0.95rem 1.05rem;
            min-height: 112px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
            margin-bottom: 0.85rem;
        }
        .memento-kpi-label {
            font-size: 0.75rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
        }
        .memento-kpi-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.2;
            margin: 0.2rem 0;
        }
        .memento-kpi-sub {
            font-size: 0.78rem;
            color: #64748B;
        }
        .memento-badge {
            display: inline-block;
            padding: 0.2rem 0.6rem;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
            white-space: nowrap;
        }
        .badge-success { background-color: #DCFCE7; color: #166534; }
        .badge-warning { background-color: #FEF3C7; color: #92400E; }
        .badge-danger  { background-color: #FEE2E2; color: #991B1B; }
        .badge-info    { background-color: #E0E7FF; color: #3730A3; }
        .badge-neutral { background-color: #F1F5F9; color: #334155; }
        .stButton > button, .stFormSubmitButton > button {
            background-color: #4F46E5;
            color: #FFFFFF;
            border: none;
            border-radius: 9px;
            font-weight: 600;
            min-height: 2.65rem;
            padding: 0.45rem 1.1rem;
        }
        .stButton > button:hover, .stFormSubmitButton > button:hover {
            background-color: #4338CA;
            color: #FFFFFF;
        }
        @media (max-width: 900px) {
            .block-container {
                padding: 1rem 1rem 2rem 1rem;
            }
            .memento-kpi {
                min-height: auto;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_page_header(icon, title, subtitle):
    """Render a consistent page header with Material icon, title, and description."""
    st.title(f":material/{icon}: {title}")
    st.markdown(
        f'<p class="memento-subtitle">{html.escape(subtitle)}</p>',
        unsafe_allow_html=True,
    )


def _badge_html(text, variant="neutral"):
    """Return an HTML pill badge for status indicators."""
    safe_text = html.escape(str(text))
    return f'<span class="memento-badge badge-{variant}">{safe_text}</span>'


def _render_kpi_card(label, value, subtext="", accent="#4F46E5"):
    """Render a styled SaaS KPI metric card."""
    st.markdown(
        f"""
        <div class="memento-kpi" style="border-top-color: {accent};">
            <div class="memento-kpi-label">{html.escape(str(label))}</div>
            <div class="memento-kpi-value">{html.escape(str(value))}</div>
            <div class="memento-kpi-sub">{html.escape(str(subtext))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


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
    student,
    topics,
    selected_answers,
    date_taken=None,
    journey_id=None,
    db_path=database.DB_PATH,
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
            journey_id=journey_id,
            db_path=db_path,
        )

    return results


def _select_student_and_journey():
    """Render student and learning journey selectors using real SQLite records."""
    students = database.load_students()
    if not students:
        st.info("Please create a student profile first on the Profile Setup page.")
        return None, None

    col_s, col_j = st.columns(2, gap="medium")
    with col_s:
        selected_student = st.selectbox(
            "Active Student",
            students,
            format_func=lambda s: f"{s.name} (ID: {s.id}) — {s.hobby}",
        )

    journeys = database.get_journeys(selected_student.id)
    if not journeys:
        jid = database.create_journey(
            selected_student.id,
            selected_student.goal,
            selected_student.level,
            selected_student.daily_minutes,
        )
        journeys = database.get_journeys(selected_student.id)

    with col_j:
        selected_journey = st.selectbox(
            "Learning Journey",
            journeys,
            format_func=lambda j: (
                f"{j['skill']} ({j['level']} • {j['daily_minutes']} min/day)"
            ),
        )

    effective_student = Student(
        name=selected_student.name,
        goal=selected_journey["skill"],
        hobby=selected_student.hobby,
        level=selected_journey["level"],
        daily_minutes=selected_journey["daily_minutes"],
        student_id=selected_student.id,
    )
    return effective_student, selected_journey


def _go_to_page(page_name):
    """Switch the active sidebar page via session_state callback."""
    st.session_state["nav_page"] = page_name


@st.dialog("Welcome to MEMENTO — Guided Setup")
def show_onboarding_modal():
    """Interactive 3-step popup modal guiding new users through setup."""
    step = st.session_state.get("onboarding_step", 1)
    data = st.session_state.setdefault(
        "onboarding_data",
        {
            "name": "",
            "goal": "Python",
            "level": "Beginner",
            "hobby": "Gaming",
            "daily_minutes": 30,
        },
    )

    st.progress(step / 3.0)
    st.caption(f"Step {step} of 3")

    if step == 1:
        st.write("Let's set up your personalized learning journey.")
        name = st.text_input(
            "Please enter your name",
            value=data["name"],
            placeholder="e.g., Shayan",
        )
        col_next, col_skip = st.columns(2, gap="medium")
        with col_next:
            if st.button("Next →", width="stretch"):
                if not name.strip():
                    st.warning("Please enter your name to continue.")
                else:
                    data["name"] = name.strip()
                    st.session_state["onboarding_step"] = 2
                    st.rerun()
        with col_skip:
            if st.button("Skip for now", width="stretch"):
                st.session_state["show_onboarding_modal"] = False
                st.rerun()

    elif step == 2:
        skills = planner.get_available_skills()
        default_idx = skills.index(data["goal"]) if data["goal"] in skills else 0
        goal = st.selectbox(
            f"Hi {data['name']}! What do you want to learn first?",
            skills,
            index=default_idx,
        )
        level = st.selectbox(
            "What is your current level?",
            ["Beginner", "Intermediate"],
            index=0 if data["level"] == "Beginner" else 1,
        )
        col_back, col_next = st.columns(2, gap="medium")
        with col_back:
            if st.button("← Back", width="stretch"):
                st.session_state["onboarding_step"] = 1
                st.rerun()
        with col_next:
            if st.button("Next →", width="stretch"):
                data["goal"] = goal
                data["level"] = level
                st.session_state["onboarding_step"] = 3
                st.rerun()

    else:
        hobbies = ["Gaming", "Music", "Sports", "Default"]
        hobby_idx = hobbies.index(data["hobby"]) if data["hobby"] in hobbies else 0
        hobby = st.selectbox(
            "Choose a hobby for personalized examples",
            hobbies,
            index=hobby_idx,
        )
        daily_minutes = st.number_input(
            "How many minutes per day can you study?",
            min_value=10,
            max_value=240,
            value=int(data["daily_minutes"]),
            step=5,
        )
        col_back, col_save = st.columns(2, gap="medium")
        with col_back:
            if st.button("← Back", width="stretch"):
                st.session_state["onboarding_step"] = 2
                st.rerun()
        with col_save:
            if st.button("Save & Start Quiz →", width="stretch"):
                student = Student(
                    name=data["name"],
                    goal=data["goal"],
                    hobby=hobby,
                    level=data["level"],
                    daily_minutes=daily_minutes,
                )
                database.save_student_model(student)
                st.session_state["show_onboarding_modal"] = False
                st.session_state["onboarding_step"] = 1
                st.session_state["nav_page"] = "Diagnostic Quiz"
                st.rerun()


def render_learning_guide_page():
    """Render the first-time step-by-step Learning Guide for new students."""
    _render_page_header(
        "explore",
        "Welcome to MEMENTO — Learning Guide",
        "New here? Follow these 7 simple steps in order to start your personalized learning journey.",
    )

    steps = [
        (
            "Step 1",
            "Profile Setup",
            "Create your student profile, choose a skill path (Python, LLMs / AI, C++, Web Design & Development, or Rust), pick your hobby theme, skill level, and daily study minutes.",
            "person",
        ),
        (
            "Step 2",
            "Diagnostic Quiz",
            "Take a short baseline quiz so MEMENTO can see which topics you already know (>= 70%) and which topics need focus (< 70%).",
            "quiz",
        ),
        (
            "Step 3",
            "Personalized Study Plan",
            "Generate your daily study calendar. MEMENTO automatically prioritizes your knowledge gaps without exceeding your daily study-time limit.",
            "calendar_month",
        ),
        (
            "Step 4",
            "Lesson Learning",
            "Open each scheduled topic, read the lesson and learning objective, study the example tailored to your hobby, and mark the lesson completed.",
            "menu_book",
        ),
        (
            "Step 5",
            "Exercise Practice",
            "Test what you learned with a graded topic quiz (with marks). Scores of 70% or higher count as passed.",
            "code",
        ),
        (
            "Step 6",
            "Progress Dashboard",
            "Track your completed lessons, pending tasks, exercise pass rate, diagnostic scores by topic, and compare multiple learning journeys.",
            "monitoring",
        ),
        (
            "Step 7",
            "Revision & Missed Tasks",
            "Review topics scoring below 70%, see revision recommendations, and mark overdue missed tasks completed or reschedule them to a future date.",
            "replay",
        ),
    ]

    cols = st.columns(2, gap="medium")
    for idx, (step_num, title, desc, _icon) in enumerate(steps):
        with cols[idx % 2]:
            st.markdown(
                f"""
                <div class="memento-card">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                        <strong>{html.escape(title)}</strong>
                        {_badge_html(step_num, "info")}
                    </div>
                    <div style="font-size:0.88rem; color:#475569;">
                        {html.escape(desc)}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.divider()
    col_cta1, col_cta2 = st.columns([1.4, 1], gap="medium")
    with col_cta1:
        st.info(
            "**Where to start?** Begin with **Step 1: Profile Setup** to create your profile and first learning journey."
        )
    with col_cta2:
        st.button(
            "Start Step 1: Profile Setup →",
            on_click=_go_to_page,
            args=("Profile Setup",),
            width="stretch",
        )


def render_profile_page():
    """Render student onboarding, multi-journey creation, and student directory."""
    _render_page_header(
        "person",
        "Student Profile & Learning Journeys",
        "Register a student or start new independent journeys across Python, LLMs / AI, C++, Web Design & Development, and Rust.",
    )

    skills = planner.get_available_skills()
    col_form, col_list = st.columns([1.15, 1], gap="large")

    with col_form:
        st.subheader("Create New Student")
        with st.form("student_profile_form"):
            name = st.text_input("Student Name", placeholder="Enter your name")
            goal = st.selectbox("Initial Learning Goal", skills)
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
            submitted = st.form_submit_button("Save Profile", width="stretch")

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
                st.success(
                    f"Profile saved for {student.name} (ID: {student_id}) with {goal} journey!"
                )
            except ValueError as err:
                st.error(str(err))

        students = database.load_students()
        if students:
            st.divider()
            st.subheader("Start Another Learning Journey")
            with st.form("new_journey_form"):
                target_student = st.selectbox(
                    "Select Existing Student",
                    students,
                    format_func=lambda s: f"{s.name} (ID: {s.id})",
                )
                new_skill = st.selectbox("New Skill Path", skills)
                new_level = st.selectbox("Skill Level", ["Beginner", "Intermediate"])
                new_minutes = st.number_input(
                    "Daily Study Minutes for This Journey",
                    min_value=10,
                    max_value=240,
                    value=30,
                    step=5,
                )
                add_journey = st.form_submit_button(
                    "Add Learning Journey", width="stretch"
                )

            if add_journey:
                jid = database.create_journey(
                    target_student.id, new_skill, new_level, new_minutes
                )
                st.success(
                    f"Added {new_skill} journey (ID: {jid}) for {target_student.name}!"
                )

    with col_list:
        st.subheader("Registered Students & Journeys")
        students = database.load_students()
        if not students:
            st.info("No student profiles yet. Create your first profile on the left.")
        else:
            for s in students:
                journeys = database.get_journeys(s.id)
                journey_badges = " ".join(
                    _badge_html(
                        f"{j['skill']} ({j['level']})",
                        "info",
                    )
                    for j in journeys
                )
                st.markdown(
                    f"""
                    <div class="memento-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <strong>{html.escape(s.name)}</strong>
                            {_badge_html(f"ID {s.id} • {s.hobby}", "neutral")}
                        </div>
                        <div style="margin-top:0.55rem; display:flex; flex-wrap:wrap; gap:0.35rem;">
                            {journey_badges}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def _render_diagnostic_summary(topics, results):
    """Display topic-by-topic diagnostic quiz scores and gap status."""
    st.subheader("Diagnostic Summary")
    cols = st.columns(2, gap="medium")
    for idx, topic in enumerate(topics):
        info = results[topic.topic_id]
        badge = (
            _badge_html("Knowledge Gap (< 70%)", "danger")
            if info["is_gap"]
            else _badge_html("Mastered (>= 70%)", "success")
        )
        with cols[idx % 2]:
            st.markdown(
                f"""
                <div class="memento-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <strong>{html.escape(topic.title)}</strong>
                        {badge}
                    </div>
                    <div style="margin-top:0.4rem; font-size:0.9rem; color:#475569;">
                        Score: <strong>{info['score']}%</strong>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_diagnostic_quiz_page():
    """Render the skill-specific diagnostic quiz and save topic-level results."""
    _render_page_header(
        "quiz",
        "Diagnostic Quiz",
        "Assess your baseline skills for the selected learning journey to identify knowledge gaps below 70%.",
    )

    selected_student, journey = _select_student_and_journey()
    if not selected_student:
        return

    skill = journey["skill"]
    journey_id = journey["id"]
    topics = planner.load_topics(skill=skill)
    submitted_key = f"diagnostic_submitted_{selected_student.id}_{journey_id}"
    results_key = f"diagnostic_results_{selected_student.id}_{journey_id}"

    if st.session_state.get(submitted_key):
        st.info(
            f"{skill} diagnostic quiz already submitted for {selected_student.name}."
        )
        _render_diagnostic_summary(topics, st.session_state[results_key])
        if st.button("Retake Diagnostic Quiz"):
            st.session_state.pop(submitted_key, None)
            st.session_state.pop(results_key, None)
            st.rerun()
        return

    with st.form(f"diagnostic_quiz_form_{journey_id}"):
        selected_answers = {}
        for topic in topics:
            st.markdown(f"#### {topic.title}")
            for idx, question in enumerate(topic.quiz_questions):
                key = f"{journey_id}_{topic.topic_id}_{idx}"
                ans_key = f"{topic.topic_id}_{idx}"
                selected_answers[ans_key] = st.radio(
                    question["question"],
                    question["options"],
                    index=None,
                    key=key,
                )
            st.divider()

        submitted = st.form_submit_button("Submit Diagnostic Quiz", width="stretch")

    if submitted:
        missing = count_unanswered(topics, selected_answers)
        if missing > 0:
            st.warning(
                f"Please answer all questions before submitting ({missing} unanswered)."
            )
            return

        results = evaluate_and_save_diagnostic(
            selected_student,
            topics,
            selected_answers,
            journey_id=journey_id,
        )
        st.session_state[submitted_key] = True
        st.session_state[results_key] = results
        st.success(
            f"{skill} diagnostic quiz results saved for {selected_student.name}!"
        )
        _render_diagnostic_summary(topics, results)


def generate_plan_if_missing(
    student,
    start_date=None,
    skill=None,
    journey_id=None,
    db_path=database.DB_PATH,
):
    """Generate and save a personalized study plan only if one does not exist."""
    existing_tasks = database.load_study_tasks(
        student.id, journey_id=journey_id, db_path=db_path
    )
    if existing_tasks:
        return {"created": False, "tasks": existing_tasks, "reason": "exists"}

    scores = database.get_latest_diagnostic_scores(
        student.id, journey_id=journey_id, db_path=db_path
    )
    if not scores:
        return {"created": False, "tasks": [], "reason": "no_diagnostic"}

    diagnostic_answers = {tid: [score / 100.0] for tid, score in scores.items()}
    plan = planner.create_and_save_study_plan(
        student,
        start_date=start_date or date.today().isoformat(),
        diagnostic_answers=diagnostic_answers,
        skill=skill or student.goal,
        journey_id=journey_id,
        db_path=db_path,
    )
    return {
        "created": True,
        "tasks": plan["tasks"],
        "journey_id": plan["journey_id"],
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


def _render_plan_cards(tasks, topics, hobby):
    """Render scheduled tasks, KPI cards, and today's calendar reminders."""
    plan_df = build_plan_dataframe(tasks, topics, hobby)
    completed_count = sum(1 for t in tasks if t.status == "completed")
    pending_count = sum(1 for t in tasks if t.status == "pending")
    today_str = date.today().isoformat()
    due_today = [
        t for t in tasks if t.status == "pending" and t.scheduled_date == today_str
    ]

    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        _render_kpi_card("Scheduled Tasks", len(tasks), "Personalized roadmap", "#4F46E5")
    with c2:
        _render_kpi_card("Completed", completed_count, "Lessons finished", "#10B981")
    with c3:
        _render_kpi_card("Pending", pending_count, "Upcoming sessions", "#F59E0B")
    with c4:
        _render_kpi_card("Hobby Theme", hobby, "Personalized examples", "#0EA5E9")

    if due_today:
        topic_map = {t.topic_id: t.title for t in topics}
        names = ", ".join(topic_map.get(t.topic_id, t.topic_id) for t in due_today)
        st.info(f"Today's Calendar Reminder ({today_str}): {names}")

    st.subheader("Study Calendar")
    st.dataframe(plan_df, width="stretch", hide_index=True)


def render_study_plan_page():
    """Render the Personalized Study Plan and daily schedule table."""
    _render_page_header(
        "calendar_month",
        "Personalized Study Plan",
        "Follow your daily schedule built from diagnostic gaps and your journey's daily study limit.",
    )

    selected_student, journey = _select_student_and_journey()
    if not selected_student:
        return

    skill = journey["skill"]
    journey_id = journey["id"]
    topics = planner.load_topics(skill=skill)
    existing_tasks = database.load_study_tasks(
        selected_student.id, journey_id=journey_id
    )

    if existing_tasks:
        st.info(f"Showing your saved {skill} study plan.")
        _render_plan_cards(existing_tasks, topics, selected_student.hobby)
        return

    diagnostic_scores = database.get_latest_diagnostic_scores(
        selected_student.id, journey_id=journey_id
    )
    if not diagnostic_scores:
        st.info(
            f"Please complete the {skill} Diagnostic Quiz first to generate your personalized study plan."
        )
        return

    start_date = st.date_input("Start Date", value=date.today())
    if st.button("Generate Personalized Study Plan"):
        result = generate_plan_if_missing(
            selected_student,
            start_date=start_date,
            skill=skill,
            journey_id=journey_id,
        )
        if result["created"]:
            if result["tasks"]:
                st.success(
                    f"Created {len(result['tasks'])} {skill} study tasks for {selected_student.name}!"
                )
                _render_plan_cards(result["tasks"], topics, selected_student.hobby)
            else:
                st.success(
                    f"Great job! You mastered all {skill} diagnostic topics—no gap tasks needed."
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
    _render_page_header(
        "menu_book",
        "Lesson Learning",
        "Study your scheduled topic with a clear learning objective and hobby-themed example.",
    )

    selected_student, journey = _select_student_and_journey()
    if not selected_student:
        return

    skill = journey["skill"]
    journey_id = journey["id"]
    tasks = database.load_study_tasks(selected_student.id, journey_id=journey_id)
    if not tasks:
        st.info(
            f"No scheduled {skill} tasks found. Generate a Personalized Study Plan first."
        )
        return

    topics = planner.load_topics(skill=skill)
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
    status_variant = {
        "completed": "success",
        "pending": "info",
        "missed": "danger",
    }.get(selected_task.status, "neutral")

    col_main, col_meta = st.columns([1.6, 1], gap="large")
    with col_main:
        st.subheader(lesson["title"])
        st.markdown(
            f"""
            <div class="memento-card">
                <div style="font-size:0.78rem; font-weight:600; color:#4F46E5; text-transform:uppercase;">
                    Learning Objective
                </div>
                <div style="margin-top:0.35rem; font-size:0.98rem;">
                    {html.escape(lesson['objective'])}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write(lesson["lesson_text"])
        st.markdown(f"**Example ({selected_student.hobby} Theme):**")
        st.code(lesson["example"])

    with col_meta:
        st.markdown(
            f"""
            <div class="memento-card">
                <div style="margin-bottom:0.6rem;"><strong>Session Details</strong></div>
                <div style="font-size:0.9rem; color:#475569; line-height:1.8;">
                    Skill Path: <strong>{html.escape(skill)}</strong><br/>
                    Estimated Time: <strong>{lesson['estimated_minutes']} min</strong><br/>
                    Scheduled Date: <strong>{html.escape(selected_task.scheduled_date)}</strong><br/>
                    Hobby Theme: <strong>{html.escape(selected_student.hobby)}</strong><br/>
                    Status: {_badge_html(selected_task.status.capitalize(), status_variant)}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if selected_task.status == "completed":
            st.success("This lesson is marked as completed.")
        elif st.button("Mark Lesson as Completed", width="stretch"):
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
    expected = (
        str(topic.exercise.get("expected_output", "")).replace("\r\n", "\n").strip()
    )
    if not submitted or not expected:
        return False
    if submitted.lower() == expected.lower():
        return True
    lines = [line.strip().lower() for line in submitted.splitlines() if line.strip()]
    return expected.lower() in lines


def submit_exercise_attempt(
    student,
    topic,
    student_input,
    date_attempted=None,
    journey_id=None,
    db_path=database.DB_PATH,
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
        journey_id=journey_id,
        db_path=db_path,
    )
    return {
        "attempt_id": attempt_id,
        "passed": passed,
        "expected_output": topic.exercise.get("expected_output", ""),
    }


def submit_topic_quiz_with_marks(
    student,
    topic,
    selected_answers,
    date_taken=None,
    journey_id=None,
    db_path=database.DB_PATH,
):
    """Grade a topic's multiple-choice quiz with marks and persist results."""
    questions = topic.quiz_questions
    if not questions:
        raise ValueError("No quiz questions available for this topic.")

    missing = sum(
        1 for idx in range(len(questions)) if selected_answers.get(idx) is None
    )
    if missing > 0:
        raise ValueError(
            f"Please answer all quiz questions before submitting ({missing} unanswered)."
        )

    marks_obtained = 0
    details = []
    for idx, q in enumerate(questions):
        chosen = selected_answers.get(idx)
        is_correct = chosen == q["answer"]
        if is_correct:
            marks_obtained += 1
        details.append(
            {
                "question": q["question"],
                "chosen": chosen,
                "correct_answer": q["answer"],
                "is_correct": is_correct,
            }
        )

    total_marks = len(questions)
    score_pct = round((marks_obtained / total_marks) * 100.0, 1)
    passed = score_pct >= 70.0
    date_str = str(date_taken or date.today().isoformat())

    database.save_quiz_result(
        student_id=student.id,
        topic_id=topic.topic_id,
        quiz_type="topic_quiz",
        score=score_pct,
        date_taken=date_str,
        journey_id=journey_id,
        db_path=db_path,
    )
    attempt_id = database.save_exercise_attempt(
        student_id=student.id,
        topic_id=topic.topic_id,
        passed=passed,
        date_attempted=date_str,
        journey_id=journey_id,
        db_path=db_path,
    )

    return {
        "attempt_id": attempt_id,
        "marks_obtained": marks_obtained,
        "total_marks": total_marks,
        "score_pct": score_pct,
        "passed": passed,
        "details": details,
    }


def render_exercise_practice_page():
    """Render the Exercise Practice page as a graded topic quiz with marks."""
    _render_page_header(
        "code",
        "Exercise Practice",
        "Complete the topic quiz with marks to test your understanding and track your score.",
    )

    selected_student, journey = _select_student_and_journey()
    if not selected_student:
        return

    skill = journey["skill"]
    journey_id = journey["id"]
    tasks = database.load_study_tasks(selected_student.id, journey_id=journey_id)
    if not tasks:
        st.info(
            f"No scheduled {skill} tasks found. Generate a Personalized Study Plan first."
        )
        return

    topics = planner.load_topics(skill=skill)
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

    total_marks = len(topic.quiz_questions)
    col_ex, col_hist = st.columns([1.45, 1], gap="large")
    with col_ex:
        st.subheader(f"{topic.title} — Practice Quiz ({total_marks} Marks)")
        st.markdown(
            f"""
            <div class="memento-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.4rem;">
                    {_badge_html(f"{skill} • {selected_student.hobby} Theme", "info")}
                    {_badge_html(f"Total: {total_marks} Marks (Pass >= 70%)", "neutral")}
                </div>
                <div style="font-size:0.92rem; color:#475569;">
                    <strong>Practice Scenario:</strong> {html.escape(get_exercise_prompt(topic, selected_student.hobby))}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form(f"exercise_quiz_form_{journey_id}_{topic.topic_id}"):
            selected_answers = {}
            for idx, q in enumerate(topic.quiz_questions):
                selected_answers[idx] = st.radio(
                    f"Q{idx + 1} (1 Mark): {q['question']}",
                    q["options"],
                    index=None,
                    key=f"ex_quiz_{journey_id}_{topic.topic_id}_{idx}",
                )
            submitted = st.form_submit_button("Submit Quiz", width="stretch")

        if submitted:
            try:
                result = submit_topic_quiz_with_marks(
                    selected_student,
                    topic,
                    selected_answers,
                    journey_id=journey_id,
                )
                marks_text = (
                    f"Marks: {result['marks_obtained']} / {result['total_marks']} "
                    f"({result['score_pct']}%)"
                )
                if result["passed"]:
                    st.success(f"Passed! {marks_text}")
                else:
                    st.error(f"Needs Review. {marks_text}")

                for idx, item in enumerate(result["details"], start=1):
                    if item["is_correct"]:
                        st.write(f"- **Q{idx}:** Correct (1/1 mark)")
                    else:
                        st.write(
                            f"- **Q{idx}:** Incorrect (0/1 mark) — Correct answer: `{item['correct_answer']}`"
                        )
            except ValueError as err:
                st.warning(str(err))

    with col_hist:
        st.subheader("Recent Attempts")
        attempts = database.get_exercise_attempts(
            selected_student.id, topic.topic_id, journey_id=journey_id
        )
        if not attempts:
            st.info("No attempts recorded for this topic yet.")
        else:
            for att in attempts[:5]:
                outcome = "Passed" if att["passed"] == 1 else "Failed"
                variant = "success" if att["passed"] == 1 else "danger"
                st.markdown(
                    f"""
                    <div class="memento-card" style="padding:0.75rem 1rem;">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span>{html.escape(att['date_attempted'])}</span>
                            {_badge_html(outcome, variant)}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def compute_progress_summary(
    student, topics, today=None, journey_id=None, db_path=database.DB_PATH
):
    """Calculate student progress metrics and diagnostic summary using Pandas."""
    task_models = database.load_study_tasks(
        student.id, journey_id=journey_id, db_path=db_path
    )
    sync_missed_tasks(task_models, today=today, db_path=db_path)

    tasks = database.get_study_tasks(
        student.id, journey_id=journey_id, db_path=db_path
    )
    attempts = database.get_exercise_attempts(
        student.id, journey_id=journey_id, db_path=db_path
    )
    diag_scores = database.get_latest_diagnostic_scores(
        student.id, journey_id=journey_id, db_path=db_path
    )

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


def build_all_journeys_overview(student_id, db_path=database.DB_PATH):
    """Return a Pandas DataFrame summarizing all learning journeys for a student."""
    journeys = database.get_journeys(student_id, db_path=db_path)
    rows = []
    for j in journeys:
        tasks = database.get_study_tasks(
            student_id, journey_id=j["id"], db_path=db_path
        )
        total = len(tasks)
        completed = sum(1 for t in tasks if t["status"] == "completed")
        pct = round((completed / total) * 100.0, 1) if total > 0 else 0.0
        rows.append(
            {
                "Skill": j["skill"],
                "Level": j["level"],
                "Daily Goal (min)": j["daily_minutes"],
                "Completed": completed,
                "Total Tasks": total,
                "Progress (%)": pct,
            }
        )
    return pd.DataFrame(rows)


def render_progress_dashboard_page():
    """Render the Multi-Journey Progress Dashboard using SQLite data and Pandas."""
    _render_page_header(
        "monitoring",
        "Progress Dashboard",
        "Monitor all learning journeys, completed lessons, exercise accuracy, and diagnostic scores.",
    )

    selected_student, journey = _select_student_and_journey()
    if not selected_student:
        return

    overview_df = build_all_journeys_overview(selected_student.id)
    if not overview_df.empty:
        st.subheader("My Learning Journeys")
        st.dataframe(overview_df, width="stretch", hide_index=True)

    skill = journey["skill"]
    journey_id = journey["id"]
    topics = planner.load_topics(skill=skill)
    summary = compute_progress_summary(
        selected_student, topics, journey_id=journey_id
    )

    st.subheader(f"{skill} Journey Details")
    has_any_activity = (
        summary["total_tasks"] > 0
        or summary["total_attempts"] > 0
        or not summary["diagnostic_df"].empty
    )
    if not has_any_activity:
        st.info(
            f"No activity recorded yet for {skill}. Complete the Diagnostic Quiz, "
            "generate a Personalized Study Plan, or try an Exercise to see your progress."
        )
        return

    col1, col2, col3, col4 = st.columns(4, gap="medium")
    with col1:
        col1.metric("Completed Lessons", summary["completed_lessons"])
    with col2:
        col2.metric("Pending Tasks", summary["pending_tasks"])
    with col3:
        col3.metric(
            "Exercise Success",
            (
                f"{summary['exercise_success_rate']}%"
                if summary["exercise_success_rate"] is not None
                else "N/A"
            ),
        )
    with col4:
        col4.metric("Overall Progress", f"{summary['overall_progress_pct']}%")

    st.progress(summary["overall_progress_pct"] / 100.0)

    col_chart, col_table = st.columns([1.2, 1], gap="large")
    with col_chart:
        st.subheader("Diagnostic Scores by Topic")
        if summary["diagnostic_df"].empty:
            st.info("No diagnostic quiz results recorded yet.")
        else:
            st.bar_chart(summary["diagnostic_df"].set_index("Topic")["Score (%)"])
            st.dataframe(summary["diagnostic_df"], width="stretch", hide_index=True)

    with col_table:
        st.subheader("Revision Recommendations")
        if summary["recommendations"]:
            st.dataframe(
                pd.DataFrame(summary["recommendations"]),
                width="stretch",
                hide_index=True,
            )
        else:
            st.info("Complete the diagnostic quiz to view recommendations.")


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
    student, topics, today=None, journey_id=None, db_path=database.DB_PATH
):
    """Sync missed tasks and build revision recommendations without duplicating logic."""
    tasks = database.load_study_tasks(
        student.id, journey_id=journey_id, db_path=db_path
    )
    sync_missed_tasks(tasks, today=today, db_path=db_path)

    missed_tasks = [t for t in tasks if t.status == "missed"]
    diag_scores = database.get_latest_diagnostic_scores(
        student.id, journey_id=journey_id, db_path=db_path
    )

    missed_by_topic = {}
    for task in missed_tasks:
        missed_by_topic[task.topic_id] = missed_by_topic.get(task.topic_id, 0) + 1

    topic_titles = {t.topic_id: t.title for t in topics}
    all_topic_ids = list(
        dict.fromkeys(list(diag_scores.keys()) + list(missed_by_topic.keys()))
    )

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
    _render_page_header(
        "replay",
        "Revision & Missed Tasks",
        "Review topics scoring below 70%, check recommendations, and complete or reschedule missed tasks.",
    )

    selected_student, journey = _select_student_and_journey()
    if not selected_student:
        return

    skill = journey["skill"]
    journey_id = journey["id"]
    topics = planner.load_topics(skill=skill)
    topic_map = {t.topic_id: t for t in topics}
    data = get_revision_and_missed_data(
        selected_student, topics, journey_id=journey_id
    )

    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        _render_kpi_card(
            "Topics Below 70%", len(data["below_70"]), "Need priority review", "#EF4444"
        )
    with c2:
        _render_kpi_card(
            "Missed Tasks", len(data["missed_tasks"]), "Past scheduled date", "#F59E0B"
        )
    with c3:
        _render_kpi_card(
            "Tracked Topics", len(data["recommendations"]), f"{skill} journey", "#4F46E5"
        )

    col_gaps, col_recs = st.columns([1, 1.3], gap="large")
    with col_gaps:
        st.subheader("Topics Below 70%")
        if not data["below_70"]:
            st.info("No topics are currently below 70%.")
        else:
            for item in data["below_70"]:
                st.markdown(
                    f"""
                    <div class="memento-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <strong>{html.escape(item['Topic'])}</strong>
                            {_badge_html(f"{item['Score (%)']}%", "danger")}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with col_recs:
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

    st.divider()
    st.subheader("Missed Tasks")
    missed_tasks = data["missed_tasks"]
    if not missed_tasks:
        st.info("No missed tasks found.")
        return

    col_task, col_date = st.columns([1.3, 1], gap="medium")
    with col_task:
        selected_task = st.selectbox(
            "Select Missed Task",
            missed_tasks,
            format_func=lambda t: (
                f"{topic_map[t.topic_id].title if t.topic_id in topic_map else t.topic_id} "
                f"(Scheduled: {t.scheduled_date})"
            ),
        )
    with col_date:
        tomorrow = date.today() + timedelta(days=1)
        new_date = st.date_input(
            "New Future Date", value=tomorrow, min_value=tomorrow
        )

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        if st.button("Mark Missed Task Completed", width="stretch"):
            complete_study_task(selected_task)
            st.success("Missed task marked as completed!")
            st.rerun()

    with col2:
        if st.button("Reschedule Task", width="stretch"):
            try:
                reschedule_task_to_future(selected_task, new_date)
                st.success(f"Task rescheduled to {new_date}!")
                st.rerun()
            except ValueError as err:
                st.error(str(err))


LOGO_PATH = Path(__file__).resolve().parent / "assets" / "memento_logo.svg"


def _render_sidebar_brand():
    """Render the custom MEMENTO SVG logo and wordmark in the sidebar."""
    logo_html = ""
    if LOGO_PATH.exists():
        b64_logo = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
        logo_html = (
            f'<img src="data:image/svg+xml;base64,{b64_logo}" '
            'width="40" height="40" alt="MEMENTO" '
            'style="display:block; flex-shrink:0;" />'
        )
    brand_html = (
        '<div style="display:flex; align-items:center; gap:12px; padding:4px 2px;">'
        f"{logo_html}"
        '<div style="display:flex; flex-direction:column; justify-content:center;">'
        '<div style="font-size:1.15rem; font-weight:800; letter-spacing:0.04em; color:#FFFFFF; line-height:1.15;">MEMENTO</div>'
        '<div style="font-size:0.72rem; color:#94A3B8; line-height:1.25; white-space:nowrap;">Multi-Skill Platform</div>'
        "</div>"
        "</div>"
    )
    st.sidebar.markdown(brand_html, unsafe_allow_html=True)


def main():
    """Configure the Streamlit app and route between pages."""
    st.set_page_config(
        page_title="MEMENTO — Adaptive Learning",
        page_icon=str(LOGO_PATH) if LOGO_PATH.exists() else ":material/school:",
        layout="wide",
    )
    inject_saas_theme()
    database.create_tables()

    _render_sidebar_brand()
    st.sidebar.divider()

    if "nav_page" not in st.session_state:
        st.session_state["nav_page"] = "Getting Started"
    if "show_onboarding_modal" not in st.session_state:
        st.session_state["show_onboarding_modal"] = len(database.load_students()) == 0

    page = st.sidebar.radio(
        "Navigation",
        list(NAV_ITEMS.keys()),
        format_func=lambda key: NAV_ITEMS[key],
        label_visibility="collapsed",
        key="nav_page",
        on_change=lambda: st.session_state.update({"show_onboarding_modal": False}),
    )
    st.sidebar.divider()
    if st.sidebar.button("Guided Setup Wizard", width="stretch"):
        st.session_state["onboarding_step"] = 1
        st.session_state["show_onboarding_modal"] = True
        st.rerun()

    if st.session_state.get("show_onboarding_modal", False):
        show_onboarding_modal()
    if page == "Getting Started":
        render_learning_guide_page()
    elif page == "Profile Setup":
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
