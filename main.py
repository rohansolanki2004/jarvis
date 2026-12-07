"""Run Jarvis as a voice assistant, or in text mode for testing."""
#001
#002
#003
import argparse
import os
from pathlib import Path

from jarvis.assistant import Jarvis


def load_env_file(path: Path | None = None) -> None:
    path = path or Path(__file__).with_name(".env")
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = line.strip()
        if not entry or entry.startswith("#") or "=" not in entry:
            continue
        name, value = entry.split("=", 1)
        name = name.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if name:
            os.environ[name] = value
            
def greet():
    return "Hello from Windows" 

def text_mode(assistant: Jarvis) ->  None:
    print("Jarvis online. Type a command, or 'exit' to close.")
    while True:
        try:
            text = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        result = assistant.respond(text)
        print(f"Jarvis: {result.response}")
        if result.should_exit:
            break


def voice_mode(assistant: Jarvis) -> None:
    from jarvis.ui import launch

    launch()


def main() -> None:
    load_env_file()
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", action="store_true", help="use typed input instead of the microphone")
    args = parser.parse_args()
    assistant = Jarvis()
    text_mode(assistant) if args.text else voice_mode(assistant)


if __name__ == "__main__":
    main()
