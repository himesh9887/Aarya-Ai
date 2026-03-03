import sys
import re
import threading
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QApplication

from engine.app_launcher import AppLauncher
from engine.listener import VoiceListener
from engine.memory_engine import MemoryEngine
from engine.productivity_engine import ProductivityEngine
from engine.system_control import SystemControl
from engine.voice_engine import VoiceEngine
from engine.web_control import WebControl
from ui.main_window import MainWindow


class AssistantController(QObject):
    history = pyqtSignal(str)
    status = pyqtSignal(str)
    notification = pyqtSignal(str, str)

    def __init__(self, base_dir):
        super().__init__()
        self.base_dir = Path(base_dir)
        self.voice = VoiceEngine()
        self.listener = VoiceListener(language="en-US")
        self.memory = MemoryEngine(self.base_dir / "memory.json")
        self.productivity = ProductivityEngine(self.base_dir, self.memory)
        self.apps = AppLauncher()
        self.system = SystemControl(self.base_dir)
        self.web = WebControl()
        self._continuous_listening = False
        self._listener_thread = None
        self._listener_lock = threading.Lock()
        threading.Thread(target=self.apps.refresh_index, daemon=True).start()

    def startup(self):
        greeting = self._time_based_greeting()
        self.status.emit("Online")
        self.notification.emit(self._format_message("AARYA dashboard is online."), "info")
        self._respond(f"{greeting}, Boss. Aarya dashboard is online.")
        for item in self.memory.due_today():
            self._respond(f"Sir ji, reminder for today. {item['text']}")

    def request_listen(self):
        with self._listener_lock:
            if self._continuous_listening and self._listener_thread and self._listener_thread.is_alive():
                self.notification.emit(
                    self._format_message("Sir ji, continuous listening already active."),
                    "info",
                )
                self.status.emit("Listening")
                return

            self._continuous_listening = True
            self._listener_thread = threading.Thread(target=self._listen_loop, daemon=True)
            self._listener_thread.start()
            self.notification.emit(self._format_message("Sir ji, continuous listening start ho gaya hai."), "info")

    def submit_text(self, command):
        self.history.emit(f"You: {command}")
        worker = threading.Thread(target=self.process_command, args=(command,), daemon=True)
        worker.start()

    def _listen_loop(self):
        while self._continuous_listening:
            self.status.emit("Listening")
            command, error = self.listener.listen_once()
            if not self._continuous_listening:
                break

            if error:
                self.status.emit("Error")
                self.notification.emit(self._format_message(error), "error")
                self._respond(f"Sir ji, {error} Please try again.")
                if self._continuous_listening:
                    self.status.emit("Listening")
                continue

            if not command:
                continue

            self.history.emit(f"You: {command}")
            self.process_command(command)

    def process_command(self, command):
        normalized = " ".join(command.lower().split())
        if "arya" in normalized:
            normalized = normalized.replace("arya", "").strip()

        if not normalized:
            self._respond("Sir ji, I am listening.")
            self.status.emit("Listening" if self._continuous_listening else "Online")
            return

        self.status.emit("Processing")
        result = self._route_command(normalized)
        self.status.emit("Speaking")
        self._respond(result)
        self.status.emit("Listening" if self._continuous_listening else "Online")

    def _route_command(self, command):
        if any(
            phrase in command
            for phrase in ["stop listening", "listening off", "stop aarya listening", "go offline"]
        ):
            self._continuous_listening = False
            return "Sir ji, continuous listening band ho gaya hai."

        if any(token in command for token in ["exit", "stop", "bye"]):
            self._continuous_listening = False
            return "Sir ji, standby mode active. Close the window when you want to stop."

        handled, message = self.web.handle(command)
        if handled:
            return message

        productivity_result = self._handle_productivity_command(command)
        if productivity_result:
            return productivity_result

        app_result = self._handle_application_command(command)
        if app_result:
            return app_result

        if self._is_open_app_command(command):
            app_name = self._extract_app_name(command)
            _, message = self.apps.open_application(app_name)
            return message

        system_result = self._handle_system_command(command)
        if system_result:
            return system_result

        memory_result = self._handle_memory_command(command)
        if memory_result:
            return memory_result

        conversation_result = self._handle_conversation(command)
        if conversation_result:
            return conversation_result

        return "Sir ji, command not recognized."

    def _handle_application_command(self, command):
        close_match = re.search(r"(?:close|band karo|stop)\s+(.+)", command)
        if close_match and "listening" not in command:
            app_name = close_match.group(1).strip()
            _, message = self.apps.close_application(app_name)
            return message
        return ""

    def _handle_system_command(self, command):
        volume_percent = self.system.extract_volume_percent(command)
        if volume_percent is not None:
            return self.system.set_volume_percent(volume_percent)
        if "volume up" in command:
            return self.system.volume_up()
        if "volume down" in command:
            return self.system.volume_down()
        if "mute" in command:
            return self.system.mute_toggle()
        if "screenshot" in command:
            return self.system.take_screenshot()
        if ("lock" in command and "system" in command) or "lock screen" in command:
            return self.system.lock_system()
        if "shutdown" in command:
            return self.system.shutdown()
        if "restart" in command:
            return self.system.restart()
        if "sleep" in command:
            return self.system.sleep_mode()
        if "battery" in command:
            return self.system.battery_status()
        if "wifi" in command:
            return self.system.wifi_status()
        if "date" in command or "time" in command:
            return self.system.date_time_status()
        if "task manager" in command:
            return self.system.open_task_manager()
        if "settings" in command:
            return self.system.open_settings()
        if "switch window" in command or "next window" in command:
            return self.system.switch_window()
        if "minimize window" in command or "window minimize" in command:
            return self.system.minimize_current_window()
        if "maximize window" in command or "window maximize" in command:
            return self.system.maximize_current_window()
        if "open desktop" in command:
            return self.system.open_known_folder("desktop")
        if "open downloads" in command:
            return self.system.open_known_folder("downloads")
        if "open documents" in command:
            return self.system.open_known_folder("documents")
        return ""

    def _handle_productivity_command(self, command):
        if command.startswith("add task "):
            return self.productivity.add_task(command.replace("add task ", "", 1).strip())
        if command.startswith("create task "):
            return self.productivity.add_task(command.replace("create task ", "", 1).strip())
        if "show tasks" in command or "my tasks" in command:
            return self.productivity.show_tasks()

        task_done_match = re.search(r"(?:complete|finish|done)\s+task\s+(\d+)", command)
        if task_done_match:
            return self.productivity.complete_task(int(task_done_match.group(1)))

        create_folder = re.search(r"create (?:a )?(?:new )?folder(?: named)? (.+)", command)
        if create_folder:
            return self.productivity.create_folder(create_folder.group(1))

        create_file = re.search(r"create (?:a )?(?:new )?file(?: named)? (.+)", command)
        if create_file:
            return self.productivity.create_file(create_file.group(1))

        delete_file = re.search(r"delete file (.+)", command)
        if delete_file:
            return self.productivity.delete_file(delete_file.group(1))

        rename_item = re.search(r"rename (?:file|folder|item)?\s*(.+)\s+to\s+(.+)", command)
        if rename_item:
            return self.productivity.rename_item(rename_item.group(1), rename_item.group(2))

        search_files = re.search(r"(?:search files?|find file)\s+(.+)", command)
        if search_files:
            return self.productivity.search_files(search_files.group(1))

        return ""

    def _handle_memory_command(self, command):
        if command.startswith("my name is "):
            name = command.replace("my name is ", "", 1).strip().title()
            if name:
                self.memory.set_user_name(name)
                return f"Sir ji, maine aapka naam {name} save kar diya hai."

        if "what is my name" in command or "mera naam kya hai" in command:
            return f"Sir ji, aapka naam {self.memory.user_name()} hai."

        if command.startswith("save note "):
            note = command.replace("save note ", "", 1).strip()
            if note:
                self.memory.save_note(note)
                return "Sir ji, note save ho gaya hai."
        if "show notes" in command:
            notes = self.memory.data.get("notes", [])
            if not notes:
                return "Boss, abhi koi note save nahi hai."
            preview = " | ".join(note["text"] for note in notes[-3:])
            return f"Boss, recent notes: {preview}"

        if command.startswith("remember "):
            reminder = command.replace("remember ", "", 1).strip()
            if reminder:
                item = self.memory.save_reminder(reminder)
                if item.get("due_date"):
                    return f"Sir ji, reminder save ho gaya hai for {item['due_date']}."
                return "Sir ji, reminder save ho gaya hai."
        return ""

    def _handle_conversation(self, command):
        if "good morning" in command:
            return "Good morning, Sir ji. Aaj ka focus clear rakhiye."
        if "good night" in command:
            return "Good night, Sir ji. Kal phir strong start karenge."
        if "how are you" in command:
            return "Sir ji, I am fully operational."
        if "motivate me" in command:
            return "Sir ji, consistent kaam hi real edge deta hai. Aaj ka target complete kijiye."
        if "coding help" in command or "help me code" in command:
            return "Boss, coding ke liye apna topic bolo. Main concept, logic ya snippet me help karunga."
        if "study help" in command or "help me study" in command:
            return "Boss, topic batao. Main quick revision style me help karunga."
        if "hello" in command or "hi" in command:
            return "Boss, main ready hoon. Command bolo."
        if "i am sad" in command or "mood is low" in command:
            return "Sir ji, short break lijiye aur phir ek small win se start kijiye."
        if "morning briefing" in command:
            reminders = self.memory.due_today()
            if reminders:
                tasks = " ".join(item["text"] for item in reminders[:3])
                return f"Sir ji, aaj ke reminders: {tasks}"
            return "Sir ji, aaj ke liye koi due reminder nahi hai."
        return ""

    def _is_open_app_command(self, command):
        verbs = [
            "open",
            "launch",
            "start",
            "run",
            "khol",
            "kholo",
            "khol do",
            "open karo",
            "open karna",
        ]
        return any(verb in command for verb in verbs)

    def _extract_app_name(self, command):
        fillers = [
            "please",
            "sir ji",
            "open",
            "launch",
            "start",
            "run",
            "khol do",
            "kholo",
            "khol",
            "open karo",
            "open karna",
        ]
        extracted = f" {command} "
        for filler in fillers:
            extracted = extracted.replace(f" {filler} ", " ")
        return " ".join(extracted.split())

    def _time_based_greeting(self):
        hour = datetime.now().hour
        if hour < 12:
            return "Good morning"
        if hour < 18:
            return "Good afternoon"
        return "Good evening"

    def _respond(self, message):
        formatted = self._format_message(message)
        self.history.emit(f"AARYA: {formatted}")
        self.voice.speak(formatted)

    def _format_message(self, message):
        text = str(message)
        replacements = {
            "Sir ji": "Boss",
            "sir ji": "Boss",
        }
        for source, target in replacements.items():
            text = text.replace(source, target)
        return text


def main():
    app = QApplication(sys.argv)
    base_dir = Path(__file__).resolve().parent
    window = MainWindow()
    window.load_theme()
    window.keep_dashboard_on_top(True)

    controller = AssistantController(base_dir)
    window.command_submitted.connect(controller.submit_text)
    window.listen_requested.connect(controller.request_listen)
    controller.history.connect(window.add_history)
    controller.status.connect(window.set_status)
    controller.notification.connect(window.show_notification)

    window.show()
    controller.startup()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
