"""Small local JSON store for Jarvis conversations."""

from datetime import datetime, timezone
import json
import os
from pathlib import Path


class ConversationMemory:
    def __init__(self, path: str | None = None, limit: int = 50) -> None:
        self.path = Path(path or os.getenv("JARVIS_MEMORY_FILE", "data/memory.json"))
        self.limit = limit

    def load(self) -> list[dict[str, str]]:
        try:
            entries = json.loads(self.path.read_text(encoding="utf-8"))
            return entries if isinstance(entries, list) else []
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return []

    def add(self, user_input: str, response: str) -> None:
        entries = self.load()
        entries.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "input": user_input,
            "response": response,
        })
        self.path.parent.mkdir(parents=True, exist_ok=True)
        retained = entries[-max(self.limit, 1):]
        temporary_path = self.path.with_suffix(f"{self.path.suffix}.tmp")
        temporary_path.write_text(
            json.dumps(retained, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temporary_path.replace(self.path)

    def recent_context(self, count: int = 8) -> str:
        entries = self.load()[-count:]
        return "\n".join(
            f"User: {entry['input']}\nJarvis: {entry['response']}" for entry in entries
        )


class UserProfile:
    def __init__(self, path: str | None = None) -> None:
        self.path = Path(path or os.getenv("JARVIS_PROFILE_FILE", "data/profile.json"))

    def load(self) -> dict[str, object]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return {"name": "", "preferences": [], "favorite_apps": [], "routines": []}

    def remember(self, text: str) -> str | None:
        command = " ".join(text.strip().split())
        lowered = command.lower()
        profile = self.load()
        changed = False
        response = None

        if lowered.startswith("my name is "):
            name = command[11:].strip().rstrip(".!?")
            if name:
                profile["name"] = name
                response = f"Nice to remember you, {name}."
                changed = True
        elif lowered.startswith("remember my name is "):
            name = command[20:].strip().rstrip(".!?")
            if name:
                profile["name"] = name
                response = f"I will remember your name, {name}."
                changed = True
        elif lowered.startswith("my favorite app is "):
            app = command[19:].strip().rstrip(".!?")
            if app:
                profile["favorite_apps"] = self._add_unique(profile["favorite_apps"], app)
                response = f"I will remember that {app} is your favorite app."
                changed = True
        elif lowered.startswith("i prefer "):
            preference = command[9:].strip().rstrip(".!?")
            if preference:
                profile["preferences"] = self._add_unique(profile["preferences"], preference)
                response = "I will remember your preference."
                changed = True
        elif lowered.startswith("my routine is ") or lowered.startswith("remember my routine "):
            marker = "my routine is " if lowered.startswith("my routine is ") else "remember my routine "
            routine = command[len(marker):].strip().rstrip(".!?")
            if routine:
                profile["routines"] = self._add_unique(profile["routines"], routine)
                response = "I will remember your routine."
                changed = True

        if changed:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(profile, indent=2), encoding="utf-8")
        return response

    @staticmethod
    def _add_unique(values: object, value: str) -> list[str]:
        items = list(values) if isinstance(values, list) else []
        if value not in items:
            items.append(value)
        return items

    def context(self) -> str:
        profile = self.load()
        parts = []
        if profile.get("name"):
            parts.append(f"User name: {profile['name']}")
        if profile.get("favorite_apps"):
            parts.append(f"Favorite apps: {', '.join(profile['favorite_apps'])}")
        if profile.get("preferences"):
            parts.append(f"Preferences: {', '.join(profile['preferences'])}")
        if profile.get("routines"):
            parts.append(f"Routines: {', '.join(profile['routines'])}")
        return "\n".join(parts)