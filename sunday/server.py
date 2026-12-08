"""Local HTTP server for Lady Sunday web UI and API."""

from __future__ import annotations

import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .brain import SundayBrain
from .voice import FemaleVoice

WEB_DIR = Path(__file__).resolve().parent.parent / "web"


class SundayHandler(BaseHTTPRequestHandler):
    """HTTP handler for Lady Sunday static UI and JSON API."""

    brain: SundayBrain
    voice: FemaleVoice

    def log_message(self, format: str, *args: Any) -> None:
        # Keep console output clean
        return

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        return json.loads(raw.decode("utf-8"))

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok", "name": "Sunday", "gender": "female"})
            return
        if path == "/api/tasks":
            self._send_json(
                HTTPStatus.OK,
                {
                    "tasks": self.brain.memory.get_tasks(),
                    "notes": self.brain.memory.get_notes(),
                },
            )
            return

        rel = "index.html" if path == "/" else path.lstrip("/")
        target = (WEB_DIR / rel).resolve()
        if not str(target).startswith(str(WEB_DIR.resolve())) or not target.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
            return

        ctype, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype or "application/octet-stream")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        try:
            body = self._read_json()
        except (ValueError, json.JSONDecodeError):
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON"})
            return

        if path == "/api/command":
            command = str(body.get("command", "")).strip()
            speak_aloud = bool(body.get("speak", True))
            reply = self.brain.process(command)
            if speak_aloud:
                self.voice.speak(reply.text)
            self._send_json(HTTPStatus.OK, reply.to_dict())
            return

        if path == "/api/tasks":
            op = body.get("op", "add")
            if op == "add" and body.get("title"):
                task = self.brain.memory.add_task(str(body["title"]))
                self._send_json(HTTPStatus.OK, {"task": task})
                return
            if op == "complete" and body.get("query") is not None:
                task = self.brain.memory.complete_task(str(body["query"]))
                self._send_json(HTTPStatus.OK, {"task": task})
                return
            if op == "delete" and body.get("id") is not None:
                ok = self.brain.memory.delete_task(int(body["id"]))
                self._send_json(HTTPStatus.OK, {"deleted": ok})
                return
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Unsupported task operation"})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Not found"})


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    brain: SundayBrain | None = None,
    voice: FemaleVoice | None = None,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer for Lady Sunday."""
    active_brain = brain or SundayBrain()
    active_voice = voice or FemaleVoice(enabled=True)

    class BoundHandler(SundayHandler):
        pass

    BoundHandler.brain = active_brain
    BoundHandler.voice = active_voice
    return ThreadingHTTPServer((host, port), BoundHandler)
