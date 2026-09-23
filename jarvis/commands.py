"""Command parsing and built-in actions for Jarvis."""

from dataclasses import dataclass
from datetime import datetime
import re
from urllib.parse import quote_plus

from . import system
from .system import (
    lock_computer,
    launch_app,
    launch_task_manager,
    open_search,
    schedule_reminder,
    adjust_brightness,
    set_brightness,
    shutdown_computer,
    cancel_shutdown,
    close_app,
    minimize_app,
    switch_to_app,
    close_all_except,
    system_status,
    take_screenshot,
)


def open_first_youtube_result(song: str) -> bool:
    """Open the first YouTube search result without downloading it."""
    try:
        import yt_dlp

        options = {"quiet": True, "no_warnings": True, "extract_flat": True}
        with yt_dlp.YoutubeDL(options) as ydl:
            result = ydl.extract_info(f"ytsearch1:{song}", download=False)
        entry = (result.get("entries") or [None])[0]
        if not entry:
            return False
        video_url = entry.get("webpage_url") or f"https://www.youtube.com/watch?v={entry['id']}"
        system.open_url(video_url)
        return True
    except Exception:
        return False


def translate_request(text: str) -> str | None:
    """Translate a small set of common phrases without answering them."""
    command = text.strip().lower()
    command = re.sub(r"^ok(?:ay)?\s+", "", command)
    match = re.match(r"translate\s+[\"'](?P<phrase>.+?)[\"'](?:\s+in\s+hindi)?(?:\s+.*)?$", command)
    if match:
        phrase = re.sub(r"\s+", " ", match.group("phrase")).strip()
        phrase = phrase.replace("what is you name", "what is your name")
        if phrase == "what is your name":
            return "आपका नाम क्या है?"
    return None


@dataclass(frozen=True)
class CommandResult:
    response: str
    should_exit: bool = False
    pause_listening: bool = False
    media_action: str | None = None
    shutdown_pending: bool = False


