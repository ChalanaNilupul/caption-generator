# Caption Studio
Windows: install Python 3.11 and FFmpeg (winget install Gyan.FFmpeg), then reopen PowerShell in this folder.

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000

Open http://127.0.0.1:8000. First transcription downloads Whisper base. Videos remain in media/; delete manually when finished. Use MP4 input for best browser compatibility. This MVP uses vanilla JS rather than React, and supports grouped captions but not karaoke highlighting. Preview and ASS rendering may differ in font metrics and aspect ratio. Not intended for public hosting.
