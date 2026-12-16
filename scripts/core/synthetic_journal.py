"""Only for a single synthetic workflow in a private local SQLite file."""
from contextlib import closing, contextmanager
from pathlib import Path
import sqlite3

from locator import Stop


class SyntheticJournal:
    def __init__(self, path):
        # A fixed filesystem path; SQLite's in-memory/URI transports are not
        # usable as restart guards. The caller must keep the database private.
        self.path = Path(path)

    @contextmanager
    def transaction(self):
        if not self.path.is_absolute() or not self.path.name:
            raise Stop("journal_unavailable")
        try:
            with closing(sqlite3.connect(self.path, timeout=0.25)) as db, db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                db.execute("""CREATE TABLE IF NOT EXISTS attempts (
                  session TEXT NOT NULL, surface TEXT NOT NULL, window TEXT NOT NULL,
                  document TEXT NOT NULL, revision INTEGER NOT NULL,
                  phase TEXT PRIMARY KEY, confirmed INTEGER NOT NULL CHECK (confirmed IN (0, 1))
                )""")
                yield db
        except sqlite3.Error:
            raise Stop("journal_unavailable") from None

    @staticmethod
    def key(target):
        return (target.session, target.scope.surface, target.scope.window, target.scope.document)

    def ensure_available(self, db, target):
        key = self.key(target)
        for row in db.execute("SELECT session, surface, window, document, confirmed FROM attempts"):
            if row[:4] != key:
                raise Stop("journal_scope_changed")
            if not row[4]:
                raise Stop("uncertain_effect")

    def check(self, target):
        with self.transaction() as db:
            self.ensure_available(db, target)

    def reserve(self, target, handle, phase):
        with self.transaction() as db:
            self.ensure_available(db, target)
            if db.execute("SELECT 1 FROM attempts WHERE phase = ?", (phase,)).fetchone():
                raise Stop("already_attempted")
            db.execute("INSERT INTO attempts VALUES (?, ?, ?, ?, ?, ?, 0)",
                       (*self.key(target), handle.revision, phase))

    def confirm(self, target, handle, phase):
        with self.transaction() as db:
            row = db.execute("""UPDATE attempts SET confirmed = 1
              WHERE session=? AND surface=? AND window=? AND document=?
                AND revision=? AND phase=? AND confirmed=0""",
                             (*self.key(target), handle.revision, phase))
            if row.rowcount != 1:
                raise Stop("uncertain_effect")
