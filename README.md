# PROJECT-lady-SUNDAY.IO

**Lady Sunday** — your personal female AI assistant that wakes up to `"Hey Sunday"` with `"Wassap sensei"`, opens any link or app, manages tasks & notes, and runs commands for you.

## Features
- **Wake Word**: Say or type `"Hey Sunday"` → she wakes up and replies `"Wassap sensei"` (with female voice synthesis).
- **Open Any Link or Website**: `"open youtube"`, `"open github.com"`, `"open https://..."`, or paste any URL directly.
- **Web Search**: `"search <topic>"` or `"youtube <topic>"`.
- **Launch Apps & System Tasks**: `"open notepad"`, `"open calculator"`, `"open vscode"`, `"battery"`, `"volume up/down/mute"`, `"lock screen"`, `"run <command>"`.
- **Tasks & Memory**: `"add task ..."`, `"show tasks"`, `"complete task ..."`, `"remember ..."`, `"show notes"`.
- **Two Voice Modes**:
  - Browser Web Speech API (`Start Voice ("Hey Sunday")` button in the web UI)
  - Windows native background voice listener (`sunday/wake_listener.ps1`)
- **Optional Gemini AI**: Set `GEMINI_API_KEY` in your environment for open-ended AI chat.

## Quick Start
Double-click `start_sunday.bat`, or run from terminal:

```powershell
python sunday.py
```

For terminal CLI mode:

```powershell
python sunday.py --cli
```
