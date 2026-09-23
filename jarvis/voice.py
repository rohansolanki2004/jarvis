"""Microphone input and offline text-to-speech output."""

import os
import tempfile


class VoiceIO:
    def __init__(self) -> None:
        try:
            import pyttsx3
            import speech_recognition as speech
        except ImportError as exc:
            raise RuntimeError(
                "Voice packages are missing. Run: py -m pip install -r requirements.txt"
            ) from exc

        self.speech = speech
        self.recognizer = speech.Recognizer()
        self.recognizer.pause_threshold = float(os.getenv("JARVIS_PAUSE_THRESHOLD", "0.8"))
        self.recognizer.phrase_threshold = 0.1
        self.recognizer.non_speaking_duration = 0.3
        self.recognizer.dynamic_energy_threshold = True
        self.energy_threshold = float(os.getenv("JARVIS_ENERGY_THRESHOLD", "120"))
        self.calibration_duration = float(os.getenv("JARVIS_CALIBRATION_SECONDS", "0.4"))
        self.recognizer.energy_threshold = self.energy_threshold
        self.language = os.getenv("JARVIS_LANGUAGE", "en-US")
        self.whisper_model_name = os.getenv("JARVIS_WHISPER_MODEL", "base.en")
        self.whisper = None
        microphone_index = os.getenv("JARVIS_MICROPHONE_INDEX", "")
        self.microphone_index = int(microphone_index) if microphone_index else None
        self.speech_rate = int(os.getenv("JARVIS_SPEECH_RATE", "140"))
        self.engine = pyttsx3.init()
        self.engine.setProperty("rate", self.speech_rate)
        self.engine.setProperty("volume", 1.0)
        self.sapi = None
        output_name = os.getenv("JARVIS_OUTPUT_DEVICE", "").lower()
        if output_name:
            try:
                import win32com.client

                category = win32com.client.Dispatch("SAPI.SpObjectTokenCategory")
                category.SetId(
                    r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\AudioOutput"
                )
                for token in category.EnumerateTokens():
                    if output_name in token.GetDescription().lower():
                        self.sapi = win32com.client.Dispatch("SAPI.SpVoice")
                        self.sapi.AudioOutput = token
                        self.sapi.Rate = max(-10, min(10, round((self.speech_rate - 200) / 20)))
                        break
            except ImportError:
                pass
        requested_voice = os.getenv("JARVIS_VOICE", "").lower()
        if requested_voice:
            for voice in self.engine.getProperty("voices"):
                if requested_voice in voice.name.lower() or requested_voice in voice.id.lower():
                    self.engine.setProperty("voice", voice.id)
                    break

    def _current_microphone_index(self) -> int | None:
        """Use an explicit microphone only when the user configured one."""
        return self.microphone_index

    def listen(self) -> str | None:
        with self.speech.Microphone(device_index=self._current_microphone_index()) as microphone:
            if os.getenv("JARVIS_SILENT_CONSOLE") != "true":
                print("Calibrating microphone...")
            self.recognizer.adjust_for_ambient_noise(microphone, duration=self.calibration_duration)
            # Keep ambient-noise calibration from making quiet speech invisible.
            self.recognizer.energy_threshold = min(
                self.recognizer.energy_threshold,
                self.energy_threshold,
            )
            if os.getenv("JARVIS_SILENT_CONSOLE") != "true":
                print("Listening...")
            try:
                audio = self.recognizer.listen(microphone, timeout=5, phrase_time_limit=10)
            except self.speech.WaitTimeoutError:
                if os.getenv("JARVIS_SILENT_CONSOLE") != "true":
                    print("I didn't hear anything.")
                return ""

        text = self._recognize_whisper(audio)
        if text is None:
            try:
                text = self.recognizer.recognize_google(audio, language=self.language)
            except self.speech.UnknownValueError:
                text = None
            except self.speech.RequestError:
                text = None
        if text:
            if os.getenv("JARVIS_SILENT_CONSOLE") != "true":
                print(f"You: {text}")
            return text
        if os.getenv("JARVIS_SILENT_CONSOLE") != "true":
            print("I couldn't understand that.")
        return None

    def _recognize_whisper(self, audio) -> str | None:
        if os.getenv("JARVIS_USE_WHISPER", "true").lower() != "true":
            return None
        try:
            from faster_whisper import WhisperModel

            if self.whisper is None:
                device = os.getenv("JARVIS_WHISPER_DEVICE", "cpu")
                compute_type = os.getenv("JARVIS_WHISPER_COMPUTE", "int8")
                self.whisper = WhisperModel(self.whisper_model_name, device=device, compute_type=compute_type)
            with tempfile.NamedTemporaryFile(suffix=".wav") as wav_file:
                wav_file.write(audio.get_wav_data())
                wav_file.flush()
                segments, _info = self.whisper.transcribe(
                    wav_file.name,
                    language=self.language.split("-")[0],
                    vad_filter=True,
                    beam_size=1,
                )
                return " ".join(segment.text.strip() for segment in segments).strip() or None
        except (ImportError, OSError, RuntimeError):
            return None

    def list_microphones(self) -> list[str]:
        return list(self.speech.Microphone.list_microphone_names())

    def speak(self, text: str, rate: int | None = None) -> None:
        if os.getenv("JARVIS_SILENT_CONSOLE") != "true":
            print(f"Jarvis: {text}")
        speech_rate = rate or self.speech_rate
        if self.sapi:
            self.sapi.Rate = max(-10, min(10, round((speech_rate - 200) / 20)))
            self.sapi.Speak(text)
            return
        self.engine.setProperty("rate", speech_rate)
        self.engine.say(text)
        self.engine.runAndWait()