"""Hinata-inspired soft female text-to-speech engine for Lady Sunday on Windows."""

from __future__ import annotations

import html
import os
import queue
import subprocess
import threading


class FemaleVoice:
    """Speaks text aloud using Windows System.Speech tuned to a soft, gentle Hinata-like voice."""

    def __init__(self, enabled: bool = True, rate: int = 0) -> None:
        self.enabled = enabled and os.name == "nt"
        self.rate = rate
        self._queue: queue.Queue[str] = queue.Queue()
        self._worker: threading.Thread | None = None
        if self.enabled:
            self._worker = threading.Thread(target=self._run, daemon=True)
            self._worker.start()

    def speak(self, text: str) -> None:
        """Queue text to be spoken asynchronously."""
        clean = " ".join(text.strip().split())
        if not self.enabled or not clean:
            return
        self._queue.put(clean)

    def _run(self) -> None:
        while True:
            text = self._queue.get()
            try:
                self._speak_windows(text)
            except Exception:
                pass
            finally:
                self._queue.task_done()

    def _speak_windows(self, text: str) -> None:
        escaped_xml = html.escape(text)
        ssml = (
            "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>"
            "<prosody pitch='+22%' rate='0.93' volume='90'>"
            f"{escaped_xml}"
            "</prosody></speak>"
        )
        safe_ssml = ssml.replace("'", "''")
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            "try { $s.SelectVoice('Microsoft Zira Desktop') } "
            "catch { try { $s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Female) } catch {} }; "
            f"$s.Rate = {self.rate}; "
            f"$s.SpeakSsml('{safe_ssml}'); "
            "$s.Dispose()"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
