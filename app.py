from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

import requests
from flask import Flask, render_template, request
from youtube_transcript_api import NoTranscriptFound, TranscriptsDisabled, YouTubeTranscriptApi


app = Flask(__name__)


STOP_WORDS = {
    "a",
    "about",
    "after",
    "again",
    "all",
    "also",
    "am",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "be",
    "because",
    "been",
    "but",
    "by",
    "can",
    "could",
    "did",
    "do",
    "does",
    "for",
    "from",
    "had",
    "has",
    "have",
    "he",
    "her",
    "here",
    "him",
    "his",
    "how",
    "i",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "just",
    "like",
    "me",
    "more",
    "my",
    "no",
    "not",
    "of",
    "on",
    "or",
    "our",
    "out",
    "so",
    "than",
    "that",
    "the",
    "their",
    "them",
    "then",
    "there",
    "these",
    "they",
    "this",
    "to",
    "up",
    "was",
    "we",
    "were",
    "what",
    "when",
    "where",
    "which",
    "who",
    "will",
    "with",
    "would",
    "you",
    "your",
}


@dataclass(frozen=True)
class SummaryResult:
    video_id: str
    summary: list[str]
    transcript: str
    word_count: int


def extract_video_id(value: str) -> str:
    value = value.strip()
    if re.fullmatch(r"[\w-]{11}", value):
        return value

    parsed = urlparse(value)
    host = parsed.netloc.lower()

    if "youtu.be" in host:
        candidate = parsed.path.strip("/").split("/")[0]
        if re.fullmatch(r"[\w-]{11}", candidate):
            return candidate

    if "youtube.com" in host:
        if parsed.path == "/watch":
            candidate = parse_qs(parsed.query).get("v", [""])[0]
            if re.fullmatch(r"[\w-]{11}", candidate):
                return candidate

        match = re.search(r"/(?:embed|shorts)/([\w-]{11})", parsed.path)
        if match:
            return match.group(1)

    raise ValueError("Enter a valid YouTube URL or 11-character video ID.")


def fetch_transcript(video_id: str) -> str:
    transcript = YouTubeTranscriptApi().fetch(video_id, languages=["en"])
    return " ".join(item.text.replace("\n", " ") for item in transcript)


def split_sentences(text: str) -> list[str]:
    raw_sentences = re.split(r"(?<=[.!?])\s+", text)
    sentences = []

    for sentence in raw_sentences:
        words = sentence.strip().split()
        if len(words) < 5:
            continue

        if len(words) <= 60:
            sentences.append(" ".join(words))
            continue

        for start in range(0, len(words), 45):
            chunk = words[start : start + 45]
            if len(chunk) >= 8:
                sentences.append(" ".join(chunk))

    return sentences


def tokenize(text: str) -> list[str]:
    return [
        word
        for word in re.findall(r"[a-zA-Z][a-zA-Z']+", text.lower())
        if word not in STOP_WORDS and len(word) > 2
    ]


def sentence_score(sentence: str, frequencies: Counter[str]) -> float:
    words = tokenize(sentence)
    if not words:
        return 0
    return sum(frequencies[word] for word in words) / math.sqrt(len(words))


def summarize(text: str, max_sentences: int = 5) -> list[str]:
    sentences = split_sentences(text)
    if not sentences:
        return [text[:500].strip()] if text else []

    frequencies = Counter(tokenize(text))
    if not frequencies:
        return sentences[:max_sentences]

    ranked = sorted(
        enumerate(sentences),
        key=lambda item: sentence_score(item[1], frequencies),
        reverse=True,
    )
    selected_indexes = sorted(index for index, _ in ranked[:max_sentences])
    return [sentences[index] for index in selected_indexes]


def summarize_video(video_url: str, max_sentences: int) -> SummaryResult:
    video_id = extract_video_id(video_url)
    transcript = fetch_transcript(video_id)
    return SummaryResult(
        video_id=video_id,
        summary=summarize(transcript, max_sentences=max_sentences),
        transcript=transcript,
        word_count=len(transcript.split()),
    )


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None
    video_url = ""
    max_sentences = 5

    if request.method == "POST":
        video_url = request.form.get("video_url", "")
        max_sentences = int(request.form.get("max_sentences", 5))

        try:
            result = summarize_video(video_url, max_sentences)
        except ValueError as exc:
            error = str(exc)
        except (NoTranscriptFound, TranscriptsDisabled):
            error = "No English transcript is available for this video."
        except requests.RequestException:
            error = (
                "Could not reach YouTube to fetch the transcript. "
                "Check your internet connection, firewall, VPN, or sandbox permissions."
            )
        except Exception as exc:  # noqa: BLE001
            error = f"Could not summarize this video: {exc}"

    return render_template(
        "index.html",
        error=error,
        max_sentences=max_sentences,
        result=result,
        video_url=video_url,
    )


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
