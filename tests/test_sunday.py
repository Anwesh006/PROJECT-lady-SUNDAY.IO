"""Unit tests for Lady Sunday assistant."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

from sunday.actions import ActionExecutor
from sunday.brain import SundayBrain
from sunday.memory import MemoryStore
from sunday.server import create_server
from sunday.voice import FemaleVoice


class TestSundayBrain(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.memory = MemoryStore(Path(self.tmp.name) / "memory.json")
        self.actions = ActionExecutor(dry_run=True)
        self.brain = SundayBrain(memory=self.memory, actions=self.actions)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_wake_word_exact(self) -> None:
        reply = self.brain.process("hey sunday")
        self.assertTrue(reply.woke_up)
        self.assertEqual(reply.text, "Wassap sensei")
        self.assertEqual(reply.action, "wake")

    def test_wake_word_with_punctuation_and_casing(self) -> None:
        reply = self.brain.process("Hey, Sunday!")
        self.assertTrue(reply.woke_up)
        self.assertEqual(reply.text, "Wassap sensei")

    def test_wake_word_chained_with_command(self) -> None:
        reply = self.brain.process("hey sunday open youtube")
        self.assertTrue(reply.woke_up)
        self.assertTrue(reply.text.startswith("Wassap sensei!"))
        self.assertEqual(reply.action, "open_url")
        self.assertEqual(reply.target, "https://www.youtube.com")

    def test_open_direct_url(self) -> None:
        reply = self.brain.process("https://example.com/docs")
        self.assertEqual(reply.action, "open_url")
        self.assertEqual(reply.target, "https://example.com/docs")

    def test_open_domain_without_scheme(self) -> None:
        reply = self.brain.process("open openai.com")
        self.assertEqual(reply.action, "open_url")
        self.assertEqual(reply.target, "https://openai.com")

    def test_open_app_alias(self) -> None:
        reply = self.brain.process("open notepad")
        self.assertEqual(reply.action, "open_app")
        self.assertEqual(reply.target, "notepad.exe")

    def test_search_google_and_youtube(self) -> None:
        g = self.brain.process("search python tutorials")
        self.assertEqual(g.action, "search")
        self.assertIn("google.com/search?q=python+tutorials", g.target)

        y = self.brain.process("youtube lofi beats")
        self.assertEqual(y.action, "search")
        self.assertIn("youtube.com/results?search_query=lofi+beats", y.target)

    def test_tasks_and_notes_persistence(self) -> None:
        add_res = self.brain.process("add task Build Lady Sunday")
        self.assertEqual(add_res.action, "task_add")

        list_res = self.brain.process("show tasks")
        self.assertIn("Build Lady Sunday", list_res.text)

        done_res = self.brain.process("complete task 1")
        self.assertTrue(done_res.ok)
        self.assertEqual(done_res.action, "task_done")

        note_res = self.brain.process("remember my favorite color is purple")
        self.assertEqual(note_res.action, "note_add")
        notes_list = self.brain.process("show notes")
        self.assertIn("purple", notes_list.text)

    def test_female_identity(self) -> None:
        self.assertEqual(self.brain.gender, "female")
        reply = self.brain.process("who are you")
        self.assertIn("female", reply.text.lower())
        self.assertIn("sensei", reply.text.lower())


class TestSundayServer(unittest.TestCase):
    def test_health_and_command_endpoint(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        try:
            brain = SundayBrain(
                memory=MemoryStore(Path(tmp.name) / "memory.json"),
                actions=ActionExecutor(dry_run=True),
            )
            server = create_server(
                host="127.0.0.1",
                port=0,
                brain=brain,
                voice=FemaleVoice(enabled=False),
            )
            port = server.server_address[1]
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health") as resp:
                    health = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(health["name"], "Sunday")
                self.assertEqual(health["gender"], "female")

                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/command",
                    data=json.dumps({"command": "hey sunday", "speak": False}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(data["reply"], "Wassap sensei")
                self.assertTrue(data["woke_up"])
            finally:
                server.shutdown()
                server.server_close()
        finally:
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
