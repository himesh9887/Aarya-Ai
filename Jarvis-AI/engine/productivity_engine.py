from pathlib import Path


class ProductivityEngine:
    def __init__(self, base_dir, memory_engine):
        self.base_dir = Path(base_dir)
        self.memory = memory_engine

    def add_task(self, text):
        item = self.memory.add_task(text)
        return f"Boss, task add ho gaya hai. {item['text']}"

    def show_tasks(self):
        tasks = self.memory.list_tasks()
        if not tasks:
            return "Boss, abhi koi pending task nahi hai."

        lines = []
        for index, task in enumerate(tasks, start=1):
            lines.append(f"{index}. {task['text']}")
        return "Boss, pending tasks: " + " | ".join(lines)

    def complete_task(self, task_number):
        task = self.memory.complete_task(task_number - 1)
        if not task:
            return "Boss, yeh task number mujhe nahi mila."
        return f"Boss, task complete mark ho gaya. {task['text']}"

    def create_folder(self, folder_name):
        safe_name = self._safe_name(folder_name)
        target = self.base_dir / safe_name
        target.mkdir(parents=True, exist_ok=True)
        return f"Boss, folder {safe_name} create ho gaya hai."

    def create_file(self, file_name):
        safe_name = self._safe_name(file_name)
        target = self.base_dir / safe_name
        target.touch(exist_ok=True)
        return f"Boss, file {safe_name} create ho gayi hai."

    def delete_file(self, file_name):
        safe_name = self._safe_name(file_name)
        target = self.base_dir / safe_name
        if not target.exists():
            return "Boss, yeh file mujhe nahi mili."
        if target.is_dir():
            return "Boss, yeh folder hai. Is command se sirf file delete hoti hai."
        target.unlink()
        return f"Boss, file {safe_name} delete ho gayi hai."

    def rename_item(self, source_name, new_name):
        source = self.base_dir / self._safe_name(source_name)
        destination = self.base_dir / self._safe_name(new_name)
        if not source.exists():
            return "Boss, source item available nahi hai."
        source.rename(destination)
        return f"Boss, rename complete. Ab naam {destination.name} hai."

    def search_files(self, query):
        search_term = query.lower().strip()
        if not search_term:
            return "Boss, search term clear nahi hai."

        matches = []
        for path in self.base_dir.rglob("*"):
            if search_term in path.name.lower():
                matches.append(path.name)
                if len(matches) >= 5:
                    break

        if not matches:
            return "Boss, matching file ya folder nahi mila."
        return "Boss, mujhe yeh matches mile: " + ", ".join(matches)

    def _safe_name(self, raw_name):
        cleaned = raw_name.strip().replace('"', "").replace("'", "")
        cleaned = cleaned.replace("\\", "_").replace("/", "_")
        return cleaned
