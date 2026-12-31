"""The annotation database (SQLite): people, their tasks, and what they wrote or judged.

Needs hold only the Nepali description. The English one is never stored here, so it cannot be
shown to a writer by mistake.
"""

import hashlib
import secrets
import sqlite3
import unicodedata
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

NEPAL = timezone(timedelta(hours=5, minutes=45))
SESSION_DAYS = 30
# No letters or digits that are easily confused on a phone.
CODE_LETTERS = "abcdefghjkmnpqrstuvwxyz23456789"
CODE_LENGTH = 10

SCHEMA = """
CREATE TABLE IF NOT EXISTS people (
    person_id TEXT PRIMARY KEY,
    code_hash TEXT UNIQUE,
    region TEXT,
    device TEXT,
    consent_version TEXT,
    consented_at TEXT,
    withdrawn_at TEXT
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    person_id TEXT NOT NULL REFERENCES people,
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS needs (
    need_id TEXT PRIMARY KEY,
    description_np TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS passages (
    pid TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS writing (
    need_id TEXT NOT NULL REFERENCES needs,
    form TEXT NOT NULL,
    person_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'open',  -- open, done, skipped or unclear
    text TEXT,
    created_at TEXT,
    PRIMARY KEY (need_id, form, person_id)
);
CREATE TABLE IF NOT EXISTS judging (
    person_id TEXT NOT NULL,
    need_id TEXT NOT NULL REFERENCES needs,
    pid TEXT NOT NULL REFERENCES passages,
    position INTEGER NOT NULL,
    grade INTEGER,
    judged_at TEXT,
    PRIMARY KEY (person_id, need_id, pid)
);
CREATE TABLE IF NOT EXISTS settled (
    need_id TEXT NOT NULL,
    pid TEXT NOT NULL,
    grade INTEGER NOT NULL,
    PRIMARY KEY (need_id, pid)
);
"""


def now() -> str:
    return datetime.now(NEPAL).isoformat(timespec="seconds")


