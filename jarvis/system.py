"""Windows system actions that do not require Ollama."""

import ctypes
import os
import shutil
import subprocess
import threading
import webbrowser
from urllib.parse import quote_plus


def open_url(url: str) -> bool:
    """Open a URL in Chrome when available; otherwise use the system default browser."""
    if os.name == "nt":
        chrome_candidates = [
            os.path.join(os.getenv("PROGRAMFILES", ""), "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(os.getenv("PROGRAMFILES(X86)", ""), "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(os.getenv("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
            shutil.which("chrome.exe"),
        ]
        for chrome_path in chrome_candidates:
            if not chrome_path:
                continue
            if os.path.isfile(chrome_path):
                try:
                    subprocess.Popen([chrome_path, url])
                    return True
                except OSError:
                    pass
    try:
        return webbrowser.open(url)
    except Exception:
        return False


def open_search(query: str, service: str = "google") -> str:
    base_url = "https://www.youtube.com/results?search_query=" if service == "youtube" else "https://www.google.com/search?q="
    open_url(base_url + quote_plus(query))
    return f"Searching {service.title()} for {query}."


def launch_app(name: str) -> str:
    if os.name != "nt":
        return "App launching is available on Windows only."
    locations = {
        "chrome": [
            os.path.join(os.getenv("PROGRAMFILES", ""), "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(os.getenv("PROGRAMFILES(X86)", ""), "Google", "Chrome", "Application", "chrome.exe"),
            os.path.join(os.getenv("LOCALAPPDATA", ""), "Google", "Chrome", "Application", "chrome.exe"),
            "chrome.exe",
        ],
        "vscode": [
            os.path.join(os.getenv("LOCALAPPDATA", ""), "Programs", "Microsoft VS Code", "Code.exe"),
            os.path.join(os.getenv("PROGRAMFILES", ""), "Microsoft VS Code", "Code.exe"),
            "code.exe",
        ],
        "spotify": [
            os.path.join(os.getenv("APPDATA", ""), "Spotify", "Spotify.exe"),
            os.path.join(os.getenv("LOCALAPPDATA", ""), "Spotify", "Spotify.exe"),
            "spotify.exe",
        ],
        "whatsapp": [
            os.path.join(os.getenv("LOCALAPPDATA", ""), "WhatsApp", "WhatsApp.exe"),
            os.path.join(os.getenv("PROGRAMFILES", ""), "WhatsApp", "WhatsApp.exe"),
        ],
    }
    for executable in locations[name]:
        if executable == "chrome.exe" or executable == "code.exe" or executable == "spotify.exe":
            executable = shutil.which(executable) or executable
        if os.path.isfile(executable) or shutil.which(executable):
            try:
                subprocess.Popen([executable])
                return f"Opening {name}."
            except OSError:
                pass
    if name == "spotify":
        try:
            os.startfile("spotify:")
            return "Opening Spotify."
        except OSError:
            pass
    fallback_urls = {
        "chrome": "https://www.google.com",
        "vscode": "https://vscode.dev",
        "spotify": "https://open.spotify.com",
        "whatsapp": "https://web.whatsapp.com",
    }
    open_url(fallback_urls[name])
    return f"Opening {name} in the browser."


def launch_task_manager() -> str:
    if os.name != "nt":
        return "Task Manager is available on Windows only."
    try:
        subprocess.Popen(["taskmgr.exe"])
        return "Opening Task Manager."
    except (OSError, subprocess.SubprocessError):
        return "I couldn't open Task Manager."


APP_PROCESSES = {
    "chrome": "chrome.exe",
    "vscode": "Code.exe",
    "spotify": "Spotify.exe",
    "whatsapp": "WhatsApp.exe",
    "task_manager": "Taskmgr.exe",
}


def close_app(name: str) -> str:
    if os.name != "nt":
        return "App controls are available on Windows only."
    if name == "task_manager":
        try:
            import win32gui

            window = win32gui.FindWindow(None, "Task Manager")
            if window:
                try:
                    win32gui.PostMessage(window, 0x0010, 0, 0)
                    return "Closing Task Manager."
                except Exception:
                    pass
        except (ImportError, OSError):
            pass
    process_name = APP_PROCESSES[name]
    try:
        result = subprocess.run(
            ["taskkill", "/IM", process_name, "/F"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode == 0:
            return f"Closing {name.replace('_', ' ').title()}."
        if name == "task_manager":
            return "I couldn't close Task Manager. Windows requires administrator permission."
        return f"{name.title()} is not running."
    except (OSError, subprocess.SubprocessError):
        return f"I couldn't close {name}."


def _find_app_windows(name: str) -> list[int]:
    if os.name != "nt":
        return []
    try:
        import win32gui
        import win32process

        matches: list[int] = []
        target = APP_PROCESSES[name].lower()

        def callback(hwnd: int, _extra: object) -> None:
            if not win32gui.IsWindowVisible(hwnd):
                return
            _thread_id, process_id = win32process.GetWindowThreadProcessId(hwnd)
            try:
                process = subprocess.check_output(
                    ["powershell", "-NoProfile", "-Command", f"(Get-Process -Id {process_id}).Name"],
                    text=True,
                    timeout=2,
                ).strip().lower()
            except (OSError, subprocess.SubprocessError):
                return
            if f"{process}.exe" == target:
                matches.append(hwnd)

        win32gui.EnumWindows(callback, None)
        return matches
    except ImportError:
        return []


def minimize_app(name: str) -> str:
    windows = _find_app_windows(name)
    if not windows:
        return f"{name.title()} is not open."
    import win32gui

    for window in windows:
        win32gui.ShowWindow(window, 6)
    return f"Minimizing {name}."


def switch_to_app(name: str) -> str:
    windows = _find_app_windows(name)
    if not windows:
        return f"{name.title()} is not open."
    import win32gui

    win32gui.ShowWindow(windows[0], 9)
    win32gui.SetForegroundWindow(windows[0])
    return f"Switching to {name}."


def close_all_except() -> str:
    """Ask visible user applications to close, preserving Jarvis and two apps."""
    if os.name != "nt":
        return "App controls are available on Windows only."
    try:
        import psutil
        import win32gui
        import win32process

        keep_processes = {"code.exe", "stikynot.exe", "sticky notes.exe", "python.exe", "pythonw.exe"}
        current_process_id = os.getpid()
        closed = 0

        def callback(hwnd: int, _extra: object) -> None:
            nonlocal closed
            window_title = win32gui.GetWindowText(hwnd).strip()
            if not win32gui.IsWindowVisible(hwnd) or not window_title:
                return
            if "sticky notes" in window_title.lower():
                return
            _thread_id, process_id = win32process.GetWindowThreadProcessId(hwnd)
            if process_id == current_process_id:
                return
            try:
                process_name = psutil.Process(process_id).name().lower()
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                return
            if process_name in keep_processes or process_name in {"explorer.exe", "searchhost.exe", "startmenuexperiencehost.exe"}:
                return
            try:
                win32gui.PostMessage(hwnd, 0x0010, 0, 0)
                closed += 1
            except OSError:
                return

        win32gui.EnumWindows(callback, None)
        return f"Closing {closed} applications. VS Code and Sticky Notes will stay open."
    except ImportError:
        return "App controls need pywin32 and psutil. Run: py -m pip install -r requirements.txt"


def system_status(kind: str) -> str:
    if os.name != "nt":
        return "System status is available on Windows only."
    if kind == "battery":
        return live_battery_status()
    command = "(Get-NetConnectionProfile | Where-Object {$_.IPv4Connectivity -ne 'Disconnected'} | Select-Object -First 1 -ExpandProperty Name)"
    label = "Wi-Fi network"
    try:
        value = subprocess.check_output(["powershell", "-NoProfile", "-Command", command], text=True, timeout=5).strip()
        return f"{label}: {value or 'unavailable'}."
    except (OSError, subprocess.SubprocessError):
        return f"I couldn't read the {label.lower()} status."


class SystemPowerStatus(ctypes.Structure):
    _fields_ = (
        ("ACLineStatus", ctypes.c_ubyte),
        ("BatteryFlag", ctypes.c_ubyte),
        ("BatteryLifePercent", ctypes.c_ubyte),
        ("SystemStatusFlag", ctypes.c_ubyte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    )


def live_battery_status() -> str:
    status = SystemPowerStatus()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
        return "I couldn't read the battery status."
    if status.BatteryLifePercent == 255:
        return "Battery percentage is unavailable."
    charging = " and charging" if status.ACLineStatus == 1 else ""
    return f"Battery is {status.BatteryLifePercent}%{charging}."


def set_brightness(level: int) -> str:
    if os.name != "nt":
        return "Brightness control is available on Windows only."
    level = max(0, min(100, level))
    command = f"Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods | Invoke-CimMethod -MethodName WmiSetBrightness -Arguments @{{Brightness={level}; Timeout=0}}"
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", command], check=True, timeout=5)
        return f"Brightness set to {level} percent."
    except (OSError, subprocess.SubprocessError):
        return "I couldn't change the brightness."


def adjust_brightness(delta: int) -> str:
    if os.name != "nt":
        return "Brightness control is available on Windows only."
    command = "(Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightness | Select-Object -First 1 -ExpandProperty CurrentBrightness)"
    try:
        current = int(subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", command],
            text=True,
            timeout=5,
        ).strip())
        return set_brightness(current + delta)
    except (ValueError, OSError, subprocess.SubprocessError):
        return "I couldn't read the current brightness."


def lock_computer() -> str:
    if os.name != "nt":
        return "Computer controls are available on Windows only."
    subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
    return "Locking the computer."


def shutdown_computer() -> str:
    if os.name != "nt":
        return "Computer controls are available on Windows only."
    subprocess.Popen(["shutdown", "/s", "/t", "20"])
    return "The computer will shut down in 20 seconds. Say cancel shutdown to stop it."


def cancel_shutdown() -> str:
    if os.name != "nt":
        return "Computer controls are available on Windows only."
    subprocess.Popen(["shutdown", "/a"])
    return "Computer shutdown cancelled."


def take_screenshot() -> str:
    if os.name != "nt":
        return "Screenshots are available on Windows only."
    path = os.path.join(os.path.expanduser("~"), "Pictures", "Jarvis-screenshot.png")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    script = f"Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; $b=[Windows.Forms.SystemInformation]::VirtualScreen; $i=New-Object Drawing.Bitmap $b.Width,$b.Height; $g=[Drawing.Graphics]::FromImage($i); $g.CopyFromScreen($b.Left,$b.Top,0,0,$i.Size); $i.Save('{path}')"
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", script], check=True, timeout=10)
        return f"Screenshot saved to {path}."
    except (OSError, subprocess.SubprocessError):
        return "I couldn't take a screenshot."


def schedule_reminder(minutes: int, message: str) -> str:
    if minutes <= 0:
        return "Tell me a time in minutes, such as remind me in 5 minutes."
    def notify() -> None:
        if os.name == "nt":
            safe_message = message.replace("'", "''")
            script = (
                "Add-Type -AssemblyName PresentationFramework; "
                f"[System.Windows.MessageBox]::Show('{safe_message}', 'Jarvis reminder')"
            )
            try:
                subprocess.Popen(["powershell.exe", "-NoProfile", "-Command", script])
            except (OSError, subprocess.SubprocessError):
                print(f"Jarvis reminder: {message}")
        else:
            print(f"Jarvis reminder: {message}")
    threading.Timer(minutes * 60, notify).start()
    return f"I will remind you in {minutes} minutes: {message}."