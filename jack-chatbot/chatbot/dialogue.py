"""Dialogue management: turns a user message into a structured reply.

The bot keeps two small pieces of memory per session:
  * ``stream``  - the course the user last talked about ("what about fees?" works)
  * ``pending`` - an intent that is waiting for a course ("Which course?" -> "MBA")
"""
from __future__ import annotations

import json
import random
import re
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .entities import STREAM_TOKEN, extract_streams
from .nlu import ROOT, IntentClassifier

COLLEGE_PATH = ROOT / "data" / "college.json"

# intents that need a course to be answered
COURSE_INTENTS = {"new_admission", "inform_fees", "inform_placements", "college_timings"}
CONFIDENCE_THRESHOLD = 0.35

TOPIC_LABELS = {
    "new_admission": "Admission",
    "inform_fees": "Fees",
    "inform_placements": "Placements",
    "college_timings": "Timings",
}


@dataclass
class Session:
    stream: str | None = None
    pending: str | None = None
    history: list[tuple[str, str]] = field(default_factory=list)


class SessionStore:
    """Small thread-safe in-memory store that forgets the oldest sessions."""

    def __init__(self, max_sessions: int = 2000):
        self._data: OrderedDict[str, Session] = OrderedDict()
        self._lock = threading.Lock()
        self._max = max_sessions

    def get(self, session_id: str) -> Session:
        with self._lock:
            session = self._data.pop(session_id, None) or Session()
            self._data[session_id] = session
            while len(self._data) > self._max:
                self._data.popitem(last=False)
            return session


class Bot:
    def __init__(self, classifier: IntentClassifier | None = None, college_path: Path = COLLEGE_PATH):
        self.nlu = classifier or IntentClassifier.load_or_train()
        data = json.loads(college_path.read_text(encoding="utf-8"))
        self.college: dict[str, Any] = data["college"]
        self.courses: dict[str, Any] = data["courses"]
        self.responses: dict[str, list[str]] = data["responses"]
        self.cards: dict[str, Any] = data["cards"]
        self.general_timings: dict[str, Any] = data["general_timings"]
        self.schools: list[dict[str, Any]] = data["schools"]
        self.featured: list[str] = data["featured"]
        self.sessions = SessionStore()
        self._rng = random.Random()

    # ---------- public API ----------
    def course_list(self) -> list[dict[str, Any]]:
        """Programs grouped by school, for the sidebar."""
        return [
            {"school": s["name"],
             "courses": [{"id": c, "code": self.courses[c]["code"], "name": self.courses[c]["name"]}
                         for c in s["courses"]]}
            for s in self.schools
        ]

    def reply(self, session_id: str, text: str) -> dict[str, Any]:
        session = self.sessions.get(session_id)
        masked, streams = extract_streams(text)
        prediction = self.nlu.predict(masked) if masked else None

        intent = prediction.intent if prediction else "fallback"
        confidence = prediction.confidence if prediction else 0.0

        # the user typed only course names, e.g. "mba" or "mba and bba"
        only_course = bool(streams) and not re.sub(
            rf"{STREAM_TOKEN}|\band\b|\bor\b|\bvs\b|[,&/]|\s", "", masked)
        if only_course:
            intent, confidence = (session.pending or "course_only"), 1.0
        elif confidence < CONFIDENCE_THRESHOLD:
            intent = "fallback"

        if streams:
            session.stream = streams[-1]

        result = self._respond(session, intent, streams)
        result.update(intent=intent, confidence=round(confidence, 3), stream=session.stream)
        session.history.append((text, intent))
        del session.history[:-20]
        return result

    # ---------- response building ----------
    def _respond(self, session: Session, intent: str, streams: list[str]) -> dict[str, Any]:
        if intent == "course_only":
            session.pending = None
            code = self.courses[session.stream]["code"]
            return self._reply([self._text(f"Sure, {code}. What would you like to know?")],
                               self._topic_chips(session.stream))

        if intent in COURSE_INTENTS:
            targets = streams or ([session.stream] if session.stream else [])
            if not targets and intent == "college_timings":
                # no course named: give the university-wide schedule
                session.pending = None
                g = self.general_timings
                card = {"type": "card", "title": self.college["name"], "heading": g["heading"],
                        "rows": g["rows"], "text": g["text"]}
                return self._reply([card], g["quick_replies"])
            if not targets:
                session.pending = intent
                return self._reply([self._text(self._pick("ask_stream"))], self._course_chips())
            session.pending = None
            messages = [self._course_card(intent, c) for c in targets]
            return self._reply(messages, self._topic_chips(targets[-1], exclude=intent))

        session.pending = None
        if intent in self.cards:  # hostel, mess, fests and the list of programs
            spec = self.cards[intent]
            card = {"type": "card", "title": spec.get("title", self.college["name"]),
                    "heading": spec["heading"], "rows": spec.get("rows", []),
                    "text": spec.get("text", ""), "layout": spec.get("layout", "table")}
            if intent == "list_courses":
                card["layout"] = "list"
                card["rows"] = [[s["name"], ", ".join(self.courses[c]["code"] for c in s["courses"])]
                                for s in self.schools]
                card["title"] = f'{len(self.courses)} programs in {len(self.schools)} schools'
            return self._reply([card], spec.get("quick_replies", []))

        key = intent if intent in self.responses else "fallback"
        text = self._pick(key).format(**self.college)
        chips = self._help_chips() if key in {"help", "greet", "intro", "fallback", "out_of_scope"} else []
        if key in {"entrance_exam", "question_paper_entrance", "calculate_distance"}:
            chips = self._topic_chips(session.stream) if session.stream else self._help_chips()
        return self._reply([self._text(text)], chips)

    def _course_card(self, intent: str, code: str) -> dict[str, Any]:
        c = self.courses[code]
        title = f'{c["code"]}, {c["name"]}'
        if intent == "new_admission":
            return {"type": "card", "title": title, "heading": "Admission", "text": c["admission"]}
        if intent == "inform_fees":
            return {"type": "card", "title": title, "heading": "Fees per year", "rows": list(c["fees"].items())}
        if intent == "inform_placements":
            return {"type": "card", "title": title, "heading": "Placements", "text": c["placements"]}
        card = {"type": "card", "title": title, "heading": "Timings", "rows": list(c["timings"].items())}
        if c.get("timing_note"):
            card["text"] = c["timing_note"]
        return card

    def _topic_chips(self, code: str, exclude: str | None = None) -> list[str]:
        label = self.courses[code]["code"]
        phrases = {
            "new_admission": f"Admission for {label}",
            "inform_fees": f"Fees for {label}",
            "inform_placements": f"Placements for {label}",
            "college_timings": f"Timings for {label}",
        }
        return [p for k, p in phrases.items() if k != exclude]

    def _course_chips(self) -> list[str]:
        """Popular programs only: with 17 programs, one chip each would be a wall of buttons."""
        return [self.courses[c]["code"] for c in self.featured] + ["Show all programs"]

    @staticmethod
    def _help_chips() -> list[str]:
        return ["Show all programs", "Hostel facilities", "Mess timings", "Which fests happen?"]

    def _pick(self, key: str) -> str:
        return self._rng.choice(self.responses[key])

    @staticmethod
    def _text(text: str) -> dict[str, Any]:
        return {"type": "text", "text": text}

    @staticmethod
    def _reply(messages: list[dict], quick_replies: list[str]) -> dict[str, Any]:
        return {"messages": messages, "quick_replies": quick_replies}
