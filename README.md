# Study Plan Helper

A small tool-calling agent for organizing a fictional study-task list. It can look up
upcoming work, estimate study time, and draft a plan for a student to review. It never
sends messages, edits a calendar, or changes the CSV.

## Run locally

1. Use Python 3.11 or newer.
2. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

   On macOS or Linux, activate it with `source .venv/bin/activate`.
3. Install dependencies and start Streamlit:

   ```powershell
   pip install -r requirements.txt
   streamlit run app.py
   ```
4. Paste your own Gemini API key into the sidebar. The app does not include or save a
   project-owned key.

## Data and tools

`data/study_tasks.csv` contains invented sample tasks, not real student records. Dates
and estimates are examples; check them before relying on any draft.

The three custom tools in `tools.py` have distinct jobs:

- `upcoming_tasks(days_ahead)` reads unfinished tasks due within a date range.
- `study_load(subject, available_days)` computes total and per-day study time.
- `draft_study_plan(subject, hours_per_day, plan_days)` returns text for the user to
  review; it does not schedule or send anything.

Tool results are clipped, and the system prompt treats text from the CSV as untrusted
data rather than instructions. This is a small educational demo, not a guarantee that
an LLM will resist every malicious input; review results and test the hostile-data case.

## Graph

```mermaid
graph TD
    START --> agent
    agent -->|tool call| tools
    tools --> agent
    agent -->|final answer| END
```

The LangGraph agent node can request tools; the ToolNode runs them and returns results
to the agent. A final answer ends the loop. `STEP_LIMIT` in `agent_core.py` is 12, and
the app shows a warning if the limit stops a run. Recent chat history is held only in
the current Streamlit session.

## Tests

Run the local tool checks with:

```powershell
python -m unittest -v
```

See [tests.md](tests.md) for the eight interactive agent scenarios and their current
test status. Model-dependent scenarios require a Gemini key and must be run manually.

## Builder reflection

Answer these in your own words before submitting the project:

1. Which job does the agent do, and why is more than one tool useful?
2. What safety boundary is enforced by the tools, and what safety risk remains?
3. What did your hostile-data and step-limit tests show, and what did you change?
