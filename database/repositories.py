from typing import Optional

from database.connection import DatabaseManager
from models.entities import Book, ReadingGoal, ReadingSession, ReviewNote, User, UserBook


class UserRepository:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def create(self, login: str, password_hash: str, created_at: str) -> User:
        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (login, password_hash, created_at) VALUES (?, ?, ?)",
                (login, password_hash, created_at),
            )
            return User(id=cur.lastrowid, login=login, password_hash=password_hash, created_at=created_at)

    def get_by_login(self, login: str) -> Optional[User]:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT id, login, password_hash, created_at FROM users WHERE py_lower(login) = py_lower(?)",
                (login,),
            ).fetchone()
            return User(**dict(row)) if row else None

    def get_by_id(self, user_id: int) -> Optional[User]:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT id, login, password_hash, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
            return User(**dict(row)) if row else None


class BookRepository:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def create(
        self, title: str, author: str, genre: str, total_pages: int, added_by: Optional[int], created_at: str
    ) -> Book:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO books (title, author, genre, total_pages, added_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (title, author, genre, total_pages, added_by, created_at),
            )
            return Book(
                id=cur.lastrowid,
                title=title,
                author=author,
                genre=genre,
                total_pages=total_pages,
                added_by=added_by,
                created_at=created_at,
            )

    def get_by_id(self, book_id: int) -> Optional[Book]:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT b.*,
                       COALESCE(ROUND(AVG(ub.rating), 2), 0.0) AS avg_rating,
                       COUNT(ub.rating) AS ratings_count
                FROM books b
                LEFT JOIN user_books ub ON b.id = ub.book_id
                WHERE b.id = ?
                GROUP BY b.id
                """,
                (book_id,),
            ).fetchone()
            return Book(**dict(row)) if row else None

    def find_by_title_and_author(self, title: str, author: str) -> Optional[Book]:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT b.*,
                       COALESCE(ROUND(AVG(ub.rating), 2), 0.0) AS avg_rating,
                       COUNT(ub.rating) AS ratings_count
                FROM books b
                LEFT JOIN user_books ub ON b.id = ub.book_id
                WHERE py_lower(b.title) = py_lower(?) AND py_lower(b.author) = py_lower(?)
                GROUP BY b.id
                """,
                (title.strip(), author.strip()),
            ).fetchone()
            return Book(**dict(row)) if row else None

    def delete(self, book_id: int) -> None:
        with self.db.connect() as conn:
            conn.execute("DELETE FROM books WHERE id = ?", (book_id,))

    def get_genres(self) -> list[str]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT DISTINCT genre FROM books ORDER BY genre").fetchall()
            return [r["genre"] for r in rows]

    def search_catalog(
        self,
        user_id: int,
        query: str = "",
        author: str = "",
        genre: str = "",
        min_rating: float = 0.0,
        unread_on_shelf: bool = False,
    ) -> list[Book]:
        sql = """
            SELECT b.*,
                   COALESCE(ROUND(AVG(all_ub.rating), 2), 0.0) AS avg_rating,
                   COUNT(all_ub.rating) AS ratings_count,
                   my_ub.status AS user_status
            FROM books b
            LEFT JOIN user_books all_ub ON b.id = all_ub.book_id
            LEFT JOIN user_books my_ub ON b.id = my_ub.book_id AND my_ub.user_id = ?
            WHERE 1=1
        """
        params: list = [user_id]

        if query.strip():
            like_q = f"%{query.strip().lower()}%"
            sql += " AND (py_lower(b.title) LIKE ? OR py_lower(b.author) LIKE ?)"
            params.extend([like_q, like_q])

        if author.strip():
            sql += " AND py_lower(b.author) LIKE ?"
            params.append(f"%{author.strip().lower()}%")

        if genre.strip() and genre != "Все жанры":
            sql += " AND b.genre = ?"
            params.append(genre.strip())

        if unread_on_shelf:
            sql += " AND my_ub.status IN ('planned', 'reading')"

        sql += " GROUP BY b.id"

        if min_rating > 0:
            sql += " HAVING COALESCE(AVG(all_ub.rating), 0.0) >= ?"
            params.append(min_rating)

        sql += " ORDER BY avg_rating DESC, b.title ASC"

        with self.db.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [Book(**dict(r)) for r in rows]


