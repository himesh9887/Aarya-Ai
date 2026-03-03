import speech_recognition as sr
import pyttsx3
import os
import webbrowser
import json
import random
import pyautogui

# Load memory
with open("memory.json", "r") as f:
    memory = json.load(f)

engine = pyttsx3.init()

def speak(text):
    print("Jarvis:", text)
    engine.say(text)
    engine.runAndWait()

def take_command():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        r.adjust_for_ambient_noise(source)
        audio = r.listen(source)

    try:
        command = r.recognize_google(audio)
        print("You said:", command)
        return command.lower()
    except:
        return ""

def conversation_mode(command):
    if "how are you" in command:
        speak(f"I am always great when you are coding, {memory['name']} 😎")

    elif "what about you" in command:
        speak("I am just thinking about our next big AI project.")

    elif "what should i do" in command:
        speak("You should focus on building something powerful today.")

    elif "how was my day" in command:
        speak("You tell me sir, how was your day?")

    else:
        speak("Interesting... tell me more.")

def system_commands(command):
    if "open vs code" in command:
        speak("Opening VS Code sir")
        os.system("code")
        speak("VS Code is open sir. What next?")

    elif "open chrome" in command:
        speak("Opening Chrome sir")
        os.system("start chrome")
        speak("Chrome is ready sir.")

    elif "youtube" in command:
        speak("Opening YouTube")
        webbrowser.open("https://youtube.com")

    elif "screenshot" in command:
        speak("Taking screenshot")
        img = pyautogui.screenshot()
        img.save("screenshot.png")
        speak("Screenshot saved sir.")

    elif "stop jarvis" in command:
        speak("What happened sir? Are you angry with me?")
        exit()

while True:
    command = take_command()

    if command == "":
        continue

    if any(word in command for word in ["open", "screenshot", "youtube", "stop"]):
        system_commands(command)
    else:
        conversation_mode(command)