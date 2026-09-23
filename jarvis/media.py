"""Windows media-key controls for the active player."""

import ctypes
import os


MEDIA_KEYS = {
    "next_track": 0xB0,
    "previous_track": 0xB1,
    "volume_down": 0xAE,
    "volume_up": 0xAF,
    "mute": 0xAD,
}

VK_MEDIA_PLAY_PAUSE = 0xB3
KEYEVENTF_KEYUP = 0x0002


def press_media_key(action: str) -> bool:
    if action == "unmute":
        return set_system_mute(False)
    if action == "volume_down":
        return adjust_system_volume(-0.20)
    if action == "play_pause":
        return toggle_media_playback()
    if os.name != "nt" or action not in MEDIA_KEYS:
        return False
    if action == "mute":
        return set_system_mute(True)
    key = MEDIA_KEYS[action]
    ctypes.windll.user32.keybd_event(key, 0, 0, 0)
    ctypes.windll.user32.keybd_event(key, 0, 2, 0)
    return True


def toggle_media_playback() -> bool:
    if os.name != "nt":
        return False
    return send_media_key(VK_MEDIA_PLAY_PAUSE)


def send_media_key(key: int) -> bool:
    user32 = ctypes.windll.user32
    user32.keybd_event(key, 0, 0x0001, 0)
    user32.keybd_event(key, 0, 0x0001 | KEYEVENTF_KEYUP, 0)
    return True


def set_system_mute(muted: bool) -> bool:
    if os.name != "nt":
        return False
    try:
        from pycaw.pycaw import AudioUtilities

        endpoint = AudioUtilities.GetSpeakers().EndpointVolume
        endpoint.SetMute(muted, None)
        return True
    except (ImportError, AttributeError, OSError):
        return False


def adjust_system_volume(delta: float) -> bool:
    if os.name != "nt":
        return False
    try:
        from pycaw.pycaw import AudioUtilities

        endpoint = AudioUtilities.GetSpeakers().EndpointVolume
        current = endpoint.GetMasterVolumeLevelScalar()
        endpoint.SetMasterVolumeLevelScalar(max(0.0, min(1.0, current + delta)), None)
        return True
    except (ImportError, AttributeError, OSError):
        return False