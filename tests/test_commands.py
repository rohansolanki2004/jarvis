import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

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


if __name__ == "__main__":
    unittest.main()
