"""Entry point for Lady Sunday (web server + interactive CLI)."""

from __future__ import annotations

import argparse
import threading
import webbrowser

from sunday.brain import SundayBrain
from sunday.server import create_server
from sunday.voice import FemaleVoice


def run_cli(speak: bool = True) -> None:
    brain = SundayBrain()
    voice = FemaleVoice(enabled=speak)
    print('Lady Sunday CLI ready. Say/type "Hey Sunday" or "exit" to quit.')
    while True:
        try:
            text = input("\nSensei > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSee you later, sensei!")
            break
        if text.lower() in ("exit", "quit", "bye"):
            bye = "See you later, sensei!"
            print(f"Sunday > {bye}")
            voice.speak(bye)
            break
        reply = brain.process(text)
        print(f"Sunday > {reply.text}")
        voice.speak(reply.text)


def run_server(host: str, port: int, open_browser: bool, speak: bool) -> None:
    voice = FemaleVoice(enabled=speak)
    server = create_server(host=host, port=port, voice=voice)
    url = f"http://{host}:{port}"
    print(f"Lady Sunday is online at {url} (Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Lady Sunday, sensei.")
        server.shutdown()


def main() -> None:
    parser = argparse.ArgumentParser(description="Lady Sunday — Personal Female AI Assistant")
    parser.add_argument("--cli", action="store_true", help="Run in terminal CLI mode")
    parser.add_argument("--host", default="127.0.0.1", help="Server host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Server port (default: 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    parser.add_argument("--no-voice", action="store_true", help="Disable Windows TTS output")
    args = parser.parse_args()

    if args.cli:
        run_cli(speak=not args.no_voice)
    else:
        run_server(
            host=args.host,
            port=args.port,
            open_browser=not args.no_browser,
            speak=not args.no_voice,
        )


if __name__ == "__main__":
    main()
