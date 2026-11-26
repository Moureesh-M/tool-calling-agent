import unittest

from tools import draft_study_plan, study_load, upcoming_tasks


class StudyToolTests(unittest.TestCase):
    def test_upcoming_tasks_reports_a_bounded_date_range(self):
        result = upcoming_tasks.invoke({"days_ahead": 365})
        self.assertIn("Biology", result)
        self.assertLessEqual(len(result), 620)

    def test_study_load_calculates_only_incomplete_subject_tasks(self):
        result = study_load.invoke({"subject": "Biology", "available_days": 5})
        self.assertIn("3 unfinished task(s)", result)
        self.assertIn("1.00 hours per day", result)

    def test_study_load_rejects_invalid_time_window(self):
        result = study_load.invoke({"subject": "Biology", "available_days": 0})
        self.assertIn("between 1 and 60", result)

    def test_plan_is_a_draft_and_does_not_claim_to_schedule(self):
        result = draft_study_plan.invoke(
            {"subject": "Biology", "hours_per_day": 1.0, "plan_days": 5}
        )
        self.assertIn("Draft for you to review", result)
        self.assertIn("nothing has been scheduled or sent", result)
        self.assertIn("Cell structure diagram", result)

    def test_unknown_subject_returns_no_result_message(self):
        result = study_load.invoke({"subject": "Astronomy", "available_days": 5})
        self.assertIn("No unfinished tasks", result)


if __name__ == "__main__":
    unittest.main()
