# Jarvis

A beginner-friendly local voice desktop assistant in Python. It includes safe built-in commands, local conversation memory, optional Ollama responses, microphone input, and offline spoken output.

Jarvis automatically saves each input and response in `data/memory.json` and includes recent conversations when asking Ollama a new question. The file stays local and is excluded from Git.

Jarvis also remembers profile details in `data/profile.json`. Say `my name is Alex`, `my favorite app is Spotify`, `I prefer short answers`, or `my routine is check email at 9`.

Say `shutdown computer` to schedule a computer shutdown in 20 seconds. Say `cancel shutdown` during those 20 seconds to cancel it.

You can also click the `CANCEL SHUTDOWN` button in the Jarvis window during the countdown.

## Run on Windows

From the project folder:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
py main.py
```

Jarvis opens a minimal desktop interface with an animated core. Say `Hey Jarvis` to activate listening, or press `S` to activate it manually. Press `Q` to pause and `X` or `Esc` to quit. For typed testing, use `py main.py --text`.

With the hotkey helper running, press `Ctrl + Shift + F7` from any app to launch Jarvis or bring its window to the front.

To make `Ctrl + Shift + F7` launch Jarvis when it is closed, you can run the helper manually:

```powershell
py jarvis_hotkey.py
```

The installer below also places the helper in your Windows Startup folder so it starts automatically when you sign in.

Or install the automation once from the project folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\install_hotkey.ps1
```

After that, `Ctrl + Shift + F7` works after Windows sign-in even when Jarvis is closed.

You can say `open youtube believer` or `play believer on youtube`. Jarvis finds and opens the first YouTube video for that song, then pauses listening. If YouTube lookup is unavailable, it opens the search results instead.

While a video or song is playing, say `pause`, `resume`, `volume up`, `volume down`, `mute`, or `unmute`. Jarvis uses Windows media controls and the Windows audio endpoint, so these work with YouTube and other active media players.

App controls are available for Chrome, VS Code, Spotify, WhatsApp, and Task Manager: say `close Chrome`, `minimize Spotify`, `switch to VS Code`, or `close Task Manager`. Task Manager may require Jarvis to run as administrator before Windows allows it to close.

Say `close all except VS Code and Sticky Notes` to close other visible applications while keeping those two apps and Jarvis open. Apps with unsaved work may show a save prompt.

Jarvis does not change or mute other laptop audio while it speaks. Use the explicit `mute` and `unmute` commands only when you want to change system audio.

## Enable Ollama

1. Install Ollama and download a model such as `llama3.2`.
2. Copy `.env.example` to `.env` and set `JARVIS_USE_OLLAMA=true`.
3. Set the variables in your PowerShell session, or load them with your preferred dotenv tool:

```powershell
$env:JARVIS_USE_OLLAMA = "true"
$env:OLLAMA_MODEL = "llama3.2"
$env:OLLAMA_NUM_PREDICT = "128"
py main.py
```

For faster replies, use a smaller model such as `llama3.2:1b` if your computer has limited RAM:

```powershell
ollama pull llama3.2:1b
$env:OLLAMA_MODEL = "llama3.2:1b"
py main.py
```

The assistant keeps the model loaded for 10 minutes and limits answers to 128 generated tokens. Adjust `OLLAMA_NUM_PREDICT` upward if you want longer answers. Jarvis speaks slowly by default; adjust `JARVIS_SPEECH_RATE` between 100 and 200 if needed.

`SpeechRecognition` uses Google's speech recognition service, so microphone transcription requires an internet connection. `pyttsx3` speaks locally. If `PyAudio` fails to install, use a Python version with a supported Windows wheel or run `py main.py --text`.

Jarvis uses offline Whisper speech recognition by default. The first run downloads the `base.en` model; later runs work without internet. For a smaller and faster model, set `JARVIS_WHISPER_MODEL=tiny.en`. Set `JARVIS_USE_WHISPER=false` to use Google recognition instead.

For a quiet voice, lower `JARVIS_ENERGY_THRESHOLD` (for example, `80`). `JARVIS_CALIBRATION_SECONDS` controls microphone calibration time and defaults to `0.4` seconds, while `JARVIS_PAUSE_THRESHOLD` controls how long Jarvis waits for the end of a phrase.

If you cannot hear Jarvis, check that Windows has the correct output device selected and that its volume is not muted. You can choose a Windows voice with `$env:JARVIS_VOICE = "david"` or `$env:JARVIS_VOICE = "zira"` before running Jarvis.

To send Jarvis directly to your earpiece, set its Windows endpoint name before starting:

```powershell
$env:JARVIS_OUTPUT_DEVICE = "Headphones (Noise Buds Trance)"
py main.py
```

Jarvis follows Windows' current default microphone before each recording, so it uses the laptop microphone when Bluetooth is disconnected and the Bluetooth microphone when Windows switches to it. `JARVIS_OUTPUT_DEVICE` controls speech output only. Leave `JARVIS_MICROPHONE_INDEX` empty unless you need to force a specific input device.

If Jarvis misunderstands you, speak after the `Listening...` message and reduce background noise. For Indian English, try `$env:JARVIS_LANGUAGE = "en-IN"`. To find another microphone, run:

```powershell
py -c "import speech_recognition as s; print(list(enumerate(s.Microphone.list_microphone_names())))"
```

Then select it before starting Jarvis, for example `$env:JARVIS_MICROPHONE_INDEX = "1"`.

## Test

```powershell
py -m unittest discover -s tests -v
```
