"""Manages saving and loading medicine schedules to a local JSON file."""

import json
from pathlib import Path

from models import Medicine


class ScheduleManager:
    """Stores a private list of Medicine objects and persists them to schedules.json."""

    def __init__(self, filepath: str = "schedules.json") -> None:
        # Path to the JSON storage file
        self._filepath = Path(filepath)
        # Private list holding Medicine objects in memory
        self._medicines: list[Medicine] = []
        # Load existing schedules on startup (if file exists)
        self.load()

    def load(self) -> None:
        """Load medicines from the JSON file, or start empty if the file is missing."""
        if not self._filepath.exists():
            self._medicines = []
            return

        with self._filepath.open("r", encoding="utf-8") as file:
            raw_data = json.load(file)

        # Convert each dictionary back into a validated Medicine object
        self._medicines = [Medicine.model_validate(item) for item in raw_data]

    def save(self) -> None:
        """Save the current list of Medicine objects to the JSON file."""
        data = [med.model_dump() for med in self._medicines]
        with self._filepath.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2, ensure_ascii=False)

    def add(self, medicine: Medicine) -> None:
        """Add a Medicine to the schedule and save to disk."""
        self._medicines.append(medicine)
        self.save()

    def list_all(self) -> list[Medicine]:
        """Return a copy of all saved Medicine objects."""
        return list(self._medicines)

    def delete(self, index: int) -> Medicine:
        """Delete a Medicine by its list index, save, and return the removed item."""
        if index < 0 or index >= len(self._medicines):
            raise IndexError(f"Invalid medicine index: {index}")

        removed = self._medicines.pop(index)
        self.save()
        return removed
