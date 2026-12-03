"""Run with:  python -m pytest -q"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chatbot.dialogue import Bot  # noqa: E402
from chatbot.entities import extract_streams  # noqa: E402
from chatbot.nlu import IntentClassifier  # noqa: E402


@pytest.fixture(scope="module")
def bot():
    return Bot(IntentClassifier.train())


# ---- entities ----
@pytest.mark.parametrize("text,codes", [
    ("fees for MBA", ["mba"]),
    ("what about B.Com?", ["bcom"]),
    ("admission in msc comp sci", ["mcs"]),
    ("M.Sc Computer Science timings", ["mcs"]),
    ("compare bba and mba", ["bba", "mba"]),
    ("combat training", []),          # "bat" style substrings must not match
    ("embark on a journey", []),
    ("is it open on sunday", []),     # bare "it" is not the IT program
    ("fees for B.Tech CSE", ["cse"]),
    ("b tech ece timings", ["ece"]),
    ("admission in B.Tech AI & DS", ["aids"]),
    ("information technology placements", ["it"]),
    ("mechanical or civil", ["mech", "civil"]),
    ("llb fees", ["llb"]),
    ("B.Pharm admission", ["bpharm"]),
])


def test_extract_streams(text, codes):
    assert extract_streams(text)[1] == codes



def test_every_course_label_is_recognised(bot):
    """The label shown on a button must map back to its own program."""
    for key, course in bot.courses.items():
        assert extract_streams(course["code"])[1] == [key], course["code"]


def test_every_school_course_exists(bot):
    listed = [c for s in bot.schools for c in s["courses"]]
    assert sorted(listed) == sorted(bot.courses)


# ---- intents on phrases that are NOT in the training data ----
HELD_OUT = [
    ("hey jack", "greet"),
    ("what's the process to get into mba", "new_admission"),
    ("do I need to give an entrance test for bcs", "new_admission"),
    ("how much will bba cost per year", "inform_fees"),
    ("is the tuition expensive", "inform_fees"),
    ("which companies hire from mcs", "inform_placements"),
    ("do students get jobs after mcom", "inform_placements"),
    ("what time are the lectures", "college_timings"),
    ("mba class hours", "college_timings"),
    ("when will the entrance test be held", "entrance_exam"),
    ("old papers for entrance", "question_paper_entrance"),
    ("do you have any cultural fests", "events"),
    ("where exactly is the campus", "calculate_distance"),
    ("thank you so much", "affirm"),
    ("see you tomorrow", "goodbye"),
    ("what is your name", "intro"),
    ("tell me a joke", "out_of_scope"),
    ("which branches does the university have", "list_courses"),
    ("how many courses does the university offer", "list_courses"),
    ("is hostel available for first year students", "hostel_info"),
    ("what is the hostel fee per year", "hostel_info"),
    ("what is the curfew for girls", "hostel_timings"),
    ("when are visitors allowed in the hostel", "hostel_timings"),
    ("when does the mess serve dinner", "mess_timings"),
    ("breakfast time", "mess_timings"),
    ("tell me about techfest", "events"),
    ("which cultural fests are held", "events"),
    ("hostel lo timings enti", "hostel_timings"),
    ("mess lo food timings enti", "mess_timings"),
    ("university lo em branches unnayi", "list_courses"),
    ("class timings enti", "college_timings"),
]


def test_held_out_accuracy(bot):
    wrong = []
    for text, expected in HELD_OUT:
        masked, _ = extract_streams(text)
        got = bot.nlu.predict(masked).intent
        if got != expected:
            wrong.append((text, expected, got))
    accuracy = 1 - len(wrong) / len(HELD_OUT)
    assert accuracy >= 0.85, f"accuracy {accuracy:.0%}, wrong: {wrong}"


# ---- dialogue ----
def card_rows(result):
    return dict(result["messages"][0].get("rows", []))


def test_fees_answer_matches_data(bot):
    r = bot.reply("a", "what are the fees for mba")
    assert r["intent"] == "inform_fees"
    assert card_rows(r)["Annual fee"] == "₹2.5 lakh"


def test_course_is_remembered(bot):
    bot.reply("b", "admission in bba")
    r = bot.reply("b", "and the fees?")
    assert r["stream"] == "bba"
    assert card_rows(r)["Annual fee"] == "₹40,000"


def test_asks_for_course_then_answers(bot):
    r = bot.reply("c", "how are the placements")
    assert "Which program" in r["messages"][0]["text"]
    assert "MBA" in r["quick_replies"]
    r = bot.reply("c", "MCS")
    assert r["intent"] == "inform_placements"
    assert "95%" in r["messages"][0]["text"]


def test_two_courses_get_two_cards(bot):
    r = bot.reply("d", "fees for mba and bba")
    assert len(r["messages"]) == 2


def test_sessions_do_not_leak(bot):
    bot.reply("e1", "fees for mcs")
    r = bot.reply("e2", "fees")
    assert "Which program" in r["messages"][0]["text"]


def test_gibberish_falls_back(bot):
    r = bot.reply("f", "qwzx plmk vbnt")
    assert r["intent"] == "fallback"


def test_every_course_has_every_answer(bot):
    for code in bot.courses:
        for text in ("admission", "fees", "placements", "timings"):
            r = bot.reply(f"g-{code}-{text}", f"{text} for {bot.courses[code]['code']}")
            assert r["messages"][0]["type"] == "card"


def test_class_timings_without_course_are_general(bot):
    r = bot.reply("h", "what are the class timings")
    card = r["messages"][0]
    assert card["heading"] == "Class timings"
    assert any("B.Tech" in label for label, _ in card["rows"])


def test_list_of_programs_counts_match_data(bot):
    r = bot.reply("i", "show all programs")
    card = r["messages"][0]
    assert r["intent"] == "list_courses"
    assert card["title"] == f"{len(bot.courses)} programs in {len(bot.schools)} schools"
    assert len(card["rows"]) == len(bot.schools)


@pytest.mark.parametrize("text,heading", [
    ("tell me about the hostel", "Rooms and fees per year"),
    ("hostel timings", "Timings and rules"),
    ("mess timings", "Meal timings"),
    ("which fests happen?", "Fests and events every year"),
])
def test_campus_cards(bot, text, heading):
    r = bot.reply("j-" + text, text)
    assert r["messages"][0]["heading"] == heading


def test_every_quick_reply_works(bot):
    """No button the bot offers may lead to a fallback."""
    seen, queue = set(), ["hi", "what are the fees", "tell me about the hostel", "fees for mba",
                          "show all programs", "what are the class timings", "which fests happen?",
                          "hostel timings", "mess timings"]
    while queue:
        text = queue.pop()
        r = bot.reply("k-" + text, text)
        assert r["intent"] != "fallback", f"{text!r} fell back"
        for chip in r["quick_replies"]:
            if chip not in seen:
                seen.add(chip)
                queue.append(chip)
    assert len(seen) > 10


# ---- API ----
@pytest.fixture()
def client(bot, monkeypatch, tmp_path):
    import app as app_module
    monkeypatch.setattr(app_module, "bot", bot)
    monkeypatch.setattr(app_module, "LOG_DIR", tmp_path)
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client()


def test_api_chat(client):
    res = client.post("/api/chat", json={"session_id": "x", "message": "fees for mcom"})
    assert res.status_code == 200
    assert res.get_json()["stream"] == "mcom"


@pytest.mark.parametrize("body", [{}, {"message": ""}, {"message": "x" * 501}])
def test_api_rejects_bad_input(client, body):
    assert client.post("/api/chat", json=body).status_code == 400


def test_api_rejects_non_json(client):
    assert client.post("/api/chat", data="hello").status_code == 400


def test_unanswered_messages_are_logged(client, tmp_path):
    client.post("/api/chat", json={"session_id": "x", "message": "qwzx plmk vbnt"})
    line = (tmp_path / "unanswered.jsonl").read_text().strip()
    assert json.loads(line)["text"] == "qwzx plmk vbnt"