def _hash(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


class Store:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._open() as db:
            db.execute("PRAGMA journal_mode = WAL")
            db.executescript(SCHEMA)

    @contextmanager
    def _open(self) -> Iterator[sqlite3.Connection]:
        """One connection and one transaction."""
        db = sqlite3.connect(self._path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def _rows(self, sql: str, *values: object) -> list[dict]:
        with self._open() as db:
            return [dict(row) for row in db.execute(sql, values)]

    # People

    def new_code(self, person_id: str) -> str:
        """Create a person, or replace a person's code. Only a hash of the code is stored."""
        code = "".join(secrets.choice(CODE_LETTERS) for _ in range(CODE_LENGTH))
        with self._open() as db:
            db.execute(
                "INSERT INTO people (person_id, code_hash) VALUES (?, ?)"
                " ON CONFLICT (person_id) DO UPDATE SET code_hash = excluded.code_hash,"
                " withdrawn_at = NULL",
                (person_id, _hash(code)),
            )
            db.execute("DELETE FROM sessions WHERE person_id = ?", (person_id,))
        return code

    def login(self, code: str) -> str | None:
        """A session token, or None if the code is wrong."""
        found = self._rows("SELECT person_id FROM people WHERE code_hash = ?", _hash(code))
        if not found:
            return None
        token = secrets.token_urlsafe(32)
        expires = datetime.now(NEPAL) + timedelta(days=SESSION_DAYS)
        with self._open() as db:
            db.execute(
                "INSERT INTO sessions VALUES (?, ?, ?)",
                (_hash(token), found[0]["person_id"], expires.isoformat()),
            )
        return token

    def person(self, token: str) -> dict | None:
        found = self._rows(
            "SELECT people.* FROM people JOIN sessions USING (person_id)"
            " WHERE token_hash = ? AND expires_at > ?",
            _hash(token),
            now(),
        )
        return found[0] if found else None

    def logout(self, token: str) -> None:
        with self._open() as db:
            db.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash(token),))

    def consent(self, person_id: str, version: str, region: str | None, device: str | None) -> None:
        with self._open() as db:
            db.execute(
                "UPDATE people SET consent_version = ?, consented_at = ?, region = ?, device = ?"
                " WHERE person_id = ?",
                (version, now(), region, device, person_id),
            )

    def withdraw(self, person_id: str) -> None:
        """Delete what the person gave us, and end their access. Their tasks open again."""
        with self._open() as db:
            db.execute(
                "UPDATE writing SET status = 'open', text = NULL, created_at = NULL"
                " WHERE person_id = ?",
                (person_id,),
            )
            # An agreed grade came partly from this person, so the pair is settled again.
            db.execute(
                "DELETE FROM settled WHERE (need_id, pid) IN"
                " (SELECT need_id, pid FROM judging WHERE person_id = ?)",
                (person_id,),
            )
            db.execute(
                "UPDATE judging SET grade = NULL, judged_at = NULL WHERE person_id = ?",
                (person_id,),
            )
            db.execute("DELETE FROM sessions WHERE person_id = ?", (person_id,))
            db.execute(
                "UPDATE people SET code_hash = NULL, region = NULL, device = NULL,"
                " consent_version = NULL, consented_at = NULL, withdrawn_at = ?"
                " WHERE person_id = ?",
                (now(), person_id),
            )

    # Loading tasks. Finished work is never changed by loading.

    def load_needs(self, needs: Iterable[tuple[str, str]]) -> None:
        with self._open() as db:
            db.executemany(
                "INSERT INTO needs VALUES (?, ?) ON CONFLICT (need_id)"
                " DO UPDATE SET description_np = excluded.description_np",
                needs,
            )

    def load_passages(self, passages: Iterable[tuple[str, str, str]]) -> None:
        with self._open() as db:
            db.executemany(
                "INSERT INTO passages VALUES (?, ?, ?) ON CONFLICT (pid)"
                " DO UPDATE SET title = excluded.title, text = excluded.text",
                passages,
            )

    def load_writing(self, plan: Iterable[tuple[str, str, str]]) -> None:
        """(need_id, form, person_id) rows. They replace the tasks nobody has finished."""
        with self._open() as db:
            db.execute("DELETE FROM writing WHERE status = 'open'")
            db.executemany(
                "INSERT OR IGNORE INTO writing (need_id, form, person_id, position)"
                " VALUES (?, ?, ?, ?)",
                [(*row, position) for position, row in enumerate(plan)],
            )

    def load_judging(self, tasks: Iterable[tuple[str, str, str]]) -> None:
        """(person_id, need_id, pid) rows. They replace the tasks nobody has finished."""
        with self._open() as db:
            db.execute("DELETE FROM judging WHERE grade IS NULL")
            db.executemany(
                "INSERT OR IGNORE INTO judging (person_id, need_id, pid, position)"
                " VALUES (?, ?, ?, ?)",
                [(*row, position) for position, row in enumerate(tasks)],
            )

    # Writing and judging

    def writing_tasks(self, person_id: str) -> list[dict]:
        """A person's own tasks, with their own text."""
        return self._rows(
            "SELECT need_id, form, description_np, status, text FROM writing"
            " JOIN needs USING (need_id) WHERE person_id = ? ORDER BY position",
            person_id,
        )

    def write(self, person_id: str, need_id: str, form: str, status: str, text: str | None) -> bool:
        """Save a query, or mark the task. False if the person has no such task."""
        if text is not None:
            # As typed, except for spaces and the byte form of the letters.
            text = unicodedata.normalize("NFC", " ".join(text.split()))
        with self._open() as db:
            changed = db.execute(
                "UPDATE writing SET status = ?, text = ?, created_at = ?"
                " WHERE need_id = ? AND form = ? AND person_id = ?",
                (status, text, now(), need_id, form, person_id),
            )
            return changed.rowcount == 1

    def judging_tasks(self, person_id: str) -> list[dict]:
        return self._rows(
            "SELECT need_id, pid, description_np, title, passages.text, grade FROM judging"
            " JOIN needs USING (need_id) JOIN passages USING (pid)"
            " WHERE person_id = ? ORDER BY position",
            person_id,
        )

    def judge(self, person_id: str, need_id: str, pid: str, grade: int) -> bool:
        with self._open() as db:
            changed = db.execute(
                "UPDATE judging SET grade = ?, judged_at = ?"
                " WHERE person_id = ? AND need_id = ? AND pid = ?",
                (grade, now(), person_id, need_id, pid),
            )
            return changed.rowcount == 1

    # Admin

    def people(self) -> list[dict]:
        return self._rows(
            "SELECT person_id, code_hash IS NOT NULL AS has_code, consented_at, withdrawn_at,"
            " (SELECT count(*) FROM writing w WHERE w.person_id = p.person_id) AS to_write,"
            " (SELECT count(*) FROM writing w WHERE w.person_id = p.person_id"
            "  AND status = 'done') AS written,"
            " (SELECT count(*) FROM judging j WHERE j.person_id = p.person_id) AS to_judge,"
            " (SELECT count(*) FROM judging j WHERE j.person_id = p.person_id"
            "  AND grade IS NOT NULL) AS judged"
            " FROM people p ORDER BY person_id"
        )

    def writing_progress(self) -> list[dict]:
        """Tasks per need, form and status. No query text."""
        return self._rows(
            "SELECT need_id, description_np, form, status, count(*) AS n FROM writing"
            " JOIN needs USING (need_id) GROUP BY need_id, form, status ORDER BY need_id, form"
        )

    def judging_progress(self) -> list[dict]:
        return self._rows(
            "SELECT need_id, count(*) AS total, count(grade) AS done FROM judging"
            " GROUP BY need_id ORDER BY need_id"
        )

    def queries(self) -> list[dict]:
        return self._rows(
            "SELECT need_id, form, person_id, text, created_at FROM writing"
            " WHERE status = 'done' ORDER BY need_id, form, person_id"
        )

    def judgements(self) -> list[tuple[str, str, str, int]]:
        rows = self._rows(
            "SELECT person_id, need_id, pid, grade FROM judging WHERE grade IS NOT NULL"
            " ORDER BY person_id, need_id, pid"
        )
        return [(r["person_id"], r["need_id"], r["pid"], r["grade"]) for r in rows]

    def settled(self) -> dict[tuple[str, str], int]:
        rows = self._rows("SELECT need_id, pid, grade FROM settled ORDER BY need_id, pid")
        return {(r["need_id"], r["pid"]): r["grade"] for r in rows}

    def settle(self, need_id: str, pid: str, grade: int) -> None:
        with self._open() as db:
            db.execute("INSERT OR REPLACE INTO settled VALUES (?, ?, ?)", (need_id, pid, grade))

    def pair(self, need_id: str, pid: str) -> dict:
        return self._rows(
            "SELECT need_id, description_np, pid, title, text FROM needs, passages"
            " WHERE need_id = ? AND pid = ?",
            need_id,
            pid,
        )[0]
