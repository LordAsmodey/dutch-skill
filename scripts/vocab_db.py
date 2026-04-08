#!/usr/bin/env python3
"""SQLite vocabulary store for Dutch learning (nl → ru)."""

from __future__ import annotations

import argparse
import json
import random
import sqlite3
import sys
from pathlib import Path

# Repo root: parent of scripts/
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "dutch_words.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS words (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lemma TEXT NOT NULL,
    pos TEXT NOT NULL CHECK (pos IN ('noun', 'verb', 'adjective', 'other')),
    article TEXT CHECK (article IS NULL OR article IN ('de', 'het')),
    plural TEXT,
    translation_ru TEXT NOT NULL,
    example_nl TEXT,
    example_ru TEXT,
    batch_id TEXT,
    learned_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (lemma, pos)
);

CREATE INDEX IF NOT EXISTS idx_words_batch ON words(batch_id);
CREATE INDEX IF NOT EXISTS idx_words_learned ON words(learned_at);
"""


def connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA)
        conn.commit()
        print(f"OK: database ready at {db_path}", file=sys.stderr)
    finally:
        conn.close()


def import_batch(db_path: Path, payload: dict) -> None:
    batch_id = payload.get("batch_id") or ""
    words = payload.get("words") or []
    if not words:
        print("Error: no words in payload", file=sys.stderr)
        sys.exit(1)

    conn = connect(db_path)
    try:
        conn.executescript(SCHEMA)
        cur = conn.cursor()
        inserted = 0
        skipped = 0
        for w in words:
            lemma = (w.get("lemma") or "").strip()
            pos = (w.get("pos") or "other").strip().lower()
            if pos not in ("noun", "verb", "adjective", "other"):
                pos = "other"
            article = w.get("article")
            if article:
                article = str(article).strip().lower()
                if article not in ("de", "het"):
                    article = None
            plural = w.get("plural")
            translation_ru = (w.get("translation_ru") or "").strip()
            if not lemma or not translation_ru:
                print(f"Skip invalid entry (missing lemma or translation): {w!r}", file=sys.stderr)
                skipped += 1
                continue
            if pos == "noun" and not article:
                print(
                    f"Warning: noun without article (de/het): {lemma!r} — importing anyway",
                    file=sys.stderr,
                )
            try:
                cur.execute(
                    """
                    INSERT INTO words (
                        lemma, pos, article, plural, translation_ru,
                        example_nl, example_ru, batch_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        lemma,
                        pos,
                        article,
                        plural.strip() if plural else None,
                        translation_ru,
                        (w.get("example_nl") or "").strip() or None,
                        (w.get("example_ru") or "").strip() or None,
                        batch_id or None,
                    ),
                )
                inserted += 1
            except sqlite3.IntegrityError:
                print(f"Duplicate skipped: {lemma} ({pos})", file=sys.stderr)
                skipped += 1
        conn.commit()
        print(f"Inserted: {inserted}, skipped: {skipped}", file=sys.stderr)
    finally:
        conn.close()


def _format_dutch_head(r: sqlite3.Row) -> str:
    lemma = r["lemma"]
    pos = r["pos"]
    art = r["article"]
    pl = r["plural"]
    if pos == "noun" and art:
        head = f"({art}) {lemma}"
    else:
        head = f"{lemma}"
    if pos == "noun" and pl:
        head += f" · мн.ч.: {pl}"
    head += f" · [{pos}]"
    return head


def review(
    db_path: Path,
    count: int,
    seed: int | None = None,
    mode: str = "full",
) -> None:
    conn = connect(db_path)
    try:
        cur = conn.execute("SELECT COUNT(*) FROM words")
        total = cur.fetchone()[0]
        if total == 0:
            print("В базе пока нет слов. Сначала импортируйте порцию (import-batch).")
            return
        n = min(count, total)
        if seed is not None:
            random.seed(seed)
        cur = conn.execute(
            "SELECT lemma, pos, article, plural, translation_ru, example_nl, example_ru FROM words"
        )
        rows = cur.fetchall()
        picked = random.sample(rows, n)
        for i, r in enumerate(picked, 1):
            head = _format_dutch_head(r)
            tr = r["translation_ru"]
            ex_nl = r["example_nl"]
            ex_ru = r["example_ru"]
            line = f"--- {i}/{n} ---\n"
            if mode == "quiz":
                line += head
                line += "\n(перевод скрыт; скажите вслух или напишите, затем запросите ответ)"
            else:
                line += head
                line += f"\nПеревод: {tr}"
                if ex_nl:
                    line += f"\nПример (NL): {ex_nl}"
                if ex_ru:
                    line += f"\nПример (RU): {ex_ru}"
            print(line)
    finally:
        conn.close()


def stats(db_path: Path) -> None:
    conn = connect(db_path)
    try:
        cur = conn.execute("SELECT COUNT(*) FROM words")
        total = cur.fetchone()[0]
        cur = conn.execute(
            "SELECT pos, COUNT(*) AS c FROM words GROUP BY pos ORDER BY pos"
        )
        by_pos = list(cur.fetchall())
        print(f"Всего слов: {total}")
        for row in by_pos:
            print(f"  {row['pos']}: {row['c']}")
    finally:
        conn.close()


def main() -> None:
    p = argparse.ArgumentParser(description="Dutch vocabulary SQLite helper")
    p.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB,
        help=f"path to sqlite file (default: {DEFAULT_DB})",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init")

    ip = sub.add_parser("import-batch")
    ip.add_argument("--file", type=Path, help="JSON file with batch")
    ip.add_argument("--stdin", action="store_true", help="read JSON from stdin")

    rv = sub.add_parser("review")
    rv.add_argument("--count", type=int, default=10)
    rv.add_argument("--seed", type=int, default=None, help="fixed seed for reproducible quiz")
    rv.add_argument(
        "--mode",
        choices=("full", "quiz"),
        default="full",
        help="full: with translation; quiz: Dutch side only for self-test",
    )

    sub.add_parser("stats")

    args = p.parse_args()
    db = args.db

    if args.cmd == "init":
        init_db(db)
    elif args.cmd == "import-batch":
        if args.stdin:
            payload = json.load(sys.stdin)
        elif args.file:
            payload = json.loads(args.file.read_text(encoding="utf-8"))
        else:
            print("Use --file or --stdin", file=sys.stderr)
            sys.exit(1)
        import_batch(db, payload)
    elif args.cmd == "review":
        review(db, args.count, args.seed, mode=args.mode)
    elif args.cmd == "stats":
        stats(db)


if __name__ == "__main__":
    main()
