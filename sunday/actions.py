"""System, browser, and application actions for Lady Sunday."""

from __future__ import annotations

import os
import re
import subprocess
import urllib.parse
import webbrowser
from dataclasses import dataclass
from typing import Callable

APP_ALIASES: dict[str, str] = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "calc": "calc.exe",
    "paint": "mspaint.exe",
    "cmd": "cmd.exe",
    "command prompt": "cmd.exe",
    "terminal": "wt.exe",
    "powershell": "powershell.exe",
    "explorer": "explorer.exe",
    "file explorer": "explorer.exe",
    "files": "explorer.exe",
    "task manager": "taskmgr.exe",
    "settings": "ms-settings:",
    "control panel": "control.exe",
    "edge": "msedge.exe",
    "chrome": "chrome.exe",
    "google chrome": "chrome.exe",
    "firefox": "firefox.exe",
    "vs code": "code",
    "vscode": "code",
    "code": "code",
    "spotify": "spotify:",
    "discord": "discord:",
}

DOMAIN_TLDS = (".com", ".org", ".net", ".io", ".ai", ".dev", ".co", ".edu", ".gov", ".in", ".app")


@dataclass
class ActionResult:
    ok: bool
    message: str
    action_type: str = "none"
    target: str = ""


class ActionExecutor:
    """Executes links, searches, Windows apps, and system tasks."""

    def __init__(self, dry_run: bool = False) -> None:
        self.dry_run = dry_run

    def open_url(self, url: str) -> ActionResult:
        normalized = url.strip()
        if not re.match(r"^https?://", normalized, re.IGNORECASE):
            normalized = f"https://{normalized}"
        if not self.dry_run:
            webbrowser.open(normalized)
        return ActionResult(
            ok=True,
            message=f"Opening {normalized} for you, sensei.",
            action_type="open_url",
            target=normalized,
        )

    def search_web(self, query: str, engine: str = "google") -> ActionResult:
        encoded = urllib.parse.quote_plus(query.strip())
        if engine == "youtube":
            url = f"https://www.youtube.com/results?search_query={encoded}"
            label = "YouTube"
        else:
            url = f"https://www.google.com/search?q={encoded}"
            label = "Google"
        if not self.dry_run:
            webbrowser.open(url)
        return ActionResult(
            ok=True,
            message=f"Searching {label} for '{query.strip()}', sensei.",
            action_type="search",
            target=url,
        )

    def open_app_or_target(self, target: str) -> ActionResult:
        key = target.strip().lower()
        resolved = APP_ALIASES.get(key, target.strip())
        if not self.dry_run:
            try:
                if os.name == "nt":
                    subprocess.Popen(
                        ["powershell", "-NoProfile", "-Command", f"Start-Process '{resolved}'"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                else:
                    subprocess.Popen([resolved], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except OSError as exc:
                return ActionResult(
                    ok=False,
                    message=f"I couldn't open '{target}', sensei: {exc}",
                    action_type="open_app",
                    target=resolved,
                )
        return ActionResult(
            ok=True,
            message=f"Launching {target.strip()}, sensei.",
            action_type="open_app",
            target=resolved,
        )

    def adjust_volume(self, mode: str) -> ActionResult:
        # Windows virtual key codes via WScript.Shell SendKeys: 173=Mute, 174=VolDown, 175=VolUp
        char_map = {
            "mute": "[char]173",
            "unmute": "[char]173",
            "up": "[char]175",
            "down": "[char]174",
        }
        key_expr = char_map.get(mode)
        if not key_expr:
            return ActionResult(False, "Unknown volume command, sensei.", "volume", mode)
        if not self.dry_run and os.name == "nt":
            repeat = 5 if mode in ("up", "down") else 1
            ps = (
                "$w = New-Object -ComObject WScript.Shell; "
                f"1..{repeat} | ForEach-Object {{ $w.SendKeys({key_expr}) }}"
            )
            subprocess.run(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        return ActionResult(
            ok=True,
            message=f"Volume {mode}, sensei.",
            action_type="volume",
            target=mode,
        )

    def lock_screen(self) -> ActionResult:
        if not self.dry_run and os.name == "nt":
            subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"])
        return ActionResult(True, "Locking your screen now, sensei.", "lock", "workstation")

    def run_shell_command(self, command: str) -> ActionResult:
        if not self.dry_run:
            try:
                proc = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", command],
                    capture_output=True,
                    text=True,
                    timeout=15,
                )
                out = (proc.stdout or proc.stderr or "").strip()
                snippet = out[:400] if out else "Done with no output."
                return ActionResult(
                    ok=proc.returncode == 0,
                    message=f"Executed `{command}`, sensei:\n{snippet}",
                    action_type="shell",
                    target=command,
                )
            except Exception as exc:
                return ActionResult(False, f"Command failed, sensei: {exc}", "shell", command)
        return ActionResult(True, f"Executed `{command}`, sensei.", "shell", command)

    def get_battery_status(self) -> ActionResult:
        if self.dry_run or os.name != "nt":
            return ActionResult(True, "System power looks good, sensei.", "battery", "")
        ps = (
            "$b = Get-CimInstance -ClassName Win32_Battery -ErrorAction SilentlyContinue; "
            "if ($b) { \"$($b.EstimatedChargeRemaining)% (status $($b.BatteryStatus))\" } "
            "else { 'Desktop / AC power (no battery detected)' }"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
            check=False,
        )
        info = proc.stdout.strip() or "Unable to read battery status"
        return ActionResult(True, f"Power status: {info}, sensei.", "battery", info)

    @staticmethod
    def looks_like_url(text: str) -> bool:
        t = text.strip().lower()
        if t.startswith(("http://", "https://", "www.")):
            return True
        if " " not in t and any(t.endswith(tld) or f"{tld}/" in t for tld in DOMAIN_TLDS):
            return True
        return False
