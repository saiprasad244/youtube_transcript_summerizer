# YouTube Transcript Summarizer

A small Flask app that fetches an English YouTube transcript and creates a concise extractive summary.

## Features

- Accepts a YouTube URL or video ID
- Supports normal, short, embedded, and `youtu.be` links
- Fetches English captions with `youtube-transcript-api`
- Summarizes transcript text without requiring an API key
- Shows the full transcript for review

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Then open `http://127.0.0.1:5000`.

## Notes

Some videos disable transcripts or do not provide English captions. Those videos cannot be summarized by this version.
