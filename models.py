"""Data models for the Medicine Reminder app."""

import re
from typing import Optional
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


class Medicine(BaseModel):
    """Represents a single medicine schedule for a patient."""

    # Name of the medicine (e.g., "Panadol", "Glucophage")
    name: str = Field(..., min_length=1, description="Medicine name")

    # Dose per intake (e.g., "500mg", "1 tablet")
    dose: str = Field(..., min_length=1, description="Dosage amount")

    # How many times a day the medicine should be taken (1 to 6)
    times_per_day: int = Field(..., ge=1, le=6, description="Doses per day (1-6)")

    # List of scheduled times in 24-hour "HH:MM" format (e.g., ["08:00", "20:00"])
    times: list[str] = Field(..., description="List of HH:MM 24-hour time strings")

    # Optional extra instructions (e.g., "Take after breakfast")
    instructions: Optional[str] = Field(default=None, description="Optional intake notes")

    @field_validator("times")
    @classmethod
    def validate_time_format(cls, time_list: list[str]) -> list[str]:
        """Ensure every time in the list is a valid 24-hour HH:MM string."""
        pattern = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
        for t in time_list:
            if not pattern.match(t):
                raise ValueError(
                    f"Invalid time '{t}'. Use 24-hour 'HH:MM' format (e.g., '08:00' or '21:30')."
                )
        return time_list

    @model_validator(mode="after")
    def check_times_count(self) -> "Medicine":
        """Ensure the number of scheduled times matches times_per_day."""
        if len(self.times) != self.times_per_day:
            raise ValueError(
                f"Expected {self.times_per_day} time(s), but got {len(self.times)}."
            )
        return self


# Short test to verify valid and invalid Medicine examples
if __name__ == "__main__":
    print("--- Testing valid Medicine ---")
    valid_med = Medicine(
        name="Panadol",
        dose="1 tablet",
        times_per_day=2,
        times=["08:00", "20:00"],
        instructions="Take after meals",
    )
    print("Valid:", valid_med)

    print("\n--- Testing invalid Medicine ---")
    try:
        invalid_med = Medicine(
            name="Glucophage",
            dose="500mg",
            times_per_day=2,
            times=["25:00"],  # Invalid hour and count mismatch
        )
    except ValidationError as err:
        print("Caught expected validation error:\n", err)
