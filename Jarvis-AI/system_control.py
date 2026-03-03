import os
import shutil
import subprocess
from pathlib import Path

import pyautogui


class SystemController:
    def __init__(self, base_dir):
        self.base_dir = Path(base_dir)

    def open_application(self, app_name):
        normalized = app_name.lower().strip()

        if normalized in {"chrome", "google chrome"}:
            return self._launch_known_app(
                ["chrome", "chrome.exe"],
                [
                    Path(os.environ.get("ProgramFiles", "")) / "Google/Chrome/Application/chrome.exe",
                    Path(os.environ.get("ProgramFiles(x86)", "")) / "Google/Chrome/Application/chrome.exe",
                ],
            )

        if normalized in {"vs code", "vscode", "visual studio code", "code"}:
            return self._launch_known_app(
                ["code", "Code.exe"],
                [
                    Path(os.environ.get("LocalAppData", "")) / "Programs/Microsoft VS Code/Code.exe",
                    Path(os.environ.get("ProgramFiles", "")) / "Microsoft VS Code/Code.exe",
                ],
            )

        if normalized == "notepad":
            subprocess.Popen(["notepad.exe"])
            return True, "Sir ji, Notepad open ho gaya hai."

        if normalized == "calculator":
            subprocess.Popen(["calc.exe"])
            return True, "Sir ji, Calculator open ho gaya hai."

        return self._launch_known_app([normalized, f"{normalized}.exe"], [])

    def _launch_known_app(self, command_names, file_paths):
        for name in command_names:
            resolved = shutil.which(name)
            if resolved:
                subprocess.Popen([resolved])
                app_label = Path(resolved).stem
                return True, f"Sir ji, {app_label} open ho gaya hai."

        for path in file_paths:
            if str(path) and path.exists():
                os.startfile(str(path))
                return True, f"Sir ji, {path.stem} open ho gaya hai."

        return False, "Sir ji, yeh application mujhe system par nahi mili."

    def open_known_folder(self, folder_name):
        mapping = {
            "desktop": Path.home() / "Desktop",
            "downloads": Path.home() / "Downloads",
            "documents": Path.home() / "Documents",
        }
        target = mapping.get(folder_name.lower())
        if not target or not target.exists():
            return False, "Sir ji, yeh folder available nahi hai."

        os.startfile(str(target))
        return True, f"Sir ji, {folder_name.title()} folder open ho gaya hai."

    def take_screenshot(self):
        file_path = self.base_dir / "screenshot.png"
        image = pyautogui.screenshot()
        image.save(file_path)
        return True, f"Sir ji, screenshot save ho gaya hai at {file_path.name}."

    def change_volume(self, action):
        key_map = {
            "up": "volumeup",
            "down": "volumedown",
            "mute": "volumemute",
        }
        key = key_map.get(action)
        if not key:
            return False, "Sir ji, volume command clear nahi hai."

        pyautogui.press(key)
        return True, f"Sir ji, volume {action} ho gaya hai."

    def lock_screen(self):
        subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=False)
        return True, "Sir ji, system lock command execute ho gaya hai."

    def shutdown_system(self):
        subprocess.run(["shutdown", "/s", "/t", "5"], check=False)
        return True, "Sir ji, system shutdown 5 seconds me ho jayega."

    def restart_system(self):
        subprocess.run(["shutdown", "/r", "/t", "5"], check=False)
        return True, "Sir ji, system restart 5 seconds me ho jayega."

    def battery_status(self):
        try:
            import psutil
        except ImportError:
            return False, "Sir ji, battery check ke liye psutil install karna padega."

        battery = psutil.sensors_battery()
        if battery is None:
            return False, "Sir ji, battery information available nahi hai."

        status = "charging" if battery.power_plugged else "not charging"
        return True, f"Sir ji, battery {int(battery.percent)} percent hai and system is {status}."
