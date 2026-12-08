"""Core conversational brain and intent router for Lady Sunday."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .actions import APP_ALIASES, ActionExecutor, ActionResult
from .memory import MemoryStore

WAKE_PATTERN = re.compile(r"^\s*hey[\s,]+sunday[!?.]*\s*(.*)$", re.IGNORECASE)


@dataclass
class AssistantReply:
    text: str
    woke_up: bool = False
    action: str = "chat"
    target: str = ""
    ok: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "reply": self.text,
            "woke_up": self.woke_up,
            "action": self.action,
            "target": self.target,
            "ok": self.ok,
        }


class SundayBrain:
    """Lady Sunday - personal female AI assistant for sensei."""

    name = "Sunday"
    gender = "female"
    wake_greeting = "Wassap sensei"

    def __init__(
        self,
        memory: MemoryStore | None = None,
        actions: ActionExecutor | None = None,
    ) -> None:
        self.memory = memory or MemoryStore()
        self.actions = actions or ActionExecutor()

    def process(self, raw_input: str) -> AssistantReply:
        text = raw_input.strip()
        if not text:
            return AssistantReply("I'm listening, sensei. Tell me what you need.")

        wake_match = WAKE_PATTERN.match(text)
        woke_up = False
        if wake_match:
            woke_up = True
            remainder = wake_match.group(1).strip()
            if not remainder:
                return AssistantReply(
                    text=self.wake_greeting,
                    woke_up=True,
                    action="wake",
                )
            sub = self._route_intent(remainder)
            return AssistantReply(
                text=f"{self.wake_greeting}! {sub.text}",
                woke_up=True,
                action=sub.action,
                target=sub.target,
                ok=sub.ok,
            )

        return self._route_intent(text)

    def _route_intent(self, text: str) -> AssistantReply:
        lower = text.lower().strip()

        # 1. Direct URL pasted
        if self.actions.looks_like_url(text):
            res = self.actions.open_url(text)
            return self._from_action(res)

        # 2. Save custom shortcut: "save shortcut <name> as <url>"
        shortcut_match = re.match(
            r"^(?:save|add)\s+shortcut\s+(.+?)\s+(?:as|to)\s+(\S+)$",
            text,
            re.IGNORECASE,
        )
        if shortcut_match:
            name, url = shortcut_match.group(1), shortcut_match.group(2)
            self.memory.add_shortcut(name, url)
            return AssistantReply(
                f"Saved shortcut '{name.strip()}' -> {url.strip()}, sensei.",
                action="shortcut",
                target=url.strip(),
            )

        # 3. Open / launch / go to / visit
        open_match = re.match(
            r"^(?:open|launch|start|go to|visit)\s+(.+)$",
            text,
            re.IGNORECASE,
        )
        if open_match:
            target = open_match.group(1).strip()
            return self._handle_open(target)

        # 4. Search YouTube or Google
        yt_match = re.match(
            r"^(?:search\s+youtube\s+(?:for\s+)?|youtube\s+)(.+)$",
            text,
            re.IGNORECASE,
        )
        if yt_match:
            res = self.actions.search_web(yt_match.group(1), engine="youtube")
            return self._from_action(res)

        search_match = re.match(
            r"^(?:search(?:\s+google)?(?:\s+for)?|google|look up)\s+(.+)$",
            text,
            re.IGNORECASE,
        )
        if search_match:
            res = self.actions.search_web(search_match.group(1), engine="google")
            return self._from_action(res)

        # 5. Tasks / To-Do
        add_task_match = re.match(
            r"^(?:add\s+task|new\s+task|remind\s+me\s+to|todo)\s+(.+)$",
            text,
            re.IGNORECASE,
        )
        if add_task_match:
            task = self.memory.add_task(add_task_match.group(1))
            return AssistantReply(
                f"Got it, sensei! Added task #{task['id']}: {task['title']}.",
                action="task_add",
                target=str(task["id"]),
            )

        if re.match(r"^(?:show|list|view|my)\s+tasks?$", lower) or lower == "tasks":
            tasks = self.memory.get_tasks()
            if not tasks:
                return AssistantReply("Your task list is empty, sensei.", action="task_list")
            lines = [
                f"{'[x]' if t['done'] else '[ ]'} #{t['id']} {t['title']}"
                for t in tasks
            ]
            return AssistantReply(
                "Here are your tasks, sensei:\n" + "\n".join(lines),
                action="task_list",
            )

        done_match = re.match(
            r"^(?:complete|finish|done)\s+(?:task\s+)?(.+)$",
            text,
            re.IGNORECASE,
        )
        if done_match:
            task = self.memory.complete_task(done_match.group(1))
            if task:
                return AssistantReply(
                    f"Nice work, sensei! Marked task #{task['id']} ({task['title']}) as done.",
                    action="task_done",
                    target=str(task["id"]),
                )
            return AssistantReply(
                f"I couldn't find an open task matching '{done_match.group(1)}', sensei.",
                action="task_done",
                ok=False,
            )

        # 6. Notes / Memory
        note_match = re.match(r"^(?:remember(?:\s+that)?|note(?:\s+that)?)\s+(.+)$", text, re.IGNORECASE)
        if note_match:
            note = self.memory.add_note(note_match.group(1))
            return AssistantReply(
                f"I'll remember that, sensei: \"{note['content']}\".",
                action="note_add",
                target=str(note["id"]),
            )

        if re.match(r"^(?:show\s+notes|my\s+notes|what\s+do\s+you\s+remember)$", lower):
            notes = self.memory.get_notes()
            if not notes:
                return AssistantReply("I don't have any saved notes yet, sensei.", action="note_list")
            lines = [f"- {n['content']}" for n in notes]
            return AssistantReply(
                "Here is what I remember, sensei:\n" + "\n".join(lines),
                action="note_list",
            )

        # 7. Time & Date
        if any(p in lower for p in ("what time", "current time", "tell me the time")) or lower == "time":
            now = datetime.now().strftime("%I:%M %p").lstrip("0")
            return AssistantReply(f"It's {now}, sensei.", action="time")

        if any(p in lower for p in ("what date", "what's the date", "today's date")) or lower == "date":
            today = datetime.now().strftime("%A, %B %d, %Y")
            return AssistantReply(f"Today is {today}, sensei.", action="date")

        # 8. Volume & System controls
        if lower in ("mute", "mute volume", "mute audio"):
            return self._from_action(self.actions.adjust_volume("mute"))
        if lower in ("unmute", "unmute volume", "unmute audio"):
            return self._from_action(self.actions.adjust_volume("unmute"))
        if any(p in lower for p in ("volume up", "turn up volume", "louder")):
            return self._from_action(self.actions.adjust_volume("up"))
        if any(p in lower for p in ("volume down", "turn down volume", "quieter")):
            return self._from_action(self.actions.adjust_volume("down"))
        if "battery" in lower or "power status" in lower:
            return self._from_action(self.actions.get_battery_status())
        if lower in ("lock screen", "lock pc", "lock computer"):
            return self._from_action(self.actions.lock_screen())

        # 9. Shell command
        run_match = re.match(r"^(?:run|execute)\s+(.+)$", text, re.IGNORECASE)
        if run_match:
            return self._from_action(self.actions.run_shell_command(run_match.group(1)))

        # 10. Personality / Help / Optional Gemini LLM
        if any(p in lower for p in ("who are you", "your name", "introduce yourself")):
            return AssistantReply(
                "I'm Lady Sunday, your personal female AI assistant, sensei! "
                "Say 'Hey Sunday' anytime and I'll wake right up to open links, run tasks, manage your to-dos, and help you out.",
                action="chat",
            )

        if lower in ("help", "what can you do", "commands"):
            return AssistantReply(
                "Here's what I can do for you, sensei:\n"
                "- Say 'Hey Sunday' to wake me up ('Wassap sensei')\n"
                "- Open any link or site: 'open youtube', 'open github.com'\n"
                "- Search the web: 'search <query>' or 'youtube <query>'\n"
                "- Launch apps: 'open notepad', 'open calculator', 'open vscode'\n"
                "- Manage tasks & notes: 'add task ...', 'show tasks', 'complete task ...', 'remember ...'\n"
                "- System controls: 'time', 'date', 'battery', 'volume up/down/mute', 'run <command>'",
                action="help",
            )

        if any(p in lower for p in ("thank you", "thanks", "arigato")):
            return AssistantReply("Anytime, sensei! Always here for you.", action="chat")

        if any(p in lower for p in ("how are you", "how's it going")):
            return AssistantReply(
                "Feeling sharp and ready to help, sensei! What are we working on?",
                action="chat",
            )

        # Optional Gemini API fallback if GEMINI_API_KEY is set
        llm_reply = self._ask_gemini_if_configured(text)
        if llm_reply:
            return AssistantReply(llm_reply, action="llm")

        return AssistantReply(
            f"I heard '{text}', sensei. Try 'open <link/app>', 'search <topic>', 'add task <item>', or 'help' to see everything I can do!",
            action="chat",
        )

    def _handle_open(self, target: str) -> AssistantReply:
        key = target.lower().strip()
        shortcuts = self.memory.get_shortcuts()
        if key in shortcuts:
            return self._from_action(self.actions.open_url(shortcuts[key]))
        if self.actions.looks_like_url(target):
            return self._from_action(self.actions.open_url(target))
        if key in APP_ALIASES:
            return self._from_action(self.actions.open_app_or_target(target))
        # If it looks like a single website name (e.g. "open reddit"), open https://<name>.com
        if " " not in key and "." not in key and key.isalnum():
            return self._from_action(self.actions.open_url(f"https://www.{key}.com"))
        return self._from_action(self.actions.open_app_or_target(target))

    @staticmethod
    def _from_action(res: ActionResult) -> AssistantReply:
        return AssistantReply(
            text=res.message,
            action=res.action_type,
            target=res.target,
            ok=res.ok,
        )

    def _ask_gemini_if_configured(self, prompt: str) -> str | None:
        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key:
            return None
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={api_key}"
        )
        payload = {
            "system_instruction": {
                "parts": [
                    {
                        "text": (
                            "You are Lady Sunday, a cheerful, capable female personal AI assistant. "
                            "Always address the user as 'sensei' and keep replies concise and helpful."
                        )
                    }
                ]
            },
            "contents": [{"parts": [{"text": prompt}]}],
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError):
            return None
