"""Persistent memory for Lady Sunday (tasks, notes, and custom shortcuts)."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

DEFAULT_MEMORY: dict[str, Any] = {
    "tasks": [],
    "notes": [],
    "shortcuts": {
        "sunday repo": "https://github.com/Anwesh006/PROJECT-lady-SUNDAY.IO",
        "github": "https://github.com",
        "youtube": "https://www.youtube.com",
        "google": "https://www.google.com",
        "gmail": "https://mail.google.com",
        "chatgpt": "https://chat.openai.com",
        "gemini": "https://gemini.google.com",
    },
}


class MemoryStore:
    """Thread-safe-enough JSON-backed store for tasks, notes, and shortcuts."""

    def __init__(self, path: Path | str | None = None) -> None:
        base_dir = Path(__file__).resolve().parent.parent
        self.path = Path(path) if path else base_dir / "data" / "memory.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._save(DEFAULT_MEMORY)

    def _load(self) -> dict[str, Any]:
        try:
            with self.path.open("r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            data = {}
        merged = {
            "tasks": list(data.get("tasks", [])),
            "notes": list(data.get("notes", [])),
            "shortcuts": {**DEFAULT_MEMORY["shortcuts"], **data.get("shortcuts", {})},
        }
        return merged

    def _save(self, data: dict[str, Any]) -> None:
        with self.path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def get_tasks(self) -> list[dict[str, Any]]:
        return self._load()["tasks"]

    def add_task(self, title: str) -> dict[str, Any]:
        data = self._load()
        task = {
            "id": len(data["tasks"]) + 1,
            "title": title.strip(),
            "done": False,
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        data["tasks"].append(task)
        self._save(data)
        return task

    def complete_task(self, query: str) -> dict[str, Any] | None:
        data = self._load()
        q = query.strip().lower()
        for task in data["tasks"]:
            if not task["done"] and (str(task["id"]) == q or q in task["title"].lower()):
                task["done"] = True
                self._save(data)
                return task
        return None

    def delete_task(self, task_id: int) -> bool:
        data = self._load()
        before = len(data["tasks"])
        data["tasks"] = [t for t in data["tasks"] if t["id"] != task_id]
        if len(data["tasks"]) != before:
            self._save(data)
            return True
        return False

    def add_note(self, content: str) -> dict[str, Any]:
        data = self._load()
        note = {
            "id": len(data["notes"]) + 1,
            "content": content.strip(),
            "created_at": datetime.now().isoformat(timespec="seconds"),
        }
        data["notes"].append(note)
        self._save(data)
        return note

    def get_notes(self) -> list[dict[str, Any]]:
        return self._load()["notes"]

    def get_shortcuts(self) -> dict[str, str]:
        return self._load()["shortcuts"]

    def add_shortcut(self, name: str, url: str) -> None:
        data = self._load()
        data["shortcuts"][name.strip().lower()] = url.strip()
        self._save(data)
