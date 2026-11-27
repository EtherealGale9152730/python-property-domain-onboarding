from datetime import date

from property_service import InspectionReminder, reminder_is_due


def test_inspection_on_or_before_today_is_due():
    reminder = InspectionReminder("building-17", "tenant@example.com", date(2026, 10, 20))
    assert reminder_is_due(reminder, date(2026, 10, 25)) is True

