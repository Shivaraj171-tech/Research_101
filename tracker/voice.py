"""Voice notes: record in Lumen, transcribe on the tablet with whisper.cpp, then pull out a summary and actions.

Everything stays on the tablet. Jobs are files in data/voice/: <id>.webm (audio), <id>.json (state and results).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

HOME = Path(os.environ.get("HOME", "~")).expanduser()
WHISPER = HOME / "whisper.cpp" / "build" / "bin" / "whisper-cli"
MODELS = [HOME / "models" / "ggml-base.en.bin", HOME / "models" / "ggml-tiny.en.bin"]
_lock = threading.Lock()          # one transcription at a time (the CPU is small)

ACTION_CUES = re.compile(r"\b(you should|you need to|need to|i will|i'll|we will|we'll|let's|let us|next week|next time|"
                         r"by (monday|tuesday|wednesday|thursday|friday|saturday|sunday|next|the end)|deadline|"
                         r"send me|try (to|and)|make sure|don't forget|action|follow up|to do)\b", re.I)


def ready() -> dict:
    model = next((m for m in MODELS if m.exists()), None)
    return {"whisper": WHISPER.exists(), "model": model.name if model else "", "ffmpeg": bool(shutil.which("ffmpeg"))}


def _save(d: Path, job: dict) -> None:
    tmp = d / f"{job['id']}.json.tmp"
    tmp.write_text(json.dumps(job), encoding="utf-8")
    tmp.replace(d / f"{job['id']}.json")


def get(d: Path, jid: str) -> dict:
    if not re.fullmatch(r"\d{8}-\d{6}", jid or ""):
        raise ValueError("bad id")
    p = d / f"{jid}.json"
    if not p.exists():
        raise ValueError("No such recording")
    return json.loads(p.read_text(encoding="utf-8"))


def start(d: Path, audio: bytes, meeting: int | None, summarise) -> dict:
    d.mkdir(parents=True, exist_ok=True)
    jid = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    (d / f"{jid}.webm").write_bytes(audio)
    job = {"id": jid, "meeting": meeting, "state": "queued", "step": "Waiting", "transcript": "", "summary": [],
           "actions": [], "seconds": 0, "error": "", "created": dt.datetime.now().isoformat(timespec="seconds")}
    _save(d, job)
    threading.Thread(target=_run, args=(d, job, summarise), daemon=True).start()
    return job


def _run(d: Path, job: dict, summarise) -> None:
    with _lock:
        try:
            r = ready()
            if not (r["whisper"] and r["model"] and r["ffmpeg"]):
                raise RuntimeError("The speech engine isn't installed yet on this tablet.")
            src, wav = d / f"{job['id']}.webm", d / f"{job['id']}.wav"
            job.update(state="working", step="Preparing the audio")
            _save(d, job)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ar", "16000", "-ac", "1", str(wav)],
                           check=True, timeout=600)
            job["seconds"] = round(wav.stat().st_size / 32000)
            job["step"] = f"Writing down what was said ({job['seconds'] // 60} min {job['seconds'] % 60} s of audio)"
            _save(d, job)
            model = next(m for m in MODELS if m.exists())
            out = d / job["id"]
            subprocess.run([str(WHISPER), "-m", str(model), "-f", str(wav), "-t", "6", "-otxt", "-of", str(out), "-np"],
                           check=True, timeout=4 * 3600, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            text = (d / f"{job['id']}.txt").read_text(encoding="utf-8", errors="replace")
            job["transcript"] = re.sub(r"\s*\n\s*", " ", text).strip()
            wav.unlink(missing_ok=True)
            job["step"] = "Finding the summary and actions"
            _save(d, job)
            job["summary"], job["actions"] = extract(job["transcript"], summarise)
            job.update(state="done", step="Done")
        except Exception as e:  # noqa: BLE001
            job.update(state="error", error=str(e) or e.__class__.__name__)
        _save(d, job)


def _sentences(t: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", t) if len(s.strip()) > 12]


def heuristic_actions(t: str) -> list[str]:
    out = []
    for s in _sentences(t):
        if ACTION_CUES.search(s) and s not in out:
            out.append(s[:200])
    return out[:12]


def extract(transcript: str, summarise) -> tuple[list[str], list[str]]:
    """Ask the on-device model for a summary and actions; fall back to cue words if it isn't available."""
    if not transcript:
        return [], []
    words = transcript.split()
    chunks = [" ".join(words[i:i + 1600]) for i in range(0, len(words), 1600)] or [transcript]
    summary, actions = [], []
    try:
        for c in chunks[:6]:
            reply = summarise(c)
            part = None
            for line in reply.splitlines():
                line = line.strip()
                if re.match(r"^(summary)\b", line, re.I):
                    part = "s"; continue
                if re.match(r"^(actions?|to-?do)\b", line, re.I):
                    part = "a"; continue
                item = re.sub(r"^[-*•\d.)\s]+", "", line).strip()
                if not item or item.lower() in ("none", "none.", "n/a"):
                    continue
                (summary if part == "s" else actions if part == "a" else summary).append(item)
        if not summary and not actions:
            raise RuntimeError("empty")
    except Exception:  # noqa: BLE001
        return [], heuristic_actions(transcript)
    seen, uniq = set(), []
    for a in actions:
        k = a.lower()[:60]
        if k not in seen:
            seen.add(k); uniq.append(a)
    return summary[:8], uniq[:12]


PROMPT = ("Below is an automatic transcript of a PhD student's meeting with their supervisor. It may contain errors.\n\n"
          "Transcript:\n\"\"\"{t}\"\"\"\n\n"
          "Write exactly two sections:\nSUMMARY:\n- 3 to 5 short bullet points of what was discussed or decided\n"
          "ACTIONS:\n- one line per concrete task someone agreed to do, with who and when if said\n"
          "If there are no tasks, write '- none' under ACTIONS. Use only what is in the transcript.")


def model_summariser(stream_answer):
    def run(chunk: str) -> str:
        msgs = [{"role": "system", "content": "You write short, accurate meeting notes."},
                {"role": "user", "content": PROMPT.format(t=chunk)}]
        return "".join(stream_answer(msgs, max_tokens=350))
    return run

