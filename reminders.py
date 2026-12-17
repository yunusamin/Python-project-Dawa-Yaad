"""Generator for finding medicine doses due at the current minute."""

from datetime import datetime
from typing import Iterator

from models import Medicine


def upcoming_reminders(
    medicines: list[Medicine],
    now: datetime,
    already_fired: set[tuple[str, str]],
) -> Iterator[tuple[Medicine, str]]:
    """
    Yield (medicine, time_string) for each dose due at `now`'s minute
    that has not already been recorded in `already_fired`.

    `already_fired` should contain (medicine.name, time_string) tuples.
    """
    # Format the current time as "HH:MM" to match Medicine.times
    current_minute = now.strftime("%H:%M")

    for medicine in medicines:
        for time_string in medicine.times:
            reminder_key = (medicine.name, time_string)
            if time_string == current_minute and reminder_key not in already_fired:
                yield (medicine, time_string)


if __name__ == "__main__":
    sample_meds = [
        Medicine(name="Panadol", dose="1 tablet", times_per_day=2, times=["08:00", "20:00"]),
        Medicine(name="Glucophage", dose="500mg", times_per_day=1, times=["08:00"]),
    ]

    # Simulate 08:00 AM with Panadol already fired
    test_now = datetime(2026, 12, 18, 8, 0)
    fired = {("Panadol", "08:00")}

    due = list(upcoming_reminders(sample_meds, test_now, fired))
    print("Due reminders:", [(med.name, t) for med, t in due])
    assert len(due) == 1 and due[0][0].name == "Glucophage"
    print("reminders.py test passed!")
