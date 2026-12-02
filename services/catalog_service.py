from datetime import date, datetime
from typing import Any, Optional

from database.repositories import BookRepository, UserBookRepository
from models.entities import Book, UserBook
from services.exceptions import ConflictError, NotFoundError, ValidationError

VALID_STATUSES = ("planned", "reading", "completed")
_UNSET: Any = object()


class CatalogService:
    def __init__(self, book_repo: BookRepository, user_book_repo: UserBookRepository):
        self.book_repo = book_repo
        self.user_book_repo = user_book_repo

    def add_book_to_catalog(
        self, title: str, author: str, genre: str, total_pages: int, added_by: Optional[int]
    ) -> Book:
        clean_title = title.strip()
        clean_author = author.strip()
        clean_genre = genre.strip()

        if not clean_title:
            raise ValidationError("Укажите название книги.")
        if not clean_author:
            raise ValidationError("Укажите автора книги.")
        if not clean_genre:
            raise ValidationError("Укажите жанр книги.")
        if isinstance(total_pages, bool) or not isinstance(total_pages, int) or total_pages <= 0:
            raise ValidationError("Количество страниц должно быть положительным целым числом.")

        if self.book_repo.find_by_title_and_author(clean_title, clean_author) is not None:
            raise ConflictError("Книга с таким названием и автором уже есть в каталоге.")

        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return self.book_repo.create(clean_title, clean_author, clean_genre, total_pages, added_by, created_at)

    def search_catalog(
        self,
        user_id: int,
        query: str = "",
        author: str = "",
        genre: str = "Все жанры",
        min_rating: float = 0.0,
        unread_on_shelf: bool = False,
    ) -> list[Book]:
        if min_rating < 0 or min_rating > 5:
            raise ValidationError("Минимальный рейтинг должен быть от 0 до 5.")
        return self.book_repo.search_catalog(
            user_id=user_id,
            query=query,
            author=author,
            genre=genre,
            min_rating=min_rating,
            unread_on_shelf=unread_on_shelf,
        )

    def get_genres(self) -> list[str]:
        return self.book_repo.get_genres()

    def add_or_update_shelf(
        self,
        user_id: int,
        book_id: int,
        status: str = "planned",
        rating: Any = _UNSET,
    ) -> UserBook:
        if status not in VALID_STATUSES:
            raise ValidationError("Недопустимый статус книги.")

        if rating is not _UNSET and rating is not None:
            if isinstance(rating, bool) or not isinstance(rating, int) or rating < 1 or rating > 5:
                raise ValidationError("Оценка должна быть целым числом от 1 до 5.")

        book = self.book_repo.get_by_id(book_id)
        if book is None:
            raise NotFoundError("Книга не найдена в каталоге.")

        existing = self.user_book_repo.get_by_user_and_book(user_id, book_id)
        today_str = date.today().isoformat()

        current_page = existing.current_page if existing else 0
        started_at = existing.started_at if existing else None
        finished_at = existing.finished_at if existing else None
        final_rating = (existing.rating if existing else None) if rating is _UNSET else rating

        if status == "planned":
            current_page = 0
            started_at = None
            finished_at = None
        elif status == "reading":
            if (existing and existing.status == "completed") or current_page >= book.total_pages:
                current_page = 0
                started_at = today_str
            elif not started_at:
                started_at = today_str
            finished_at = None
        elif status == "completed":
            current_page = book.total_pages
            if not started_at:
                started_at = today_str
            if not finished_at:
                finished_at = today_str

        return self.user_book_repo.upsert_shelf_book(
            user_id=user_id,
            book_id=book_id,
            status=status,
            current_page=current_page,
            rating=final_rating,
            started_at=started_at,
            finished_at=finished_at,
        )

    def get_user_shelf(self, user_id: int, status: Optional[str] = None) -> list[UserBook]:
        return self.user_book_repo.list_user_books(user_id=user_id, status=status)

    def remove_from_shelf(self, user_id: int, user_book_id: int) -> None:
        self.user_book_repo.delete(user_book_id=user_book_id, user_id=user_id)