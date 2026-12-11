import hashlib
import sqlite3
from pathlib import Path


class Library:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS books(
                id INTEGER PRIMARY KEY, title TEXT NOT NULL UNIQUE);
            CREATE TABLE IF NOT EXISTS chapters(
                id INTEGER PRIMARY KEY, book INTEGER NOT NULL REFERENCES books,
                filename TEXT NOT NULL, digest TEXT NOT NULL, original BLOB NOT NULL,
                UNIQUE(book, digest));
        """)

    def create_book(self, title):
        title = title.strip()
        if not title:
            raise ValueError("نام کتاب را وارد کنید.")
        with self.db:
            return self.db.execute("INSERT INTO books(title) VALUES (?)", (title,)).lastrowid

    def import_chapter(self, book, path):
        path = Path(path)
        data = path.read_bytes()
        signatures = {".doc": bytes.fromhex("D0CF11E0A1B11AE1"), ".docx": b"PK\x03\x04"}
        signature = signatures.get(path.suffix.lower())
        if not signature or not data.startswith(signature):
            raise ValueError("فایل DOC یا DOCX معتبر انتخاب کنید.")
        digest = hashlib.sha256(data).hexdigest()
        with self.db:
            self.db.execute("INSERT INTO chapters(book,filename,digest,original) VALUES (?,?,?,?)",
                            (book, path.name, digest, data))

    def books(self):
        return self.db.execute("SELECT id,title FROM books ORDER BY id").fetchall()

    def chapters(self, book):
        return self.db.execute("SELECT filename FROM chapters WHERE book=? ORDER BY id", (book,)).fetchall()
