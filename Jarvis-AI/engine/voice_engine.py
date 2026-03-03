import os
import queue
import tempfile
import threading
import uuid

from gtts import gTTS
from playsound import playsound


class VoiceEngine:
    def __init__(self, label="AARYA"):
        self.label = label
        self._queue = queue.Queue()
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()

    def speak(self, text):
        message = str(text).strip()
        if message:
            print(f"{self.label}: {message}")
            self._queue.put(message)

    def _run(self):
        while True:
            message = self._queue.get()
            file_path = os.path.join(
                tempfile.gettempdir(),
                f"aarya_{uuid.uuid4().hex}.mp3",
            )
            try:
                gTTS(text=message, lang="en", slow=False).save(file_path)
                playsound(file_path)
            except Exception as exc:
                print(f"{self.label} voice error: {exc}")
            finally:
                if os.path.exists(file_path):
                    try:
                        os.remove(file_path)
                    except OSError:
                        pass
                self._queue.task_done()
