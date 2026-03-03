import os
import re
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus


class CommandProcessor:
    def __init__(self, voice, memory_store, system_controller, base_dir):
        self.voice = voice
        self.memory = memory_store
        self.system = system_controller
        self.base_dir = Path(base_dir)

    def startup_greeting(self):
        hour = datetime.now().hour
        if hour < 12:
            greeting = "Good morning"
        elif hour < 18:
            greeting = "Good afternoon"
        else:
            greeting = "Good evening"

        self.voice.speak(f"{greeting}, Sir ji. Aarya is online and ready.")
        due = self.memory.due_reminders()
        for reminder in due:
            self.voice.speak(f"Sir ji, reminder for today. {reminder['text']}")

    def process(self, command):
        normalized = self._normalize(command)
        if not normalized:
            self.voice.speak("Sir ji, please repeat the command.")
            return True

        if "arya" in normalized:
            normalized = normalized.replace("arya", "").strip()

        if not normalized:
            self.voice.speak("Sir ji, I am listening.")
            return True

        handlers = [
            self._handle_exit,
            self._handle_name,
            self._handle_memory,
            self._handle_web,
            self._handle_file_system,
            self._handle_system,
            self._handle_conversation,
        ]

        for handler in handlers:
            handled, should_continue = handler(normalized)
            if handled:
                return should_continue

        self.voice.speak("Sir ji, command not recognized.")
        return True

    def _normalize(self, command):
        return " ".join(command.lower().split())

    def _handle_exit(self, command):
        if any(phrase in command for phrase in ["stop", "shutdown aarya", "exit", "bye"]):
            self.voice.speak("Sir ji, Aarya shutting down. Goodbye.")
            return True, False
        return False, True

    def _handle_name(self, command):
        if "what is my name" in command or "mera naam kya hai" in command:
            self.voice.speak(f"Sir ji, aapka naam {self.memory.get_user_name()} hai.")
            return True, True

        if command.startswith("my name is "):
            name = command.replace("my name is ", "", 1).strip()
            if name:
                self.memory.set_user_name(name.title())
                self.voice.speak(f"Sir ji, maine aapka naam {name.title()} save kar diya hai.")
                return True, True
        return False, True

    def _handle_memory(self, command):
        if command.startswith("remember "):
            content = command.replace("remember ", "", 1).strip()
            due_hint = "tomorrow" if "tomorrow" in content else "today" if "today" in content else None
            item = self.memory.add_reminder(content, due_hint=due_hint)
            if item.get("due_date"):
                self.voice.speak(
                    f"Sir ji, reminder save ho gaya hai for {item['due_date']}."
                )
            else:
                self.voice.speak("Sir ji, reminder save ho gaya hai.")
            return True, True

        if command.startswith("save note "):
            note = command.replace("save note ", "", 1).strip()
            if note:
                self.memory.add_note(note)
                self.voice.speak("Sir ji, note save ho gaya hai.")
                return True, True
        return False, True

    def _handle_web(self, command):
        if command.startswith("search youtube "):
            query = command.replace("search youtube ", "", 1).strip()
            self._open_url(f"https://www.youtube.com/results?search_query={quote_plus(query)}")
            self.voice.speak("Sir ji, YouTube search complete ho gaya hai.")
            return True, True

        if command.startswith("youtube search "):
            query = command.replace("youtube search ", "", 1).strip()
            self._open_url(f"https://www.youtube.com/results?search_query={quote_plus(query)}")
            self.voice.speak("Sir ji, YouTube search complete ho gaya hai.")
            return True, True

        if command.startswith("wikipedia "):
            query = command.replace("wikipedia ", "", 1).strip()
            self._open_url(f"https://en.wikipedia.org/wiki/Special:Search?search={quote_plus(query)}")
            self.voice.speak("Sir ji, Wikipedia search complete ho gaya hai.")
            return True, True

        if command.startswith("search "):
            query = command.replace("search ", "", 1).strip()
            self._open_url(f"https://www.google.com/search?q={quote_plus(query)}")
            self.voice.speak("Sir ji, Google search complete ho gaya hai.")
            return True, True
        return False, True

    def _handle_file_system(self, command):
        create_folder = re.match(r"create (?:a )?new folder(?: named)? (.+)", command)
        if create_folder:
            folder_name = self._safe_name(create_folder.group(1))
            target = self.base_dir / folder_name
            target.mkdir(parents=True, exist_ok=True)
            self.voice.speak(f"Sir ji, folder {folder_name} create ho gaya hai.")
            return True, True

        create_file = re.match(r"create (?:a )?new file(?: named)? (.+)", command)
        if create_file:
            file_name = self._safe_name(create_file.group(1))
            target = self.base_dir / file_name
            target.touch(exist_ok=True)
            self.voice.speak(f"Sir ji, file {file_name} create ho gayi hai.")
            return True, True

        delete_file = re.match(r"delete file (.+)", command)
        if delete_file:
            file_name = self._safe_name(delete_file.group(1))
            target = self.base_dir / file_name
            if target.exists() and target.is_file():
                target.unlink()
                self.voice.speak(f"Sir ji, file {file_name} delete ho gayi hai.")
            else:
                self.voice.speak("Sir ji, yeh file mujhe nahi mili.")
            return True, True

        rename_file = re.match(r"rename file (.+) to (.+)", command)
        if rename_file:
            source = self.base_dir / self._safe_name(rename_file.group(1))
            destination = self.base_dir / self._safe_name(rename_file.group(2))
            if source.exists():
                source.rename(destination)
                self.voice.speak(
                    f"Sir ji, file rename ho kar {destination.name} ho gayi hai."
                )
            else:
                self.voice.speak("Sir ji, source file available nahi hai.")
            return True, True

        for folder in ["desktop", "downloads", "documents"]:
            if f"open {folder}" in command:
                _, message = self.system.open_known_folder(folder)
                self.voice.speak(message)
                return True, True

        return False, True

    def _handle_system(self, command):
        app_aliases = {
            "chrome": ["chrome", "google chrome"],
            "vs code": ["vs code", "vscode", "visual studio code", "code editor"],
            "notepad": ["notepad"],
            "calculator": ["calculator", "calc"],
        }

        for app_name, keywords in app_aliases.items():
            if self._is_app_open_command(command, keywords):
                _, message = self.system.open_application(app_name)
                self.voice.speak(message)
                return True, True

        if "take screenshot" in command or "screenshot" in command:
            _, message = self.system.take_screenshot()
            self.voice.speak(message)
            return True, True

        if "volume up" in command:
            _, message = self.system.change_volume("up")
            self.voice.speak(message)
            return True, True

        if "volume down" in command:
            _, message = self.system.change_volume("down")
            self.voice.speak(message)
            return True, True

        if "mute" in command:
            _, message = self.system.change_volume("mute")
            self.voice.speak(message)
            return True, True

        if "lock screen" in command:
            _, message = self.system.lock_screen()
            self.voice.speak(message)
            return True, True

        if "shutdown system" in command:
            _, message = self.system.shutdown_system()
            self.voice.speak(message)
            return True, True

        if "restart system" in command:
            _, message = self.system.restart_system()
            self.voice.speak(message)
            return True, True

        if "battery status" in command or "check battery" in command:
            _, message = self.system.battery_status()
            self.voice.speak(message)
            return True, True

        return False, True

    def _handle_conversation(self, command):
        if "how are you" in command:
            self.voice.speak("Sir ji, I am fully operational and ready.")
            return True, True

        if "motivate me" in command:
            self.voice.speak("Sir ji, aaj ka kaam khatam karke hi uthna. You are fully capable.")
            return True, True

        if "good morning" in command:
            self.voice.speak("Good morning, Sir ji. Aaj ka day productive hoga.")
            return True, True

        if "good night" in command:
            self.voice.speak("Good night, Sir ji. Kal phir strong start karenge.")
            return True, True

        if "i am sad" in command or "my mood is low" in command:
            self.voice.speak("Sir ji, thoda break lijiye. Aap handle kar loge.")
            return True, True

        return False, True

    def _safe_name(self, raw_name):
        cleaned = raw_name.strip().replace('"', "").replace("'", "")
        cleaned = cleaned.replace("\\", "_").replace("/", "_")
        return cleaned

    def _is_app_open_command(self, command, keywords):
        open_verbs = [
            "open",
            "launch",
            "start",
            "khol",
            "khol do",
            "kholna",
            "kholo",
            "open karo",
            "open karna",
            "chalu karo",
        ]
        if not any(keyword in command for keyword in keywords):
            return False

        if any(verb in command for verb in open_verbs):
            return True

        # Common natural pattern: app name spoken first, then action.
        if command.startswith(tuple(keywords)):
            trailing_action = command.split(maxsplit=1)
            if len(trailing_action) > 1 and any(
                verb in trailing_action[1] for verb in open_verbs
            ):
                return True

        return False

    def _open_url(self, url):
        webbrowser.open(url)
