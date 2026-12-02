# MEMENTO — Adaptive Personalized Learning Journey System

MEMENTO is a beginner-friendly university semester project that helps students learn **Python** through a personalized study roadmap, daily schedule, hobby-themed examples, practice exercises, progress tracking, and rule-based revision recommendations.

---

## Features

1. **Profile Setup:** Save student name, learning goal (`Python`), hobby/interest (`Gaming`, `Music`, `Sports`, or `Default`), skill level, and daily study time limit.
2. **Diagnostic Quiz:** Evaluate baseline Python knowledge across 8 topics (`variables`, `data_types`, `operators`, `conditions`, `loops`, `functions`, `lists`, `dictionaries`) using a 70% mastery threshold, with unanswered-question checks and duplicate-submission protection.
3. **Personalized Study Plan:** Generate and save a daily study calendar prioritizing diagnostic knowledge gaps while respecting the student's daily study-time limit.
4. **Lesson Learning:** Read topic lessons with fixed learning objectives, estimated durations, and hobby-themed code examples (`Topic.get_example()`), and mark lessons completed.
5. **Exercise Practice:** Practice topic exercises with hobby-themed prompts, safe rule-based output checking (no arbitrary code execution), and SQLite attempt history.
6. **Progress Dashboard:** View completed lessons, pending tasks, exercise success rate, diagnostic scores by topic, and overall progress powered by Pandas.
7. **Revision & Missed Tasks:** Automatically flag overdue pending tasks as missed, review topics below 70% alongside revision recommendations, and mark missed tasks completed or reschedule them to a future date.

---

## Technology Stack

- **Language:** Python 3.x (Object-Oriented Programming)
- **Web Interface:** Streamlit
- **Database:** SQLite (`sqlite3`, local `memento.db`)
- **Data & Calculations:** Pandas, NumPy
- **Testing:** Python `unittest` & Streamlit `AppTest`

---

## Project Structure

```text
memento/
├── .gitignore          # Excludes __pycache__, venv/, and *.db files
├── README.md           # Project overview and setup guide
├── app.py              # Streamlit multi-page application
├── content.json        # Python curriculum, hobby examples, exercises & quizzes
├── database.py         # SQLite schema, CRUD helpers, and constraints
├── models.py           # Core OOP classes (Student, Topic, StudyTask, LearningManager)
├── planner.py          # Topic loader and study calendar generator
├── requirements.txt    # streamlit, pandas, numpy
└── test_memento.py     # Unit and end-to-end integration tests
```

---

## Installation & Setup

1. **Clone the repository and switch to `develop`:**
   ```powershell
   git clone https://github.com/ShayanMuhammad-CS/MEMENTO.git
   cd MEMENTO
   git checkout develop
   ```

2. **Create and activate a virtual environment:**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Initialize the SQLite database (optional — `app.py` also runs this automatically on startup):**
   ```powershell
   python -c "import database; database.create_tables()"
   ```

---

## Running the Application

Start the Streamlit web app from the project root:

```powershell
streamlit run app.py
```

---

## Running Tests

Run the full `unittest` suite (uses temporary SQLite databases so your local `memento.db` is untouched):

```powershell
python -m unittest test_memento.py -v
```
