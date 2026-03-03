import json
from datetime import datetime, timedelta
from pathlib import Path


class MemoryEngine:
    def __init__(self, file_path):
        self.file_path = Path(file_path)
        self.data = self._load()

    def _load(self):
        if not self.file_path.exists():
            data = self._default_data()
            self._save(data)
            return data

        try:
            with self.file_path.open("r", encoding="utf-8") as handle:
                raw = json.load(handle)
        except (OSError, json.JSONDecodeError):
            raw = {}

        data = self._default_data()
        if isinstance(raw, dict):
            data.update(raw)
        self._save(data)
        return data

    def _save(self, payload=None):
        data = payload if payload is not None else self.data
        with self.file_path.open("w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)

    def _default_data(self):
        return {
            "user_name": "Boss",
            "notes": [],
            "reminders": [],
            "tasks": [],
            "context": {},
        }

    def user_name(self):
        return self.data.get("user_name", "Boss")

    def set_user_name(self, name):
        self.data["user_name"] = name.strip()
        self._save()

    def save_note(self, text):
        item = {
            "text": text.strip(),
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        self.data["notes"].append(item)
        self._save()
        return item

    def save_reminder(self, text):
        due_date = None
        lower = text.lower()
        if "tomorrow" in lower:
            due_date = (datetime.now().date() + timedelta(days=1)).isoformat()
        elif "today" in lower:
            due_date = datetime.now().date().isoformat()

        item = {
            "text": text.strip(),
            "due_date": due_date,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "done": False,
        }
        self.data["reminders"].append(item)
        self._save()
        return item

    def due_today(self):
        today = datetime.now().date().isoformat()
        return [
            item
            for item in self.data.get("reminders", [])
            if not item.get("done") and item.get("due_date") == today
        ]

    def add_task(self, text):
        item = {
            "text": text.strip(),
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "done": False,
        }
        self.data.setdefault("tasks", []).append(item)
        self._save()
        return item

    def list_tasks(self, include_done=False):
        tasks = self.data.get("tasks", [])
        if include_done:
            return list(tasks)
        return [task for task in tasks if not task.get("done")]

    def complete_task(self, task_index):
        tasks = self.data.get("tasks", [])
        if task_index < 0 or task_index >= len(tasks):
            return None
        tasks[task_index]["done"] = True
        tasks[task_index]["completed_at"] = datetime.now().isoformat(timespec="seconds")
        self._save()
        return tasks[task_index]

    def save_context(self, key, value):
        self.data.setdefault("context", {})[key] = value
        self._save()