def route_command(text: str, now: datetime | None = None) -> CommandResult:
    """Route a user utterance to a safe built-in action."""
    command = text.strip().lower().replace("_", " ")
    command = command.replace("shut doen", "shut down")
    current_time = now or datetime.now()

    if not command:
        return CommandResult("I didn't catch that.")

    translation = translate_request(text)
    if translation:
        return CommandResult(translation)

    if command.startswith(("search google for ", "google search ")):
        query = text.strip().split(" ", 3)[-1]
        return CommandResult(open_search(query))
    if command.startswith("search "):
        query = text.strip()[len("search "):].strip()
        if query.lower().endswith(" on google"):
            query = query[:-len(" on google")].strip()
        if query.lower().startswith("meaning of "):
            query = query[len("meaning of "):].strip()
        return CommandResult(open_search(query)) if query else CommandResult("Tell me what you want me to search for.")
    if command.startswith(("search youtube for ", "youtube search ")):
        query = text.strip().split(" ", 3)[-1]
        return CommandResult(open_search(query, "youtube"))
    if command in {"battery", "battery status", "what is my battery"}:
        return CommandResult(system_status("battery"))
    if command in {"wifi", "wifi status", "what wifi am i on"}:
        return CommandResult(system_status("wifi"))
    if command in {"weather", "check the weather"}:
        return CommandResult(open_search("weather"))
    if command in {"news", "check the news"}:
        return CommandResult(open_search("latest news"))
    app_names = {
        "chrome": {"open chrome", "launch chrome", "start chrome"},
        "vscode": {"open vs code", "open visual studio code", "launch vs code", "start vs code"},
        "spotify": {"open spotify", "launch spotify", "start spotify"},
        "whatsapp": {"open whatsapp", "launch whatsapp", "start whatsapp"},
        "task_manager": {"open task manager", "launch task manager", "start task manager"},
    }
    for app_name, phrases in app_names.items():
        if command in phrases:
            opener = launch_task_manager if app_name == "task_manager" else launch_app
            return CommandResult(opener() if app_name == "task_manager" else opener(app_name), pause_listening=True)
    app_control_patterns = (
        ("close ", close_app, "Closing"),
        ("minimize ", minimize_app, "Minimizing"),
        ("switch to ", switch_to_app, "Switching to"),
    )
    for prefix, action, _label in app_control_patterns:
        if command.startswith(prefix):
            app_name = command[len(prefix):].strip()
            app_name = {
                "vs code": "vscode",
                "visual studio code": "vscode",
                "task manager": "task_manager",
            }.get(app_name, app_name)
            if app_name in app_names or app_name == "task_manager":
                return CommandResult(action(app_name), pause_listening=True)
    if command in {
        "brightness up",
        "increase brightness",
        "turn brightness up",
        "turn up brightness",
        "make the screen brighter",
        "brighter",
    }:
        return CommandResult(adjust_brightness(20))
    if command in {
        "brightness down",
        "decrease brightness",
        "turn brightness down",
        "turn down brightness",
        "make the screen dimmer",
        "dimmer",
    }:
        return CommandResult(adjust_brightness(-20))
    if command in {"lock", "lock computer", "lock the computer", "lock screen"}:
        return CommandResult(lock_computer())
    if command in {"shutdown computer", "shut down computer", "shut down the computer"}:
        return CommandResult(shutdown_computer(), shutdown_pending=True)
    if command in {"cancel shutdown", "cancel computer shutdown", "abort shutdown", "stop shutdown"}:
        return CommandResult(cancel_shutdown())
    if command in {
        "close all except vs code and sticky notes",
        "close everything except vs code and sticky notes",
        "close all applications except vs code and sticky notes",
        "close everything except vscode and sticky notes",
    }:
        return CommandResult(close_all_except(), pause_listening=True)
    if command in {"take screenshot", "take a screenshot", "screenshot"}:
        return CommandResult(take_screenshot())
    if command.startswith(("brightness ", "set brightness to ")):
        try:
            level_text = command.removeprefix("set brightness to ").removeprefix("brightness ")
            level = int(level_text.removesuffix(" percent"))
            return CommandResult(set_brightness(level))
        except ValueError:
            return CommandResult("Tell me a brightness percentage, such as brightness 60 percent.")
    if command.startswith("remind me in ") and " minute" in command:
        remainder = command.removeprefix("remind me in ")
        number, _, message = remainder.partition(" minute")
        try:
            minutes = int(number.strip())
        except ValueError:
            minutes = 0
        message = message.lstrip("s ").removeprefix("to ").strip() or "check your reminder"
        return CommandResult(schedule_reminder(minutes, message))

    exit_phrases = {
        "exit",
        "quit",
        "goodbye",
        "shutdown",
        "shut down",
        "shutdown yourself",
        "shut down yourself",
        "stop listening",
        "go to sleep",
    }
    if command in exit_phrases:
        return CommandResult("Goodbye.", should_exit=True)

    media_commands = {
        "pause": ("Pausing.", "play_pause"),
        "pause music": ("Pausing.", "play_pause"),
        "pause video": ("Pausing.", "play_pause"),
        "pause the video": ("Pausing.", "play_pause"),
        "resume": ("Resuming.", "play_pause"),
        "resume music": ("Resuming.", "play_pause"),
        "resume video": ("Resuming.", "play_pause"),
        "play music": ("Resuming.", "play_pause"),
        "play video": ("Resuming.", "play_pause"),
        "next": ("Playing next.", "next_track"),
        "next track": ("Playing next.", "next_track"),
        "play next": ("Playing next.", "next_track"),
        "previous": ("Playing previous.", "previous_track"),
        "previous track": ("Playing previous.", "previous_track"),
        "play previous": ("Playing previous.", "previous_track"),
        "volume up": ("Volume up.", "volume_up"),
        "increase volume": ("Volume up.", "volume_up"),
        "volume down": ("Volume down.", "volume_down"),
        "decrease volume": ("Volume down.", "volume_down"),
        "mute": ("Muted.", "mute"),
        "mute sound": ("Muted.", "mute"),
        "unmute": ("Unmuted.", "unmute"),
        "unmute sound": ("Unmuted.", "unmute"),
    }
    if command in media_commands:
        response, action = media_commands[command]
        return CommandResult(response, media_action=action)

    if "time" in command:
        return CommandResult(f"It is {current_time.strftime('%I:%M %p').lstrip('0')}.")

    if "date" in command or "day is it" in command:
        return CommandResult(current_time.strftime("Today is %A, %B %d, %Y."))

    browser_prefixes = ("open ", "go to ", "visit ", "browse to ")
    play_prefixes = ("play ", "search youtube for ")
    if command.startswith(play_prefixes):
        prefix = next(prefix for prefix in play_prefixes if command.startswith(prefix))
        song = text.strip()[len(prefix):].strip()
        if prefix == "play " and song.lower().endswith(" on youtube"):
            song = song[:-len(" on youtube")].strip()
        if not song:
            return CommandResult("Tell me what you want me to play.")
        opened_video = open_first_youtube_result(song)
        if not opened_video:
            url = f"https://www.youtube.com/results?search_query={quote_plus(song)}"
            system.open_url(url)
        return CommandResult(f"Opening YouTube results for {song}.", pause_listening=True)

    if command.startswith(browser_prefixes):
        prefix = next(prefix for prefix in browser_prefixes if command.startswith(prefix))
        target = text.strip()[len(prefix):].strip()
        if not target:
            return CommandResult("Tell me what you want me to open.")
        site_urls = {
            "youtube": "https://www.youtube.com",
            "gmail": "https://mail.google.com",
            "google": "https://www.google.com",
            "facebook": "https://www.facebook.com",
            "instagram": "https://www.instagram.com",
            "whatsapp": "https://web.whatsapp.com",
            "github": "https://github.com",
            "amazon": "https://www.amazon.com",
            "netflix": "https://www.netflix.com",
        }
        youtube_prefix = "youtube "
        if target.lower().startswith(youtube_prefix):
            song = target[len(youtube_prefix):].strip()
            if song:
                opened_video = open_first_youtube_result(song)
                if not opened_video:
                    url = f"https://www.youtube.com/results?search_query={quote_plus(song)}"
                    system.open_url(url)
                return CommandResult(f"Opening the first YouTube video for {song}.", pause_listening=True)
        target_key = target.lower().removesuffix(".com")
        if target.startswith(("http://", "https://")):
            url = target
        elif target_key in site_urls:
            url = site_urls[target_key]
        elif "." in target:
            url = f"https://{target}"
        else:
            url = f"https://www.google.com/search?q={quote_plus(target)}"
        system.open_url(url)
        return CommandResult(f"Opening {target}.", pause_listening=True)

    return CommandResult(
        "I can tell the time or date, open a website, or exit. "
        "For broader questions, enable Ollama."
    )