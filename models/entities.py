from dataclasses import dataclass
from typing import Optional


@dataclass
class User:
    id: int
    login: str
    password_hash: str
    created_at: str


@dataclass
class Book:
    id: int
    title: str
    author: str
    genre: str
    total_pages: int
    added_by: Optional[int]
    created_at: str
    avg_rating: float = 0.0
    ratings_count: int = 0
    user_status: Optional[str] = None  # статус у текущего пользователя, если есть на полке


@dataclass
class UserBook:
    id: int
    user_id: int
    book_id: int
    status: str  # 'planned', 'reading', 'completed'
    current_page: int
    rating: Optional[int]
    started_at: Optional[str]
    finished_at: Optional[str]
    # Поля из JOIN с books для удобства отображения
    title: str = ""
    author: str = ""
    genre: str = ""
    total_pages: int = 0


@dataclass
class ReadingSession:
    id: int
    user_book_id: int
    pages_read: int
    session_date: str  # YYYY-MM-DD


@dataclass
class ReviewNote:
    id: int
    user_id: int
    book_id: int
    entry_type: str  # 'quote' | 'review'
    content: str
    page_number: Optional[int]
    tags: str  # через запятую, например: "философия, любимое"
    created_at: str
    book_title: str = ""
    book_author: str = ""


@dataclass
class ReadingGoal:
    id: int
    user_id: int
    year: int
    target_books: int