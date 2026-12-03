"""Web server.  Run:  python app.py   then open http://localhost:5000"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from chatbot.dialogue import Bot

ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "logs"
MAX_MESSAGE_LENGTH = 500

app = Flask(__name__, static_folder=str(ROOT / "static"), static_url_path="/static")
bot = Bot()


def log_unanswered(session_id: str, text: str, result: dict) -> None:
    """Keep messages the bot could not answer, so they can be added to the dataset."""
    if result["intent"] not in {"fallback", "out_of_scope"}:
        return
    try:
        LOG_DIR.mkdir(exist_ok=True)
        entry = {"time": int(time.time()), "text": text, "intent": result["intent"],
                 "confidence": result["confidence"]}
        with (LOG_DIR / "unanswered.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass  # logging must never break the chat


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/health")
def health():
    return jsonify(status="ok")


@app.get("/api/info")
def info():
    return jsonify(college=bot.college["name"], courses=bot.course_list())


@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Send a JSON body like {\"message\": \"hi\"}."), 400
    text = str(payload.get("message", "")).strip()
    if not text:
        return jsonify(error="Message is empty."), 400
    if len(text) > MAX_MESSAGE_LENGTH:
        return jsonify(error=f"Message is longer than {MAX_MESSAGE_LENGTH} characters."), 400
    session_id = re.sub(r"[^A-Za-z0-9_-]", "", str(payload.get("session_id", "")))[:64] or "anonymous"

    result = bot.reply(session_id, text)
    log_unanswered(session_id, text, result)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
