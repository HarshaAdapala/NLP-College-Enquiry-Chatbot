# Jack, a university help-desk chatbot

Jack answers the questions prospective students and new students ask: which programs the university
offers, admission, fees, placements, class timings, hostel facilities and timings, mess timings, fests,
entrance exams and location. It is a rebuild of the 2019 Rasa project (`Jack-A-college-inquiry-chat-bot`)
on a small, modern stack that installs with one `pip` command.

![Chat](docs/screenshots/02-programs.png)

## What it knows

| Ask | Jack answers with |
| --- | --- |
| "which branches are available" | 17 programs in 5 schools |
| "fees for B.Tech CSE", "admission in MBA", "placements for law" | one card per program |
| "what are the class timings" | university-wide schedule; "timings for MBA" gives that program |
| "tell me about the hostel", "hostel timings" | room types and fees, facilities, in-time, visitors |
| "mess timings" | breakfast, lunch, snacks, dinner, Sunday brunch |
| "which fests happen?" | Technova, Utsav, Kreeda, Bizcon, Aarohan, Annual Day |
| "when is the entrance exam", "previous question papers", "where is the campus" | short answers |

It also remembers the program you were talking about ("what about the fees?"), asks "Which program?"
when it needs one, answers two programs at once ("fees for ece and mech"), tolerates typos, and understands
a few Telugu/Hindi phrases written in English letters ("hostel timings enti", "enni branches unnayi").

**All numbers are sample data.** The first six programs (MBA, BBA, BCS, MCS, B.Com, M.Com) come from the
original project. The other programs, hostel, mess, fest and timing details are made up for demonstration.
Replace them with your university's real information before showing this to students.

## Run it

Needs Python 3.9 or newer. No Anaconda, no TensorFlow.

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt     # Windows
.venv/bin/python -m pip install -r requirements.txt             # Mac / Linux

.venv\Scripts\python.exe app.py      # Windows;  Mac / Linux: .venv/bin/python app.py
```

Open http://localhost:5000. The model trains itself on first start (about a second). Other commands
(use the same `.venv` python):

```bash
python cli.py                    # chat in the terminal
python train.py                  # retrain and print cross-validated accuracy
python -m pytest -q              # run the tests
```

## How it works

```
message ──> entities.py ──> nlu.py ──> dialogue.py ──> reply (text / card / quick replies)
            find program    intent      memory, data/college.json
            and mask it     model
```

- **Program detection** (`chatbot/entities.py`): finds a program by its short name or full name
  (`cse`, `b.tech ece`, `mechanical`, `msc comp sci`, `llb`), then replaces it with a `STREAM` token so the
  intent model never has to learn program names. The bare word "it" is deliberately not an alias.
- **Intent model** (`chatbot/nlu.py`): TF-IDF on words and characters plus logistic regression. The character
  features make it tolerate typos such as "admision". 20 intents.
- **Dialogue** (`chatbot/dialogue.py`): per-session memory, follow-up questions, one card per program, polite
  fallback when confidence is low.
- **Content** lives in `data/college.json`, not in code.

## Use it for your own university

1. Edit `data/college.json`: university details, `schools`, `courses`, `general_timings`, and the `cards`
   for hostel, hostel timings, mess timings and fests.
2. A new program needs its spellings in `STREAM_ALIASES` (`chatbot/entities.py`). The button label (the
   course `code`) must be recognised as that program; a test checks this.
3. Rebuild and retrain: `python scripts/build_dataset.py && python train.py`.
4. Run `python -m pytest -q`.

## Improving it over time

Messages Jack could not answer are written to `logs/unanswered.jsonl`. Review them, add good ones to
`TEMPLATES` in `scripts/build_dataset.py` under the right intent, and retrain.

## API

| Method | Path | Body | Returns |
| --- | --- | --- | --- |
| POST | `/api/chat` | `{"session_id": "abc", "message": "fees for mba"}` | `messages`, `quick_replies`, `intent`, `confidence`, `stream` |
| GET | `/api/info` | | university name and programs grouped by school |
| GET | `/api/health` | | `{"status": "ok"}` |

## Accuracy

- 5-fold cross-validation on the training set: about 84%. Training sentences are templated and similar to each
  other, so treat this as a rough guide only.
- 31 hand-written sentences that are not in the training data (`tests/test_bot.py`): 31 of 31 correct.
  That is a small sample. Real users will find gaps, which is what the unanswered log is for.

## Project layout

```
app.py                     Flask server
cli.py                     terminal chat
train.py                   train and evaluate
chatbot/                   entities, intent model, dialogue
data/college.json          university content (edit this)
data/training_data.json    generated training set
data/legacy/               original 2019 Rasa dataset
scripts/build_dataset.py   builds the training set
static/                    web UI
tests/                     pytest suite
docs/screenshots/          UI screenshots
```

## Limits

Answers are looked up, not generated, so Jack only knows what is in `college.json`. It understands English
(plus a few phrases in Telugu and Hindi written in English letters). Sessions are kept in memory, so they
reset when the server restarts. For production, run behind gunicorn and move sessions to Redis or a database.
