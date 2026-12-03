"""Build data/training_data.json.

Sources:
  1. The original 2019 Rasa dataset (data/legacy/rasa_data.json), kept as-is.
  2. Hand-written phrases per intent (below).
  3. Templates expanded with every course name and spelling.
  4. A small share of typo variants, so "admision in mba" still works.

Run:  python scripts/build_dataset.py
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from chatbot.entities import STREAM_ALIASES  # noqa: E402

random.seed(7)

# How people write each course in a sentence: every alias, plus the short form in capitals.
SURFACES = {code: aliases + [aliases[0].upper()] for code, aliases in STREAM_ALIASES.items()}

# Templates: {s} is replaced by a course name. Templates without {s} are
# used as they are (the user did not name a course).
TEMPLATES: dict[str, list[str]] = {
    "new_admission": [
        "how do I get admission in {s}",
        "what is the admission procedure for {s}",
        "admission criteria for {s}",
        "tell me about admission in {s}",
        "how can I take admission to {s}",
        "what are the eligibility requirements for {s}",
        "eligibility for {s}",
        "I want to join {s}",
        "I want to apply for {s}",
        "how to apply for {s}",
        "{s} admission process",
        "procedure for admission in {s}",
        "on what basis is admission given for {s}",
        "is there an entrance test for {s}",
        "what marks do I need for {s}",
        "how are students selected for {s}",
        "can I get into {s}",
        "admission details {s}",
        "{s} admissions",
        "how do I join {s}",
        "what is the selection process for {s}",
        "admission open for {s}",
        "how do I get admission",
        "what is the admission procedure",
        "admission criteria",
        "I want to take admission",
        "how can I apply",
        "tell me about admissions",
        "what is the eligibility",
        "how are students selected",
    ],
    "inform_fees": [
        "what are the fees for {s}",
        "how much is the fee for {s}",
        "{s} fees",
        "fee structure of {s}",
        "tell me the fees of {s}",
        "what is the cost of {s}",
        "how much do I have to pay for {s}",
        "what is the tuition fee for {s}",
        "{s} course fee",
        "how expensive is {s}",
        "what will {s} cost me",
        "annual fee for {s}",
        "price of {s} course",
        "what are the fees",
        "how much is the fee",
        "fee structure",
        "what is the tuition fee",
        "how much do I have to pay",
    ],
    "inform_placements": [
        "how are the placements for {s}",
        "{s} placements",
        "tell me about placements in {s}",
        "which companies hire {s} students",
        "what is the placement record of {s}",
        "how many {s} students get placed",
        "placement percentage for {s}",
        "who are the recruiters for {s}",
        "what jobs can I get after {s}",
        "is placement good in {s}",
        "do you provide placement for {s}",
        "campus recruitment for {s}",
        "which companies visit for {s}",
        "what is the package for {s}",
        "how are the placements",
        "which companies come for recruitment",
        "tell me about placements",
        "what is the placement record",
        "do you have campus placements",
        "who are your recruiters",
        "what percentage of students get placed",
    ],
    "college_timings": [
        "what are the timings of {s}",
        "{s} timings",
        "college timings for {s}",
        "when are the {s} classes",
        "what time does {s} start",
        "what time do {s} lectures end",
        "tell me the timings of {s}",
        "{s} class schedule",
        "when do practicals start for {s}",
        "lecture timings for {s}",
        "what are the college timings",
        "college timings",
        "what time does college start",
        "when does college end",
        "class timings please",
        "what is the schedule of classes",
        "are external admissions allowed in {s}",
        "can I do {s} along with a job",
        "what are the class timings", "class timings enti", "what time do classes start",
        "how many lectures are there in a day", "how long is each lecture", "lunch break timings",
        "lab timings", "class timings for all courses", "college timings enti", "college time kitne baje hai",
        "classes eppudu start avutayi", "what is the daily schedule", "class timings please",
    ],
    "entrance_exam": [
        "when is the entrance exam",
        "entrance exam date",
        "what is the date of the entrance test",
        "when will the entrance exam be held",
        "tell me about the entrance exam",
        "entrance exam details",
        "when are entrance exams conducted",
        "is there an entrance exam",
        "when is the entrance test for {s}",
        "date of {s} entrance exam",
        "entrance exam schedule",
        "when do I have to appear for the entrance exam",
        "last date to register for the entrance exam",
        "entrance test registration",
    ],
    "question_paper_entrance": [
        "where can I get previous year question papers",
        "previous year papers of the entrance exam",
        "entrance exam question papers",
        "I want old question papers",
        "sample papers for the entrance exam",
        "can I get last year's question paper",
        "where to find entrance exam papers",
        "question papers for {s} entrance",
        "model question paper please",
        "do you have mock tests",
        "practice papers for entrance",
        "download previous question papers",
        "where are the question papers",
    ],
    "events": [
        "what events do you have in college",
        "tell me about college events",
        "do you organise cultural activities",
        "are there any fests",
        "what co-curricular activities are there",
        "sports and extra curricular activities",
        "is there an annual day",
        "do you have a college fest",
        "tell me about activities other than studies",
        "events in college",
        "any workshops or seminars",
        "do students take part in cultural programs",
        "what about clubs and societies",
        "are there any technical fests",
        "extra curricular activities in the college",
        "which fests happen in the university", "what fests do you have", "tell me about the annual fest",
        "when is the tech fest", "cultural fest details", "when is the sports meet", "annual day date",
        "list of college fests", "fest names", "what events happen every year", "techfest dates",
        "cultural programs in the university", "when is the freshers party", "em fests jaruguthayi",
        "fests enti", "college lo events em untayi", "is there a hackathon", "is there a sports day",
        "which fests are held in a year", "festivals in university", "any competitions during the year",
    ],
    "calculate_distance": [
        "how far is the college from {loc}",
        "distance from {loc} to college",
        "how do I reach the college from {loc}",
        "where is the college located",
        "college address",
        "what is the address of the college",
        "how to reach the college",
        "where is your campus",
        "location of the college",
        "give me the directions to the college",
        "how far is the campus",
        "which bus goes to the college from {loc}",
        "show me the college on the map",
        "is the college near {loc}",
    ],

    "list_courses": [
        "what courses do you offer", "which branches are available", "list all branches",
        "how many branches are there in the university", "what programs does the university have",
        "show all programs", "show me all courses", "which engineering branches do you have",
        "what are the departments", "what streams are available", "what degrees can I study here",
        "tell me the courses available", "how many courses are there", "do you have btech",
        "list of courses", "courses offered", "what are the schools in the university",
        "which faculties are there", "available branches in btech", "are there any postgraduate courses",
        "what undergraduate programs are there", "which courses can I join after 12th",
        "what are all the branches in engineering", "tell me about all the departments",
        "enni branches unnayi", "em courses unnayi", "university lo em branches unnayi",
        "kitne branches hain", "kaun kaun se courses hain", "what can I study here",
        "show all branches", "all courses please", "which programs are available",
    ],
    "hostel_info": [
        "tell me about the hostel", "hostel facilities", "is hostel available", "do you have a hostel",
        "hostel fees", "how much is the hostel fee", "hostel room types", "single or shared rooms",
        "is there a separate hostel for girls", "does the hostel have wifi", "hostel details",
        "what facilities are there in the hostel", "hostel accommodation for outstation students",
        "how to apply for hostel", "hostel charges per year", "are the rooms ac",
        "is laundry available in hostel", "hostel admission", "can first year students stay in the hostel",
        "how many students share a room", "is there a gym in the hostel", "hostel for boys",
        "hostel for girls", "where can I stay", "accommodation for students", "hostel rent",
        "hostel gurinchi cheppu", "hostel fees entha", "hostel facilities enti", "hostel ke bare mein batao",
        "what is the room rent", "is there a medical room in hostel", "hostel security",
    ],
    "hostel_timings": [
        "what are the hostel timings", "hostel in time", "hostel out time", "what time does the hostel close",
        "hostel gate timings", "what is the curfew", "when do I have to return to the hostel",
        "hostel entry time", "late entry in hostel", "visiting hours in hostel", "can parents visit the hostel",
        "hostel visitor timings", "girls hostel timings", "boys hostel timings", "hostel closing time",
        "what is the last entry time", "weekend hostel timings", "curfew timing for girls",
        "when are visitors allowed in the hostel", "hostel lo timings enti", "hostel eppudu close avutundi",
        "hostel timings enti", "hostel ke timings kya hain", "what is the in time",
        "can I come back late to the hostel", "is the hostel gate open at night",
    ],
    "mess_timings": [
        "what are the mess timings", "mess timings", "when is breakfast", "lunch time in mess",
        "dinner time", "what time does the mess open", "canteen timings", "food timings",
        "breakfast timings in hostel", "when does the mess close", "what time is dinner served",
        "is there a sunday brunch", "snacks timings", "mess ka time kya hai", "mess timings enti",
        "mess lo food timings enti", "food eppudu pedatharu", "mess menu", "what food is served",
        "veg and non veg food in mess", "cafeteria timings", "what is the food timing", "mess hours",
        "evening snacks time", "when can I eat in the mess", "what time is lunch",
        "breakfast time", "is non veg available in mess",
    ],
    "greet": [
        "hi", "hello", "hey", "hii", "hiii", "hey there", "hello there",
        "good morning", "good afternoon", "good evening", "hey jack", "hi jack",
        "hello jack", "namaste", "greetings", "yo", "hola", "hey buddy",
        "hi there", "heya", "good day", "sup",
    ],
    "goodbye": [
        "bye", "goodbye", "see you", "see you later", "bye bye", "ok bye",
        "talk to you later", "good night", "take care", "that's all, bye",
        "thanks, bye", "I'm leaving now", "catch you later", "have a nice day",
        "thank you, that is all", "ttyl", "cya", "i'm done, bye",
    ],
    "affirm": [
        "okay", "ok", "okay fine", "cool", "i see", "that's nice", "alright",
        "got it", "fine", "sure", "yes", "yeah", "yep", "great", "perfect",
        "sounds good", "understood", "thanks", "thank you", "thanks a lot",
        "nice", "good", "okay thanks", "makes sense", "awesome", "right",
    ],
    "health": [
        "how are you", "how are you doing", "how's it going", "how do you do",
        "are you fine", "how is your day", "what's up", "how have you been",
        "you doing good", "how are you today", "all good with you",
        "hope you are well", "how is everything",
    ],
    "intro": [
        "who are you", "what are you", "tell me about yourself",
        "introduce yourself", "who made you", "who created you", "what is your name",
        "are you a bot", "are you a robot", "are you human", "what should I call you",
        "who is jack", "tell me something about you", "who am I talking to",
        "who developed you", "who built you",
    ],
    "help": [
        "help", "what can you do", "what can you help me with",
        "how can you help me", "what do you know", "show me the options",
        "what can I ask you", "what questions can I ask", "menu",
        "how does this work", "I need help", "can you help me",
        "what are your features", "show me what you can answer", "options please",
    ],
    "abusive": [
        "you are stupid", "you are useless", "shut up", "idiot", "you suck",
        "this bot is garbage", "you are dumb", "go to hell", "get lost",
        "you are the worst", "stupid bot", "worthless bot", "you're an idiot",
        "i hate you", "what a useless bot", "dumb bot", "go away you fool",
    ],
    "out_of_scope": [
        "what is the weather today", "tell me a joke", "who won the cricket match",
        "book a flight for me", "what is the capital of France", "play some music",
        "what is the price of bitcoin", "recommend me a movie", "how do I cook biryani",
        "what is the time now", "who is the prime minister", "tell me a story",
        "what is two plus two", "translate this to french", "latest football scores",
        "order me a pizza", "what is the stock market doing", "sing a song",
        "how to lose weight", "where can I buy a phone", "I love you",
        "will you marry me", "what is your favourite colour", "do you like pizza",
    ],
}

LOCATIONS = ["the railway station", "the airport", "the bus stand", "my home", "the city centre",
             "Pune", "Mumbai", "Hyderabad", "Delhi", "Nagpur", "the metro station", "Bangalore"]

CODES = list(STREAM_ALIASES)


def expand(intent: str, template: str) -> list[str]:
    out = []
    if "{s}" not in template and "{loc}" not in template:
        return [template]
    if "{s}" in template:
        # a handful of courses per template keeps the set balanced but not huge
        for code in random.sample(CODES, 6):
            for surf in random.sample(SURFACES[code], min(2, len(SURFACES[code]))):
                out.append(template.replace("{s}", surf))
        return out
    for loc in random.sample(LOCATIONS, 3):
        out.append(template.replace("{loc}", loc))
    return out


def typo(text: str) -> str | None:
    """Return a typo'd copy, or None if no safe word exists."""
    protected = {w for aliases in SURFACES.values() for s in aliases for w in s.lower().split()}
    words = text.split()
    candidates = [i for i, w in enumerate(words) if len(w) >= 5 and w.lower().strip("?.,") not in protected]
    if not candidates:
        return None
    i = random.choice(candidates)
    w = words[i]
    kind = random.choice(["drop", "swap", "double"])
    j = random.randrange(1, len(w) - 1)
    if kind == "drop":
        w = w[:j] + w[j + 1:]
    elif kind == "swap":
        w = w[:j] + w[j + 1] + w[j] + w[j + 2:] if j + 2 <= len(w) else w
    else:
        w = w[:j] + w[j] + w[j:]
    words[i] = w
    return " ".join(words)


