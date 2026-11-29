from __future__ import annotations


class Speaker:
    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled
        self._engine = None
        if enabled:
            import pyttsx3

            self._engine = pyttsx3.init()

    def say(self, text: str) -> None:
        print(f"JARVIS: {text}")
        if self._engine is not None:
            self._engine.say(text)
            self._engine.runAndWait()


class Listener:
    def listen(self) -> str:
        try:
            import speech_recognition as sr
        except ImportError as error:
            raise RuntimeError("Voice input is not installed. Run: python -m pip install -e '.[voice]'") from error
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            print("Listening…")
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=8, phrase_time_limit=20)
        return recognizer.recognize_google(audio, language="en-IN")

