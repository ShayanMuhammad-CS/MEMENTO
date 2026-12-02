---
trigger: always_on
---

# RUN_MEMENTO

Whenever the user says `run` (case-insensitive, as a standalone command or request to run the app):

1. **Check for an already-running Streamlit instance:**
   - Check running background tasks (`manage_task` `list`) or port `8501` to see if MEMENTO's Streamlit server is already running.
2. **Start only if not running:**
   - If the server is **not** running, start it from the project root (`b:\memento`) in the background (`IsDaemon: true`, `WaitMsBeforeAsync: 500`) using:
     ```powershell
     streamlit run app.py --server.headless true
     ```
   - Wait briefly or capture the local URL printed by Streamlit (default: `http://localhost:8501`).
3. **Open in the browser:**
   - Use the `browser` subagent (`invoke_subagent`) to open the local Streamlit URL (e.g., `http://localhost:8501`) in the browser.
   - If the server was already running, open the existing local URL directly without starting a duplicate Streamlit process.
