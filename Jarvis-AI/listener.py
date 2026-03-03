import speech_recognition as sr


class VoiceListener:
    def __init__(self, language="en-US"):
        self.language = language
        self.recognizer = sr.Recognizer()

    def listen(self):
        try:
            with sr.Microphone() as source:
                print("Listening...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=8)
        except Exception as exc:
            return "", f"Microphone error: {exc}"

        try:
            command = self.recognizer.recognize_google(audio, language=self.language)
            print("You said:", command)
            return command.lower().strip(), None
        except sr.UnknownValueError:
            return "", "I could not understand the command."
        except sr.RequestError:
            return "", "Speech service is not available right now."
        except Exception as exc:
            return "", f"Speech recognition failed: {exc}"
