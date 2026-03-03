import speech_recognition as sr


class VoiceListener:
    def __init__(self, language="en-US"):
        self.language = language
        self.recognizer = sr.Recognizer()

    def listen_once(self):
        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=8)
        except sr.WaitTimeoutError:
            # No speech detected in the timeout window; keep listening silently.
            return "", None
        except Exception as exc:
            return "", f"Microphone error: {exc}"

        try:
            command = self.recognizer.recognize_google(audio, language=self.language)
            return command.strip(), None
        except sr.UnknownValueError:
            # Ignore stray noise instead of spamming the UI while always-on listening is active.
            return "", None
        except sr.RequestError:
            return "", "Speech recognition service is unavailable."
        except Exception as exc:
            return "", f"Speech recognition failed: {exc}"
