import json
import os
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from main import load_env_file
from jarvis.commands import route_command
from jarvis.assistant import Jarvis
from jarvis.memory import ConversationMemory, UserProfile


class CommandRoutingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.now = datetime(2026, 8, 21, 14, 5)

    def test_time(self) -> None:
        self.assertEqual(route_command("what time is it", self.now).response, "It is 2:05 PM.")

    def test_date(self) -> None:
        self.assertEqual(route_command("date", self.now).response, "Today is Friday, August 21, 2026.")

    def test_translation_translates_question_instead_of_answering_it(self) -> None:
        result = route_command("ok translate 'what is your name' in hindi don't give answer", self.now)
        self.assertEqual(result.response, "आपका नाम क्या है?")

    def test_translation_defaults_to_hindi_for_quoted_phrase(self) -> None:
        result = route_command('translate "what is you name"', self.now)
        self.assertEqual(result.response, "आपका नाम क्या है?")

    def test_open_website(self) -> None:
        with patch("jarvis.system.open_url") as open_browser:
            result = route_command("open example.com", self.now)
        open_browser.assert_called_once_with("https://example.com")
        self.assertEqual(result.response, "Opening example.com.")
        self.assertTrue(result.pause_listening)

    def test_generic_google_search(self) -> None:
        with patch("jarvis.system.open_url") as open_browser:
            result = route_command("search meaning of noun on google", self.now)
        open_browser.assert_called_once_with(
            "https://www.google.com/search?q=noun"
        )
        self.assertEqual(result.response, "Searching Google for noun.")

    def test_url_opens_in_chrome_when_available(self) -> None:
        with patch("jarvis.system.open_url") as open_url:
            result = route_command("open youtube", self.now)
        open_url.assert_called_once_with("https://www.youtube.com")
        self.assertEqual(result.response, "Opening youtube.")

    def test_lock_short_command(self) -> None:
        with patch("jarvis.commands.lock_computer", return_value="Locking the computer."):
            result = route_command("lock", self.now)
        self.assertEqual(result.response, "Locking the computer.")

    def test_lock_function_name_is_an_english_builtin_command(self) -> None:
        with patch("jarvis.commands.lock_computer", return_value="Locking the computer."):
            result = route_command("lock_computer", self.now)
        self.assertEqual(result.response, "Locking the computer.")

    def test_app_launch_commands(self) -> None:
        with patch("jarvis.commands.launch_app", return_value="Opening Chrome.") as launch:
            result = route_command("open chrome", self.now)
        launch.assert_called_once_with("chrome")
        self.assertEqual(result.response, "Opening Chrome.")
        self.assertTrue(result.pause_listening)

        with patch("jarvis.commands.launch_task_manager", return_value="Opening Task Manager.") as launch_task_manager:
            result = route_command("open task manager", self.now)
        launch_task_manager.assert_called_once_with()
        self.assertEqual(result.response, "Opening Task Manager.")

    def test_app_control_commands(self) -> None:
        with patch("jarvis.commands.close_app", return_value="Closing Chrome.") as close:
            result = route_command("close chrome", self.now)
        close.assert_called_once_with("chrome")
        self.assertEqual(result.response, "Closing Chrome.")

        with patch("jarvis.commands.minimize_app", return_value="Minimizing Spotify.") as minimize:
            result = route_command("minimize spotify", self.now)
        minimize.assert_called_once_with("spotify")
        self.assertEqual(result.response, "Minimizing Spotify.")

        with patch("jarvis.commands.switch_to_app", return_value="Switching to VSCode.") as switch:
            result = route_command("switch to vscode", self.now)
        switch.assert_called_once_with("vscode")
        self.assertEqual(result.response, "Switching to VSCode.")

        with patch("jarvis.commands.close_app", return_value="Closing task_manager.") as close:
            result = route_command("close task manager", self.now)
        close.assert_called_once_with("task_manager")
        self.assertEqual(result.response, "Closing task_manager.")

    def test_close_all_except_command(self) -> None:
        with patch("jarvis.commands.close_all_except", return_value="Closing 2 applications.") as close_all:
            result = route_command("close all except VS Code and Sticky Notes", self.now)
        close_all.assert_called_once_with()
        self.assertTrue(result.pause_listening)

    def test_natural_browser_requests_pause_listening(self) -> None:
        for phrase in ("go to youtube.com", "visit google.com", "browse to gmail.com"):
            with self.subTest(phrase=phrase), patch("jarvis.system.open_url") as open_browser:
                result = route_command(phrase, self.now)
            open_browser.assert_called_once()
            self.assertTrue(result.pause_listening)

    def test_common_site_names_use_correct_urls(self) -> None:
        expected_urls = {
            "youtube": "https://www.youtube.com",
            "gmail": "https://mail.google.com",
            "google": "https://www.google.com",
        }
        for site, expected_url in expected_urls.items():
            with self.subTest(site=site), patch("jarvis.system.open_url") as open_browser:
                route_command(f"open {site}", self.now)
            open_browser.assert_called_once_with(expected_url)

    def test_youtube_song_opens_search_results(self) -> None:
        with patch("jarvis.system.open_url") as open_browser, patch(
            "jarvis.commands.open_first_youtube_result", return_value=False
        ):
            result = route_command("open youtube believer", self.now)
        open_browser.assert_called_once_with(
            "https://www.youtube.com/results?search_query=believer"
        )
        self.assertTrue(result.pause_listening)

    def test_play_song_on_youtube_opens_search_results(self) -> None:
        with patch("jarvis.system.open_url") as open_browser, patch(
            "jarvis.commands.open_first_youtube_result", return_value=False
        ):
            route_command("play believer on youtube", self.now)
        open_browser.assert_called_once_with(
            "https://www.youtube.com/results?search_query=believer"
        )

    def test_exit(self) -> None:
        result = route_command("quit", self.now)
        self.assertTrue(result.should_exit)

    def test_media_commands(self) -> None:
        self.assertEqual(route_command("pause video", self.now).media_action, "play_pause")
        self.assertEqual(route_command("play next", self.now).media_action, "next_track")
        self.assertEqual(route_command("play previous", self.now).media_action, "previous_track")
        self.assertEqual(route_command("volume up", self.now).media_action, "volume_up")
        self.assertEqual(route_command("mute", self.now).media_action, "mute")
        self.assertEqual(route_command("unmute", self.now).media_action, "unmute")

    def test_natural_shutdown_phrases(self) -> None:
        for phrase in ("shutdown yourself", "shut down", "stop listening"):
            with self.subTest(phrase=phrase):
                result = route_command(phrase, self.now)
                self.assertEqual(result.response, "Goodbye.")
                self.assertTrue(result.should_exit)

    def test_common_typo_in_shutdown_command_is_still_recognized(self) -> None:
        with patch("jarvis.commands.shutdown_computer", return_value="Shutdown scheduled.") as shutdown:
            result = route_command("shut_doen computer", self.now)
        shutdown.assert_called_once_with()
        self.assertEqual(result.response, "Shutdown scheduled.")

    def test_shutdown_command_marks_countdown_pending(self) -> None:
        with patch("jarvis.commands.shutdown_computer", return_value="Shutdown scheduled."):
            result = route_command("shutdown computer", self.now)
        self.assertTrue(result.shutdown_pending)

    def test_cancel_shutdown_command(self) -> None:
        with patch("jarvis.commands.cancel_shutdown", return_value="Computer shutdown cancelled.") as cancel:
            result = route_command("cancel shutdown", self.now)
        cancel.assert_called_once_with()
        self.assertEqual(result.response, "Computer shutdown cancelled.")

    def test_search_encodes_query_and_strips_google_suffix(self) -> None:
        with patch("jarvis.system.open_url") as open_browser:
            result = route_command("search C++ async patterns on google", self.now)
        open_browser.assert_called_once_with(
            "https://www.google.com/search?q=C%2B%2B+async+patterns"
        )
        self.assertEqual(result.response, "Searching Google for C++ async patterns.")

    def test_search_without_query_does_not_open_browser(self) -> None:
        with patch("jarvis.system.open_url") as open_browser:
            result = route_command("search", self.now)
        open_browser.assert_not_called()
        self.assertTrue(result.response.startswith("I can tell"))

    def test_empty_website_target_does_not_open_browser(self) -> None:
        with patch("jarvis.system.open_url") as open_browser:
            result = route_command("open", self.now)
        open_browser.assert_not_called()
        self.assertTrue(result.response.startswith("I can tell"))

    def test_reminder_routes_minutes_and_message(self) -> None:
        with patch("jarvis.commands.schedule_reminder", return_value="Reminder scheduled.") as schedule:
            result = route_command("remind me in 5 minutes to stretch")
        schedule.assert_called_once_with(5, "stretch")
        self.assertEqual(result.response, "Reminder scheduled.")

    def test_zero_minute_reminder_is_rejected_without_timer(self) -> None:
        result = route_command("remind me in 0 minutes to stretch")
        self.assertEqual(result.response, "Tell me a time in minutes, such as remind me in 5 minutes.")


