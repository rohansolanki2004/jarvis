"""Desktop interface for Jarvis voice control."""

import os
import threading
import tkinter as tk
from tkinter import ttk

from .assistant import Jarvis
from .system import cancel_shutdown
from .voice import VoiceIO


class JarvisWindow:
    def __init__(self, root: tk.Tk) -> None:
        os.environ["JARVIS_SILENT_CONSOLE"] = "true"
        self.root = root
        self.root.title("Jarvis")
        self.root.geometry("620x500")
        self.root.minsize(480, 420)
        self.root.configure(bg="#07131a")
        self._set_app_icon()
        self.assistant = Jarvis()
        self.voice = VoiceIO()
        self.listening = False
        self.wake_enabled = True
        self.closed = False
        self.pulse_size = 0
        self.shutdown_button = None
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.bind("<KeyPress-s>", lambda _event: self.start_listening())
        self.root.bind("<KeyPress-q>", lambda _event: self.pause_listening())
        self.root.bind("<KeyPress-x>", lambda _event: self.shutdown())
        self.root.bind("<Escape>", lambda _event: self.shutdown())
        self.set_state("READY", "Press S or click Start listening")
        self._animate_core()
        self._center_window()
        threading.Thread(target=self._wake_word_loop, daemon=True).start()

    def _build(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Title.TLabel", background="#07131a", foreground="#67e8f9", font=("Segoe UI", 28, "bold"))
        style.configure("Status.TLabel", background="#07131a", foreground="#67e8f9", font=("Segoe UI", 11))

        header = tk.Frame(self.root, bg="#07131a", padx=28, pady=24)
        header.pack(fill="x")
        tk.Label(header, text="JARVIS", bg="#07131a", fg="#67e8f9", font=("Segoe UI", 28, "bold")).pack(anchor="center")
        self.status = tk.Label(header, bg="#07131a", fg="#67e8f9", font=("Segoe UI", 11))
        self.status.pack(anchor="center", pady=(5, 0))
        self.shutdown_button = tk.Button(
            header,
            text="CANCEL SHUTDOWN",
            command=self.cancel_computer_shutdown,
            bg="#67e8f9",
            fg="#07131a",
            activebackground="#67e8f9",
            activeforeground="#07131a",
            relief="flat",
            borderwidth=0,
            font=("Segoe UI", 9, "bold"),
            padx=14,
            pady=5,
        )

        transcript_frame = tk.Frame(self.root, bg="#07131a")
        transcript_frame.pack(fill="x", padx=28, pady=(0, 8))
        self.transcript = tk.Text(
            transcript_frame,
            height=1,
            wrap="none",
            state="disabled",
            bg="#0d2029",
            fg="#d8f7fa",
            insertbackground="#d8f7fa",
            relief="flat",
            borderwidth=0,
            padx=10,
            pady=4,
            font=("Segoe UI", 9),
        )
        self.transcript.pack(fill="x")

        self.canvas = tk.Canvas(self.root, height=380, bg="#07131a", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=20)
        self.ring_outer = self.canvas.create_oval(0, 0, 0, 0, outline="#67e8f9", width=2)
        self.ring_wide = self.canvas.create_oval(0, 0, 0, 0, outline="#67e8f9", width=2)
        self.ring = self.canvas.create_oval(0, 0, 0, 0, outline="#67e8f9", width=2)
        self.orb = self.canvas.create_oval(0, 0, 0, 0, fill="#67e8f9", outline="#67e8f9", width=2)
        self.orb_text = self.canvas.create_text(0, 0, text="J", fill="#07131a", font=("Segoe UI", 70, "bold"))
        self.canvas.bind("<Configure>", self._layout_core)

    def _center_window(self) -> None:
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        left = max((screen_width - width) // 2, 0)
        top = max((screen_height - height) // 2, 0)
        self.root.geometry(f"{width}x{height}+{left}+{top}")

    def bring_to_front(self) -> None:
        if self.closed:
            return
        self.root.deiconify()
        self.root.attributes("-topmost", True)
        self.root.lift()
        self.root.focus_force()
        self.root.after(500, lambda: self.root.attributes("-topmost", False) if not self.closed else None)


    def _set_app_icon(self) -> None:
        icon = tk.PhotoImage(width=32, height=32)
        icon.put("#67e8f9", to=(14, 4, 19, 23))
        icon.put("#67e8f9", to=(8, 19, 18, 27))
        icon.put("#07131a", to=(8, 19, 12, 23))
        self.root.iconphoto(True, icon)
        self.app_icon = icon

    def set_state(self, state: str, detail: str) -> None:
        self.canvas.itemconfigure(self.orb, fill="#67e8f9", outline="#67e8f9")
        self.status.configure(text=detail)
        active = state in {"LISTENING", "THINKING", "SPEAKING"}
        self.canvas.itemconfigure(self.ring_wide, state="normal" if active else "hidden")
        self.canvas.itemconfigure(self.ring, state="normal" if active else "hidden")

    def cancel_computer_shutdown(self) -> None:
        if not self.shutdown_button.winfo_ismapped():
            return
        message = cancel_shutdown()
        self.shutdown_button.pack_forget()
        self.set_state("READY", message)

    def _layout_core(self, _event=None) -> None:
        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)
        center_x = width / 2
        center_y = height / 2
        radius = min(width * 0.43, height * 0.47)
        self.canvas.coords(self.ring_outer, center_x - radius, center_y - radius, center_x + radius, center_y + radius)
        self.canvas.coords(self.ring_wide, center_x - radius * 0.88, center_y - radius * 0.88, center_x + radius * 0.88, center_y + radius * 0.88)
        self.canvas.coords(self.ring, center_x - radius * 0.72, center_y - radius * 0.72, center_x + radius * 0.72, center_y + radius * 0.72)
        orb_radius = radius * 0.42
        self.canvas.coords(self.orb, center_x - orb_radius, center_y - orb_radius, center_x + orb_radius, center_y + orb_radius)
        self.canvas.coords(self.orb_text, center_x, center_y)

    def add_message(self, speaker: str, message: str) -> None:
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        self.transcript.insert("1.0", f"{speaker}: {message}")
        self.transcript.configure(state="disabled")

    def _animate_core(self) -> None:
        if self.closed:
            return
        self.pulse_size = (self.pulse_size + 1) % 12
        spread = self.pulse_size if self.listening else 0
        self._layout_core()
        width = self.canvas.winfo_width()
        height = self.canvas.winfo_height()
        center_x = width / 2
        center_y = height / 2
        radius = min(width * 0.43, height * 0.47)
        self.canvas.coords(self.ring_outer, center_x - radius - spread, center_y - radius - spread, center_x + radius + spread, center_y + radius + spread)
        self.root.after(80, self._animate_core)

    def start_listening(self) -> None:
        if self.closed or self.listening:
            return
        self.listening = True
        self.wake_enabled = True
        self.set_state("LISTENING", "Listening continuously. Press Q to pause.")
        self.voice.speak("Welcome back, sir. How can I help you?", rate=260)
        threading.Thread(target=self._listen_loop, daemon=True).start()

    def pause_listening(self) -> None:
        self.listening = False
        self.wake_enabled = False
        if not self.closed:
            self.set_state("PAUSED", "Listening paused. Press S to resume.")

    def _wake_word_loop(self) -> None:
        while not self.closed:
            if self.listening or not self.wake_enabled:
                threading.Event().wait(0.2)
                continue
            try:
                text = self.voice.listen()
            except (OSError, RuntimeError):
                threading.Event().wait(1)
                continue
            if text and text.strip().lower().startswith(("hey jarvis", "hey, jarvis")):
                self.root.after(0, self.bring_to_front)
                self.root.after(0, self.start_listening)

    def _listen_loop(self) -> None:
        while self.listening and not self.closed:
            try:
                text = self.voice.listen()
            except (OSError, RuntimeError) as exc:
                self.root.after(0, self._error, str(exc))
                return
            if not self.listening or self.closed:
                return
            if text is None:
                self.root.after(0, lambda: self.set_state("LISTENING", "I did not understand that. Listening again."))
                self.voice.speak("Please say that again, sir.")
                continue
            if not text:
                continue
            self.root.after(0, self.add_message, "You", text)
            self.root.after(0, self.set_state, "THINKING", "Jarvis is preparing a reply...")
            result = self.assistant.respond(text)
            if self.closed:
                return
            self.root.after(0, self.add_message, "Jarvis", result.response)
            self.root.after(0, self.set_state, "SPEAKING", "Jarvis is speaking...")
            self.voice.speak(result.response)
            if result.should_exit:
                self.root.after(0, self.shutdown)
                return
            if result.shutdown_pending:
                self.root.after(0, lambda: self.shutdown_button.pack(anchor="center", pady=(10, 0)))
            if result.pause_listening:
                self.listening = False
                self.root.after(0, self.set_state, "PAUSED", "Listening paused. Press S to resume.")
                return
            self.root.after(0, self.set_state, "LISTENING", "Listening continuously. Press Q to pause.")

    def _error(self, message: str) -> None:
        self.listening = False
        self.set_state("PAUSED", f"Microphone error: {message}")

    def close(self) -> None:
        self.closed = True
        self.listening = False
        self.root.destroy()

    def shutdown(self) -> None:
        if self.closed:
            return
        self.closed = True
        self.listening = False
        self.root.destroy()


def launch() -> None:
    root = tk.Tk()
    JarvisWindow(root)
    root.mainloop()