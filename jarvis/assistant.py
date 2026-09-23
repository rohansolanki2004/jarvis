"""Assistant orchestration with optional Ollama support."""

import os
import json
from urllib import error, request

from .commands import CommandResult, route_command
from .memory import ConversationMemory, UserProfile


class Jarvis:
    def __init__(self) -> None:
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3.2")
        self.ollama_timeout = float(os.getenv("OLLAMA_TIMEOUT", "45"))
        self.ollama_num_predict = int(os.getenv("OLLAMA_NUM_PREDICT", "128"))
        self.ollama_keep_alive = os.getenv("OLLAMA_KEEP_ALIVE", "10m")
        self.memory = ConversationMemory()
        self.profile = UserProfile()

    def respond(self, text: str) -> CommandResult:
        text = " ".join(text.strip().split())
        if not text:
            return CommandResult("Please say or type a command.")
        remembered = self.profile.remember(text)
        if remembered:
            result = CommandResult(remembered)
            self.memory.add(text, result.response)
            return result
        result = route_command(text)
        if result.media_action:
            from .media import press_media_key

            if not press_media_key(result.media_action):
                result = CommandResult(
                    "Media controls are available on Windows only.",
                    media_action=result.media_action,
                )
            self.memory.add(text, result.response)
            return result
        if result.response.startswith("I can tell") and self._ollama_available():
            result = CommandResult(self._ask_ollama(text))
        self.memory.add(text, result.response)
        return result

    def _ollama_available(self) -> bool:
        return os.getenv("JARVIS_USE_OLLAMA", "false").lower() == "true"

    def _ask_ollama(self, prompt: str) -> str:
        history = self.memory.recent_context()
        context = f"Recent conversation:\n{history}\n\n" if history else ""
        profile = self.profile.context()
        profile_context = f"Known user details:\n{profile}\n\n" if profile else ""
        payload = json.dumps({
            "model": self.ollama_model,
            "system": (
                "Your name is Jarvis. Reply like a natural human: be brief, direct, and conversational. "
                "Use one short sentence whenever possible. Do not add unnecessary explanations, "
                "lists, greetings, or follow-up offers. When asked your name, answer: My name is Jarvis. "
                "Always detect the language of the latest user message and answer in that same language. "
                "Ignore the language used in conversation history when choosing the response language. "
                "For translation requests, translate the requested words literally; do not answer a question "
                "contained in the text being translated, and use the explicitly requested target language."
            ),
            "prompt": f"Answer in one short sentence whenever possible.\n{profile_context}{context}User: {prompt}",
            "stream": False,
            "keep_alive": self.ollama_keep_alive,
            "options": {"num_predict": self.ollama_num_predict},
        }).encode()
        request_data = request.Request(
            self.ollama_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with request.urlopen(request_data, timeout=self.ollama_timeout) as response:
                body = json.loads(response.read().decode())
            return body.get("response", "Ollama returned no response.").strip()
        except error.HTTPError as exc:
            if exc.code == 404:
                return (
                    f"The Ollama model '{self.ollama_model}' is not installed. "
                    f"Run: ollama pull {self.ollama_model}"
                )
            return f"Ollama returned an HTTP {exc.code} error."
        except (error.URLError, TimeoutError):
            return "I couldn't reach Ollama. Make sure it is running, then try again."
        except (ValueError, json.JSONDecodeError):
            return "Ollama returned an invalid response."
