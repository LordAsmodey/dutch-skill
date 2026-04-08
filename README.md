# dutch-skill

Agent skill and tooling for **Dutch vocabulary practice** with **Russian translations**, backed by a local **SQLite** database.

## What’s included

- **Cursor / OpenClaw skill** — [`.cursor/skills/dutch-learning/SKILL.md`](.cursor/skills/dutch-learning/SKILL.md): workflows for a daily batch of 10 new words (nouns, verbs, adjectives), import into the DB, and random review from learned items. Scheduling (e.g. “every morning”) must be configured in your agent or cron; the skill defines *what* to run when triggered.
- **CLI** — [`scripts/vocab_db.py`](scripts/vocab_db.py): initialize the DB, import JSON batches, print random words for review (`full` or `quiz` mode without translations), and show stats.

## Quick start

```bash
python scripts/vocab_db.py init
```

Import a batch (see the skill file for the JSON shape):

```bash
python scripts/vocab_db.py import-batch --file batch.json
```

Review 10 random words:

```bash
python scripts/vocab_db.py review --count 10
```

Self-test without showing translations:

```bash
python scripts/vocab_db.py review --count 10 --mode quiz
```

## Database

By default the SQLite file is created at `data/dutch_words.sqlite` (ignored by Git so your personal word list stays local). Copy or back up that file if you need a backup.

## Requirements

- Python 3.10+ (stdlib only: `sqlite3`, `argparse`, `json`).

## License

Use and modify as you like for personal learning.
