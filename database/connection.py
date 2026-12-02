import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, Union


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    login TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    genre TEXT NOT NULL,
    total_pages INTEGER NOT NULL CHECK (total_pages > 0),
    added_by INTEGER,
    created_at TEXT NOT NULL,
    FOREIGN KEY (added_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS user_books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('planned', 'reading', 'completed')),
    current_page INTEGER NOT NULL DEFAULT 0 CHECK (current_page >= 0),
    rating INTEGER CHECK (rating IS NULL OR (rating >= 1 AND rating <= 5)),
    started_at TEXT,
    finished_at TEXT,
    UNIQUE (user_id, book_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reading_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_book_id INTEGER NOT NULL,
    pages_read INTEGER NOT NULL CHECK (pages_read > 0),
    session_date TEXT NOT NULL,
    FOREIGN KEY (user_book_id) REFERENCES user_books(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reviews_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    book_id INTEGER NOT NULL,
    entry_type TEXT NOT NULL CHECK (entry_type IN ('quote', 'review')),
    content TEXT NOT NULL,
    page_number INTEGER CHECK (page_number IS NULL OR page_number > 0),
    tags TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS reading_goals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    year INTEGER NOT NULL,
    target_books INTEGER NOT NULL CHECK (target_books > 0),
    UNIQUE (user_id, year),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
"""

DEMO_BOOKS = [
    ("Мастер и Маргарита", "Михаил Булгаков", "Классика", 480),
    ("1984", "Джордж Оруэлл", "Антиутопия", 320),
    ("Чистый код", "Роберт Мартин", "Программирование", 464),
    ("Дюна", "Фрэнк Герберт", "Фантастика", 704),
    ("Преступление и наказание", "Фёдор Достоевский", "Классика", 672),
    ("Грокаем алгоритмы", "Адитья Бхаргава", "Программирование", 288),
    ("Автостопом по галактике", "Дуглас Адамс", "Фантастика", 320),
    ("Атомные привычки", "Джеймс Клир", "Нон-фикшн", 304),
    ("Три товарища", "Эрих Мария Ремарк", "Классика", 480),
    ("Солярис", "Станислав Лем", "Фантастика", 288),
    ("Пикник на обочине", "Аркадий и Борис Стругацкие", "Фантастика", 256),
    ("О дивный новый мир", "Олдос Хаксли", "Антиутопия", 352),
]


class DatabaseManager:
    def __init__(self, db_path: Union[str, Path]):
        self.db_path = str(db_path)
        self._memory_conn: sqlite3.Connection | None = None
        if self.db_path == ":memory:":
            self._memory_conn = self._create_connection()

    def _create_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.create_function("py_lower", 1, lambda s: s.lower() if isinstance(s, str) else "")
        return conn

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        if self._memory_conn is not None:
            try:
                yield self._memory_conn
                self._memory_conn.commit()
            except Exception:
                self._memory_conn.rollback()
                raise
            return

        conn = self._create_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self, seed_demo_books: bool = False) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)
            if seed_demo_books:
                count = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0]
                if count == 0:
                    conn.executemany(
                        """
                        INSERT INTO books (title, author, genre, total_pages, added_by, created_at)
                        VALUES (?, ?, ?, ?, NULL, datetime('now', 'localtime'))
                        """,
                        DEMO_BOOKS,
                    )

    def close(self) -> None:
        if self._memory_conn is not None:
            self._memory_conn.close()
            self._memory_conn = None