def main() -> None:
    examples: dict[str, set[str]] = {}

    # 1. legacy Rasa data
    legacy = json.loads((ROOT / "data/legacy/rasa_data.json").read_text(encoding="utf-8-sig"))
    for ex in legacy["rasa_nlu_data"]["common_examples"]:
        intent = ex["intent"]
        if intent == "health" and "love" in ex["text"]:
            continue
        examples.setdefault(intent, set()).add(ex["text"].strip())

    # 2 + 3. phrases and templates
    for intent, items in TEMPLATES.items():
        for t in items:
            for text in expand(intent, t):
                examples.setdefault(intent, set()).add(text)

    # 4. typos on ~20% of the longer examples
    for intent, texts in examples.items():
        if intent in {"greet", "goodbye", "affirm", "abusive"}:
            continue
        for text in list(texts):
            if len(text.split()) >= 3 and random.random() < 0.2:
                t = typo(text)
                if t:
                    texts.add(t)

    data = [{"text": t, "intent": intent} for intent, ts in sorted(examples.items()) for t in sorted(ts)]
    out = ROOT / "data/training_data.json"
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {len(data)} examples, {len(examples)} intents -> {out.relative_to(ROOT)}")
    for intent, ts in sorted(examples.items()):
        print(f"  {intent:26s}{len(ts)}")


if __name__ == "__main__":
    main()
