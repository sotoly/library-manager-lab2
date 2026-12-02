from dataclasses import dataclass
from datetime import date, datetime, timedelta
import math
from typing import Optional

from database.repositories import ReadingSessionRepository, UserBookRepository
from models.entities import ReadingSession, UserBook
from services.exceptions import NotFoundError, ValidationError


@dataclass
class ReadingPaceReport:
    user_book: UserBook
    progress_percent: float
    remaining_pages: int
    avg_pages_per_day: float
    estimated_days_left: Optional[int]
    estimated_finish_date: Optional[str]


class ReadingService:
    def __init__(self, user_book_repo: UserBookRepository, session_repo: ReadingSessionRepository):
        self.user_book_repo = user_book_repo
        self.session_repo = session_repo

    @staticmethod
    def _format_date_ru(date_str: Optional[str], fallback: date) -> str:
        if not date_str:
            return fallback.strftime("%d.%m.%Y")
        try:
            return datetime.strptime(date_str, "%Y-%m-%d").strftime("%d.%m.%Y")
        except ValueError:
            return date_str

    @staticmethod
    def calculate_avg_speed_from_sessions(sessions: list[ReadingSession]) -> float:
        """Чистая функция расчёта средней скорости чтения (страниц в активный день)."""
        if not sessions:
            return 0.0
        pages_by_day: dict[str, int] = {}
        for s in sessions:
            pages_by_day[s.session_date] = pages_by_day.get(s.session_date, 0) + s.pages_read
        total_pages = sum(pages_by_day.values())
        active_days = len(pages_by_day)
        return round(total_pages / active_days, 1) if active_days > 0 else 0.0

    @staticmethod
    def build_pace_report(
        user_book: UserBook,
        avg_pages_per_day: float,
        reference_date: Optional[date] = None,
    ) -> ReadingPaceReport:
        """Чистая функция расчёта прогресса и ориентировочной даты окончания книги."""
        ref = reference_date or date.today()
        total = max(user_book.total_pages, 1)
        current = min(max(user_book.current_page, 0), total)
        remaining = max(0, total - current)
        progress_pct = round((current / total) * 100.0, 1)

        if remaining == 0:
            return ReadingPaceReport(
                user_book=user_book,
                progress_percent=100.0,
                remaining_pages=0,
                avg_pages_per_day=avg_pages_per_day,
                estimated_days_left=0,
                estimated_finish_date=ReadingService._format_date_ru(user_book.finished_at, ref),
            )

        if avg_pages_per_day <= 0:
            return ReadingPaceReport(
                user_book=user_book,
                progress_percent=progress_pct,
                remaining_pages=remaining,
                avg_pages_per_day=0.0,
                estimated_days_left=None,
                estimated_finish_date=None,
            )

        days_left = math.ceil(remaining / avg_pages_per_day)
        finish_dt = ref + timedelta(days=days_left)
        return ReadingPaceReport(
            user_book=user_book,
            progress_percent=progress_pct,
            remaining_pages=remaining,
            avg_pages_per_day=avg_pages_per_day,
            estimated_days_left=days_left,
            estimated_finish_date=finish_dt.strftime("%d.%m.%Y"),
        )

    def get_user_average_speed(self, user_id: int) -> float:
        sessions = self.session_repo.list_for_user(user_id)
        return self.calculate_avg_speed_from_sessions(sessions)

    def get_book_pace_report(
        self, user_id: int, book_id: int, reference_date: Optional[date] = None
    ) -> ReadingPaceReport:
        ub = self.user_book_repo.get_by_user_and_book(user_id, book_id)
        if ub is None:
            raise NotFoundError("Книга не найдена на вашей полке.")

        book_sessions = self.session_repo.list_for_user_book(ub.id)
        speed = self.calculate_avg_speed_from_sessions(book_sessions)
        if speed <= 0:
            speed = self.get_user_average_speed(user_id)

        return self.build_pace_report(ub, speed, reference_date=reference_date)

    def log_pages_read(
        self,
        user_id: int,
        book_id: int,
        pages_read: int,
        session_date: Optional[str] = None,
    ) -> ReadingPaceReport:
        if isinstance(pages_read, bool) or not isinstance(pages_read, int) or pages_read <= 0:
            raise ValidationError("Количество прочитанных страниц должно быть больше нуля.")

        ub = self.user_book_repo.get_by_user_and_book(user_id, book_id)
        if ub is None:
            raise NotFoundError("Сначала добавьте книгу на свою полку.")

        date_str = session_date or date.today().isoformat()
        try:
            parsed_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError as exc:
            raise ValidationError("Некорректный формат даты (ожидается ГГГГ-ММ-ДД).") from exc

        if parsed_date > date.today():
            raise ValidationError("Нельзя фиксировать чтение за будущую дату.")

        remaining = ub.total_pages - ub.current_page
        if remaining <= 0:
            raise ValidationError("Эта книга уже полностью прочитана.")
        if pages_read > remaining:
            raise ValidationError(f"Осталось всего {remaining} стр. Нельзя ввести больше.")

        new_page = ub.current_page + pages_read
        started_at = ub.started_at or date_str
        status = "completed" if new_page >= ub.total_pages else "reading"
        finished_at = date_str if status == "completed" else None

        self.session_repo.add_session(ub.id, pages_read, date_str)
        self.user_book_repo.upsert_shelf_book(
            user_id=user_id,
            book_id=book_id,
            status=status,
            current_page=new_page,
            rating=ub.rating,
            started_at=started_at,
            finished_at=finished_at,
        )
        return self.get_book_pace_report(user_id, book_id)