import ctypes
import os
import re
import socket
import subprocess
import time
from datetime import datetime
from pathlib import Path

import pyautogui


class SystemControl:
    def __init__(self, base_dir):
        self.base_dir = Path(base_dir)

    def volume_up(self):
        pyautogui.press("volumeup")
        return "Boss, volume up ho gaya hai."

    def volume_down(self):
        pyautogui.press("volumedown")
        return "Boss, volume down ho gaya hai."

    def mute_toggle(self):
        pyautogui.press("volumemute")
        return "Boss, mute toggle complete ho gaya hai."

    def set_volume_percent(self, percent):
        try:
            target = int(percent)
        except (TypeError, ValueError):
            return "Boss, volume percentage clear nahi hai."

        target = max(0, min(100, target))

        # Windows volume key steps are coarse, so reset low first and then step up.
        for _ in range(60):
            pyautogui.press("volumedown")
            time.sleep(0.01)

        if target == 0:
            return "Boss, volume 0 percent set ho gaya hai."

        steps = max(0, min(50, round(target / 2)))
        for _ in range(steps):
            pyautogui.press("volumeup")
            time.sleep(0.01)

        return f"Boss, volume {target} percent ke aas paas set ho gaya hai."

    def extract_volume_percent(self, command):
        patterns = [
            r"volume\s+(\d{1,3})\s*%",
            r"volume\s+ko\s+(\d{1,3})\s*%",
            r"volume\s+(\d{1,3})\s*percent",
            r"volume\s+ko\s+(\d{1,3})\s*percent",
            r"set volume(?: to)?\s+(\d{1,3})",
            r"make volume\s+(\d{1,3})",
            r"volume\s+ko\s+(\d{1,3})\s*(?:%|percent)?\s*(?:karna|kar do|kardo|kar dena)?",
            r"(\d{1,3})\s*%\s*(?:volume|sound|awaz)",
            r"(\d{1,3})\s*percent\s*(?:volume|sound|awaz)",
        ]
        for pattern in patterns:
            match = re.search(pattern, command)
            if match:
                return int(match.group(1))
        return None

    def take_screenshot(self):
        target = self.base_dir / f"screenshot_{datetime.now():%Y%m%d_%H%M%S}.png"
        image = pyautogui.screenshot()
        image.save(target)
        return f"Boss, screenshot save ho gaya hai as {target.name}."

    def lock_system(self):
        subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"], check=False)
        return "Boss, system lock command execute ho gaya hai."

    def shutdown(self):
        subprocess.run(["shutdown", "/s", "/t", "5"], check=False)
        return "Boss, system shutdown 5 seconds me hoga."

    def restart(self):
        subprocess.run(["shutdown", "/r", "/t", "5"], check=False)
        return "Boss, system restart 5 seconds me hoga."

    def sleep_mode(self):
        ctypes.windll.powrprof.SetSuspendState(False, True, False)
        return "Boss, system sleep mode me ja raha hai."

    def battery_status(self):
        try:
            import psutil
        except ImportError:
            return "Boss, battery check ke liye psutil install karna padega."

        battery = psutil.sensors_battery()
        if battery is None:
            return "Boss, battery information available nahi hai."

        state = "charging" if battery.power_plugged else "not charging"
        return f"Boss, battery {int(battery.percent)} percent hai and system is {state}."

    def wifi_status(self):
        try:
            socket.create_connection(("8.8.8.8", 53), timeout=2).close()
            return "Boss, WiFi ya internet connection active hai."
        except OSError:
            return "Boss, WiFi ya internet connection currently unavailable hai."

    def date_time_status(self):
        now = datetime.now()
        return f"Boss, aaj {now:%A, %d %B %Y} hai aur time {now:%I:%M %p} hai."

    def open_task_manager(self):
        subprocess.Popen(["taskmgr.exe"])
        return "Boss, Task Manager open ho gaya hai."

    def open_settings(self):
        os.startfile("ms-settings:")
        return "Boss, Windows Settings open ho gayi hai."

    def switch_window(self):
        pyautogui.hotkey("alt", "tab")
        return "Boss, window switch ho gaya hai."

    def minimize_current_window(self):
        pyautogui.hotkey("win", "down")
        return "Boss, current window minimize command execute ho gaya hai."

    def maximize_current_window(self):
        pyautogui.hotkey("win", "up")
        return "Boss, current window maximize command execute ho gaya hai."

    def open_known_folder(self, folder_name):
        mapping = {
            "desktop": Path.home() / "Desktop",
            "downloads": Path.home() / "Downloads",
            "documents": Path.home() / "Documents",
        }
        target = mapping.get(folder_name.lower())
        if not target or not target.exists():
            return "Boss, yeh folder available nahi hai."
        os.startfile(str(target))
        return f"Boss, {folder_name.title()} folder open ho gaya hai."
