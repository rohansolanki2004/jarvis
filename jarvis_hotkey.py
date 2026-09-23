"""Keep the global Jarvis launch shortcut available on Windows."""

import ctypes
import ctypes.wintypes
import os
from pathlib import Path
import subprocess
import sys


HOTKEY_ID = 7
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
VK_F7 = 0x76
WM_HOTKEY = 0x0312
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
VK_S = 0x53


def launch_jarvis() -> None:
    user32 = ctypes.windll.user32
    window = user32.FindWindowW(None, "Jarvis")
    if window:
        user32.ShowWindow(window, 9)
        user32.SetForegroundWindow(window)
        user32.PostMessageW(window, WM_KEYDOWN, VK_S, 0)
        user32.PostMessageW(window, WM_KEYUP, VK_S, 0)
        return
    project_dir = Path(__file__).resolve().parent
    subprocess.Popen(
        [sys.executable, "main.py"],
        cwd=project_dir,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def main() -> None:
    if os.name != "nt":
        raise RuntimeError("The Jarvis global shortcut is available on Windows only.")

    user32 = ctypes.windll.user32
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "JarvisGlobalHotkey")
    if ctypes.windll.kernel32.GetLastError() == 183:
        return
    if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_CONTROL | MOD_SHIFT, VK_F7):
        raise RuntimeError("Ctrl+Shift+F7 is already used by another application.")

    message = ctypes.wintypes.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == WM_HOTKEY and message.wParam == HOTKEY_ID:
                launch_jarvis()
    finally:
        user32.UnregisterHotKey(None, HOTKEY_ID)


if __name__ == "__main__":
    main()