class UserBookRepository:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def upsert_shelf_book(
        self,
        user_id: int,
        book_id: int,
        status: str,
        current_page: int,
        rating: Optional[int],
        started_at: Optional[str],
        finished_at: Optional[str],
    ) -> UserBook:
        with self.db.connect() as conn:
            existing = conn.execute(
                "SELECT id FROM user_books WHERE user_id = ? AND book_id = ?",
                (user_id, book_id),
            ).fetchone()
            if existing:
                conn.execute(
                    """
                    UPDATE user_books
                    SET status = ?, current_page = ?, rating = ?, started_at = ?, finished_at = ?
                    WHERE id = ?
                    """,
                    (status, current_page, rating, started_at, finished_at, existing["id"]),
                )
                ub_id = existing["id"]
            else:
                cur = conn.execute(
                    """
                    INSERT INTO user_books (user_id, book_id, status, current_page, rating, started_at, finished_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (user_id, book_id, status, current_page, rating, started_at, finished_at),
                )
                ub_id = cur.lastrowid
        return self.get_by_id(ub_id)

    def get_by_id(self, user_book_id: int) -> Optional[UserBook]:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT ub.*, b.title, b.author, b.genre, b.total_pages
                FROM user_books ub
                JOIN books b ON ub.book_id = b.id
                WHERE ub.id = ?
                """,
                (user_book_id,),
            ).fetchone()
            return UserBook(**dict(row)) if row else None

    def get_by_user_and_book(self, user_id: int, book_id: int) -> Optional[UserBook]:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT ub.*, b.title, b.author, b.genre, b.total_pages
                FROM user_books ub
                JOIN books b ON ub.book_id = b.id
                WHERE ub.user_id = ? AND ub.book_id = ?
                """,
                (user_id, book_id),
            ).fetchone()
            return UserBook(**dict(row)) if row else None

    def list_user_books(self, user_id: int, status: Optional[str] = None) -> list[UserBook]:
        sql = """
            SELECT ub.*, b.title, b.author, b.genre, b.total_pages
            FROM user_books ub
            JOIN books b ON ub.book_id = b.id
            WHERE ub.user_id = ?
        """
        params: list = [user_id]
        if status and status != "all":
            sql += " AND ub.status = ?"
            params.append(status)
        sql += " ORDER BY CASE ub.status WHEN 'reading' THEN 1 WHEN 'planned' THEN 2 ELSE 3 END, b.title ASC"
        with self.db.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [UserBook(**dict(r)) for r in rows]

    def delete(self, user_book_id: int, user_id: int) -> None:
        with self.db.connect() as conn:
            conn.execute("DELETE FROM user_books WHERE id = ? AND user_id = ?", (user_book_id, user_id))

    def list_completed_in_year(self, user_id: int, year: int) -> list[UserBook]:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT ub.*, b.title, b.author, b.genre, b.total_pages
                FROM user_books ub
                JOIN books b ON ub.book_id = b.id
                WHERE ub.user_id = ? AND ub.status = 'completed' AND ub.finished_at LIKE ?
                ORDER BY ub.finished_at ASC
                """,
                (user_id, f"{year}-%"),
            ).fetchall()
            return [UserBook(**dict(r)) for r in rows]


