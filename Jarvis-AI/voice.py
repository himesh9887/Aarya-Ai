import os
import tempfile
import uuid

from gtts import gTTS
from playsound import playsound


class VoiceEngine:
    def __init__(self, label="AARYA"):
        self.label = label

    def speak(self, text):
        message = str(text).strip()
        if not message:
            return

        print(f"{self.label}: {message}")
        file_path = os.path.join(
            tempfile.gettempdir(),
            f"aarya_{uuid.uuid4().hex}.mp3",
        )

        try:
            gTTS(text=message, lang="en", slow=False).save(file_path)
            playsound(file_path)
        except Exception as exc:
            # Keep the assistant from failing silently if the audio stack breaks.
            print(f"{self.label} voice error: {exc}")
        finally:
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except OSError:
                    pass
