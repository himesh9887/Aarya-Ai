import json
from datetime import datetime, timedelta
from pathlib import Path


class MemoryStore:
    def __init__(self, file_path):
        self.file_path = Path(file_path)
        self.data = self._load()

    def _default_data(self):
        return {
            "user_name": "Himesh Rajput",
            "notes": [],
            "reminders": [],
        }

    def _load(self):
        if not self.file_path.exists():
            data = self._default_data()
            self._save(data)
            return data

        try:
            with self.file_path.open("r", encoding="utf-8") as file:
                raw = json.load(file)
        except (json.JSONDecodeError, OSError):
            raw = {}

        data = self._default_data()
        if isinstance(raw, dict):
            if raw.get("name") and not raw.get("user_name"):
                raw["user_name"] = raw["name"]
            data.update(raw)

        data["notes"] = list(data.get("notes", []))
        data["reminders"] = list(data.get("reminders", []))
        self._save(data)
        return data

    def _save(self, data=None):
        payload = data if data is not None else self.data
        with self.file_path.open("w", encoding="utf-8") as file:
            json.dump(payload, file, indent=2)

    def set_user_name(self, name):
        self.data["user_name"] = name.strip()
        self._save()

    def get_user_name(self):
        return self.data.get("user_name", "Sir ji")

    def add_note(self, note):
        item = {
            "text": note.strip(),
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        self.data["notes"].append(item)
        self._save()
        return item

    def add_reminder(self, text, due_hint=None):
        due_date = self._parse_due_date(due_hint)
        item = {
            "text": text.strip(),
            "due_date": due_date,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "done": False,
        }
        self.data["reminders"].append(item)
        self._save()
        return item

    def _parse_due_date(self, due_hint):
        if not due_hint:
            return None

        normalized = due_hint.lower().strip()
        today = datetime.now().date()

        if "tomorrow" in normalized:
            return (today + timedelta(days=1)).isoformat()
        if "today" in normalized:
            return today.isoformat()

        try:
            parsed = datetime.strptime(normalized, "%Y-%m-%d")
            return parsed.date().isoformat()
        except ValueError:
            return None

    def due_reminders(self):
        today = datetime.now().date().isoformat()
        items = []
        for reminder in self.data.get("reminders", []):
            if reminder.get("done"):
                continue
            if reminder.get("due_date") == today:
                items.append(reminder)
        return items