class ReadingSessionRepository:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def add_session(self, user_book_id: int, pages_read: int, session_date: str) -> ReadingSession:
        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO reading_sessions (user_book_id, pages_read, session_date) VALUES (?, ?, ?)",
                (user_book_id, pages_read, session_date),
            )
            return ReadingSession(
                id=cur.lastrowid,
                user_book_id=user_book_id,
                pages_read=pages_read,
                session_date=session_date,
            )

    def list_for_user(self, user_id: int) -> list[ReadingSession]:
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT rs.*
                FROM reading_sessions rs
                JOIN user_books ub ON rs.user_book_id = ub.id
                WHERE ub.user_id = ?
                ORDER BY rs.session_date ASC
                """,
                (user_id,),
            ).fetchall()
            return [ReadingSession(**dict(r)) for r in rows]

    def list_for_user_book(self, user_book_id: int) -> list[ReadingSession]:
        with self.db.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM reading_sessions WHERE user_book_id = ? ORDER BY session_date ASC",
                (user_book_id,),
            ).fetchall()
            return [ReadingSession(**dict(r)) for r in rows]

    def get_total_pages_in_year(self, user_id: int, year: int) -> int:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT COALESCE(SUM(rs.pages_read), 0) AS total
                FROM reading_sessions rs
                JOIN user_books ub ON rs.user_book_id = ub.id
                WHERE ub.user_id = ? AND rs.session_date LIKE ?
                """,
                (user_id, f"{year}-%"),
            ).fetchone()
            return int(row["total"])


class ReviewNoteRepository:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def create(
        self,
        user_id: int,
        book_id: int,
        entry_type: str,
        content: str,
        page_number: Optional[int],
        tags: str,
        created_at: str,
    ) -> ReviewNote:
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO reviews_notes (user_id, book_id, entry_type, content, page_number, tags, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (user_id, book_id, entry_type, content, page_number, tags, created_at),
            )
            note_id = cur.lastrowid
        return self.get_by_id(note_id)

    def get_by_id(self, note_id: int) -> Optional[ReviewNote]:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT rn.*, b.title AS book_title, b.author AS book_author
                FROM reviews_notes rn
                JOIN books b ON rn.book_id = b.id
                WHERE rn.id = ?
                """,
                (note_id,),
            ).fetchone()
            return ReviewNote(**dict(row)) if row else None

    def list_notes(
        self,
        user_id: int,
        book_id: Optional[int] = None,
        entry_type: Optional[str] = None,
        tag_filter: str = "",
    ) -> list[ReviewNote]:
        sql = """
            SELECT rn.*, b.title AS book_title, b.author AS book_author
            FROM reviews_notes rn
            JOIN books b ON rn.book_id = b.id
            WHERE rn.user_id = ?
        """
        params: list = [user_id]
        if book_id is not None:
            sql += " AND rn.book_id = ?"
            params.append(book_id)
        if entry_type in ("quote", "review"):
            sql += " AND rn.entry_type = ?"
            params.append(entry_type)
        if tag_filter.strip():
            sql += " AND py_lower(rn.tags) LIKE ?"
            params.append(f"%{tag_filter.strip().lower()}%")
        sql += " ORDER BY rn.created_at DESC, rn.id DESC"
        with self.db.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [ReviewNote(**dict(r)) for r in rows]

    def update(self, note_id: int, user_id: int, content: str, page_number: Optional[int], tags: str) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                UPDATE reviews_notes
                SET content = ?, page_number = ?, tags = ?
                WHERE id = ? AND user_id = ?
                """,
                (content, page_number, tags, note_id, user_id),
            )

    def delete(self, note_id: int, user_id: int) -> None:
        with self.db.connect() as conn:
            conn.execute("DELETE FROM reviews_notes WHERE id = ? AND user_id = ?", (note_id, user_id))


class ReadingGoalRepository:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def upsert_goal(self, user_id: int, year: int, target_books: int) -> ReadingGoal:
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO reading_goals (user_id, year, target_books)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id, year) DO UPDATE SET target_books = excluded.target_books
                """,
                (user_id, year, target_books),
            )
            row = conn.execute(
                "SELECT * FROM reading_goals WHERE user_id = ? AND year = ?",
                (user_id, year),
            ).fetchone()
            return ReadingGoal(**dict(row))

    def get_goal(self, user_id: int, year: int) -> Optional[ReadingGoal]:
        with self.db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM reading_goals WHERE user_id = ? AND year = ?",
                (user_id, year),
            ).fetchone()
            return ReadingGoal(**dict(row)) if row else None