"""Read-only study-planning tools that use the local CSV dataset."""

import csv
from datetime import date, datetime, timedelta
from pathlib import Path

from langchain_core.tools import tool

DATA_FILE = Path(__file__).parent / "data" / "study_tasks.csv"
MAX_CHARS = 600


def clip(text: str, limit: int = MAX_CHARS) -> str:
    """Keep tool results short enough to inspect and pass back to the model."""
    text = str(text)
    return text if len(text) <= limit else text[:limit] + " ...(cut)"


def _read_rows() -> list[dict[str, str]]:
    try:
        with DATA_FILE.open(newline="", encoding="utf-8") as data_file:
            reader = csv.DictReader(data_file)
            required = {
                "subject",
                "task",
                "due_date",
                "estimated_hours",
                "priority",
                "completed",
                "notes",
            }
            if not reader.fieldnames or not required.issubset(reader.fieldnames):
                raise ValueError("The study task CSV is missing required columns.")
            rows = list(reader)
            for line_number, row in enumerate(rows, start=2):
                if any(row.get(column) is None for column in required):
                    raise ValueError(
                        f"Study task CSV line {line_number} is missing a field."
                    )
            return rows
    except FileNotFoundError as error:
        raise ValueError("The study task CSV is missing from the data folder.") from error
    except (OSError, UnicodeError, csv.Error) as error:
        raise ValueError(f"The study task CSV could not be read ({type(error).__name__}).") from error


def _is_complete(row: dict[str, str]) -> bool:
    return row.get("completed", "").strip().lower() in {"true", "yes", "1"}


def _matching_rows(subject: str) -> list[dict[str, str]]:
    rows = [row for row in _read_rows() if not _is_complete(row)]
    normalized_subject = subject.strip().casefold()
    if normalized_subject == "all":
        return rows
    return [row for row in rows if row["subject"].strip().casefold() == normalized_subject]


def _ordered_by_due_date(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    try:
        return sorted(rows, key=lambda row: date.fromisoformat(row["due_date"]))
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("A task has a missing or invalid due date; expected YYYY-MM-DD.") from error


@tool
def upcoming_tasks(days_ahead: int) -> str:
    """List unfinished study tasks due within the next number of days, including today."""
    if isinstance(days_ahead, bool) or not 0 <= days_ahead <= 365:
        return "Choose a number of days from 0 to 365."
    try:
        today = date.today()
        last_day = today + timedelta(days=days_ahead)
        tasks = [
            row
            for row in _ordered_by_due_date(_read_rows())
            if not _is_complete(row)
            and today <= date.fromisoformat(row["due_date"]) <= last_day
        ]
    except ValueError as error:
        return str(error)
    if not tasks:
        return f"No unfinished tasks are due in the next {days_ahead} days."
    lines = [
        f"- {row['subject']}: {row['task']} (due {row['due_date']}, {row['estimated_hours']} h, {row['priority']} priority)"
        for row in tasks[:8]
    ]
    return clip("\n".join(lines))


@tool
def study_load(subject: str, available_days: int) -> str:
    """Calculate daily study time for unfinished tasks in one subject or all subjects."""
    if not subject.strip():
        return "Give a subject name or use 'all'."
    if isinstance(available_days, bool) or not 1 <= available_days <= 60:
        return "Choose between 1 and 60 available days."
    try:
        rows = _matching_rows(subject)
        total_hours = sum(float(row["estimated_hours"]) for row in rows)
    except (ValueError, KeyError) as error:
        return f"Study load could not be calculated: {error}"
    if not rows:
        return f"No unfinished tasks found for '{subject}'."
    hours_per_day = total_hours / available_days
    return (
        f"{subject.strip()}: {len(rows)} unfinished task(s), {total_hours:.1f} estimated hours "
        f"total; plan about {hours_per_day:.2f} hours per day over {available_days} days."
    )


@tool
def draft_study_plan(subject: str, hours_per_day: float, plan_days: int) -> str:
    """Draft a review-only study plan from unfinished tasks for a subject or all subjects."""
    if not subject.strip():
        return "Give a subject name or use 'all'."
    if isinstance(hours_per_day, bool) or not 0 < hours_per_day <= 16:
        return "Choose a daily study time greater than 0 and no more than 16 hours."
    if isinstance(plan_days, bool) or not 1 <= plan_days <= 60:
        return "Choose a plan length from 1 to 60 days."
    try:
        rows = _ordered_by_due_date(_matching_rows(subject))
        total_hours = sum(float(row["estimated_hours"]) for row in rows)
    except (ValueError, KeyError) as error:
        return f"A study plan could not be drafted: {error}"
    if not rows:
        return f"No unfinished tasks found for '{subject}'; no plan was drafted."

    capacity = hours_per_day * plan_days
    task_lines = [
        f"- {row['due_date']}: {row['task']} ({float(row['estimated_hours']):.1f} h)"
        for row in rows[:6]
    ]
    if total_hours > capacity:
        capacity_note = (
            f"The listed work is about {total_hours:.1f} hours, above the "
            f"{capacity:.1f}-hour capacity you gave; consider adjusting the plan."
        )
    else:
        capacity_note = f"The listed work is about {total_hours:.1f} hours within the {capacity:.1f}-hour capacity."
    return clip(
        "Draft for you to review (nothing has been scheduled or sent):\n"
        + "\n".join(task_lines)
        + f"\n{capacity_note}"
    )


TOOLS = [upcoming_tasks, study_load, draft_study_plan]