class ConversationMemoryTests(unittest.TestCase):
    def test_entries_survive_a_new_memory_instance(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memory.json"
            ConversationMemory(path).add("hello", "Hi there.")
            entries = ConversationMemory(path).load()
        self.assertEqual(entries[0]["input"], "hello")
        self.assertEqual(entries[0]["response"], "Hi there.")

    def test_invalid_memory_json_recovers_as_empty(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memory.json"
            path.write_text("{not valid json", encoding="utf-8")
            self.assertEqual(ConversationMemory(path).load(), [])

    def test_memory_limit_keeps_at_least_one_entry(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "memory.json"
            memory = ConversationMemory(path, limit=0)
            memory.add("hello", "Hi there.")
            self.assertEqual(len(memory.load()), 1)

    def test_memory_limit_retains_the_most_recent_entries(self) -> None:
        with TemporaryDirectory() as folder:
            memory = ConversationMemory(Path(folder) / "memory.json", limit=2)
            for value in ("first", "second", "third"):
                memory.add(value, f"reply to {value}")
            entries = memory.load()
        self.assertEqual([entry["input"] for entry in entries], ["second", "third"])

    def test_recent_context_returns_only_requested_number_of_turns(self) -> None:
        with TemporaryDirectory() as folder:
            memory = ConversationMemory(Path(folder) / "memory.json")
            memory.add("first", "one")
            memory.add("second", "two")
            memory.add("third", "three")
            context = memory.recent_context(count=2)
        self.assertEqual(context, "User: second\nJarvis: two\nUser: third\nJarvis: three")

    def test_empty_assistant_input_is_handled(self) -> None:
        with TemporaryDirectory() as folder, patch.dict(
            "os.environ",
            {
                "JARVIS_MEMORY_FILE": str(Path(folder) / "memory.json"),
                "JARVIS_PROFILE_FILE": str(Path(folder) / "profile.json"),
            },
        ):
            result = Jarvis().respond("   ")
        self.assertEqual(result.response, "Please say or type a command.")

    def test_user_profile_remembers_name_preferences_and_apps(self) -> None:
        with TemporaryDirectory() as folder:
            profile = UserProfile(Path(folder) / "profile.json")
            self.assertIn("remember", profile.remember("my name is Alex").lower())
            profile.remember("my favorite app is Spotify")
            profile.remember("I prefer short answers")
            saved = UserProfile(profile.path)
            details = saved.load()
        self.assertEqual(details["name"], "Alex")
        self.assertEqual(details["favorite_apps"], ["Spotify"])
        self.assertEqual(details["preferences"], ["short answers"])

    def test_user_profile_deduplicates_preferences_and_remembers_routines(self) -> None:
        with TemporaryDirectory() as folder:
            profile = UserProfile(Path(folder) / "profile.json")
            profile.remember("I prefer concise answers")
            profile.remember("  I   prefer concise answers. ")
            profile.remember("my routine is morning exercise")
            profile.remember("remember my routine morning exercise")
            details = profile.load()
        self.assertEqual(details["preferences"], ["concise answers"])
        self.assertEqual(details["routines"], ["morning exercise"])

    def test_profile_context_includes_all_remembered_detail_types(self) -> None:
        with TemporaryDirectory() as folder:
            profile = UserProfile(Path(folder) / "profile.json")
            profile.remember("my name is Alex")
            profile.remember("my favorite app is Spotify")
            profile.remember("I prefer short answers")
            profile.remember("my routine is morning exercise")
            context = profile.context()
        self.assertEqual(
            context,
            "User name: Alex\nFavorite apps: Spotify\nPreferences: short answers\nRoutines: morning exercise",
        )

    def test_unrecognized_profile_statement_is_not_saved(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / "profile.json"
            profile = UserProfile(path)
            self.assertIsNone(profile.remember("I had coffee today"))
            self.assertFalse(path.exists())

    def test_assistant_uses_ollama_for_unknown_commands_when_enabled(self) -> None:
        with TemporaryDirectory() as folder, patch.dict(
            "os.environ",
            {
                "JARVIS_MEMORY_FILE": str(Path(folder) / "memory.json"),
                "JARVIS_PROFILE_FILE": str(Path(folder) / "profile.json"),
                "JARVIS_USE_OLLAMA": "true",
            },
        ), patch.object(Jarvis, "_ask_ollama", return_value="A conversational answer.") as ask:
            assistant = Jarvis()
            result = assistant.respond("tell me something")
            saved = assistant.memory.load()
        ask.assert_called_once_with("tell me something")
        self.assertEqual(result.response, "A conversational answer.")
        self.assertEqual(saved[-1]["response"], "A conversational answer.")

    def test_assistant_keeps_builtin_fallback_when_ollama_is_disabled(self) -> None:
        with TemporaryDirectory() as folder, patch.dict(
            "os.environ",
            {
                "JARVIS_MEMORY_FILE": str(Path(folder) / "memory.json"),
                "JARVIS_PROFILE_FILE": str(Path(folder) / "profile.json"),
                "JARVIS_USE_OLLAMA": "false",
            },
        ), patch.object(Jarvis, "_ask_ollama") as ask:
            result = Jarvis().respond("tell me something")
        ask.assert_not_called()
        self.assertTrue(result.response.startswith("I can tell"))

    def test_assistant_reports_unavailable_media_controls_and_remembers_turn(self) -> None:
        with TemporaryDirectory() as folder, patch.dict(
            "os.environ",
            {
                "JARVIS_MEMORY_FILE": str(Path(folder) / "memory.json"),
                "JARVIS_PROFILE_FILE": str(Path(folder) / "profile.json"),
            },
        ), patch("jarvis.media.press_media_key", return_value=False):
            assistant = Jarvis()
            result = assistant.respond("pause music")
            saved = assistant.memory.load()
        self.assertEqual(result.response, "Media controls are available on Windows only.")
        self.assertEqual(result.media_action, "play_pause")
        self.assertEqual(saved[-1]["input"], "pause music")


class EnvironmentFileTests(unittest.TestCase):
    def test_load_env_file_ignores_comments_and_parses_quoted_values(self) -> None:
        with TemporaryDirectory() as folder:
            path = Path(folder) / ".env"
            path.write_text(
                "# comment\n\n API_URL = 'https://example.test/a=b' \nTOKEN=plain\ninvalid\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                load_env_file(path)
                self.assertEqual(os.environ["API_URL"], "https://example.test/a=b")
                self.assertEqual(os.environ["TOKEN"], "plain")

    def test_load_missing_env_file_leaves_environment_unchanged(self) -> None:
        with TemporaryDirectory() as folder, patch.dict(os.environ, {"KEEP": "value"}, clear=True):
            load_env_file(Path(folder) / "missing.env")
            self.assertEqual(dict(os.environ), {"KEEP": "value"})


class OllamaRequestTests(unittest.TestCase):
    def test_request_includes_profile_history_and_configured_model(self) -> None:
        with TemporaryDirectory() as folder, patch.dict(
            "os.environ",
            {
                "JARVIS_MEMORY_FILE": str(Path(folder) / "memory.json"),
                "JARVIS_PROFILE_FILE": str(Path(folder) / "profile.json"),
                "OLLAMA_MODEL": "test-model",
                "OLLAMA_TIMEOUT": "12",
                "OLLAMA_NUM_PREDICT": "64",
                "OLLAMA_KEEP_ALIVE": "2m",
            },
        ):
            assistant = Jarvis()
            assistant.profile.remember("my name is Alex")
            assistant.memory.add("hello", "Hi there.")
            response = MagicMock()
            response.__enter__.return_value = response
            response.read.return_value = b'{"response":"Hello, Alex."}'
            with patch("jarvis.assistant.request.urlopen", return_value=response) as urlopen:
                answer = assistant._ask_ollama("How are you?")
        self.assertEqual(answer, "Hello, Alex.")
        request_data = urlopen.call_args.args[0]
        payload = json.loads(request_data.data.decode())
        self.assertEqual(request_data.full_url, "http://localhost:11434/api/generate")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 12.0)
        self.assertEqual(payload["model"], "test-model")
        self.assertEqual(payload["keep_alive"], "2m")
        self.assertEqual(payload["options"], {"num_predict": 64})
        self.assertIn("User name: Alex", payload["prompt"])
        self.assertIn("User: hello\nJarvis: Hi there.", payload["prompt"])
        self.assertTrue(payload["prompt"].endswith("User: How are you?"))

    def test_invalid_ollama_json_returns_clear_error(self) -> None:
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b"{invalid"
        with patch("jarvis.assistant.request.urlopen", return_value=response):
            answer = Jarvis()._ask_ollama("hello")
        self.assertEqual(answer, "Ollama returned an invalid response.")


if __name__ == "__main__":
    unittest.main()
