from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Union

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from database.repositories import ReadingGoalRepository, ReadingSessionRepository, UserBookRepository
from models.entities import ReadingGoal, UserBook
from services.exceptions import ValidationError

MONTH_NAMES_RU = ["Янв", "Фев", "Мар", "Апр", "Май", "Июн", "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"]


@dataclass
class ChallengeSummary:
    year: int
    target_books: int
    completed_books_count: int
    progress_percent: float
    total_pages_read: int
    avg_rating: float
    favorite_genre: str
    books_by_month: list[int]
    genres_breakdown: dict[str, int]
    completed_books: list[UserBook]


class ChallengeService:
    def __init__(
        self,
        goal_repo: ReadingGoalRepository,
        user_book_repo: UserBookRepository,
        session_repo: ReadingSessionRepository,
    ):
        self.goal_repo = goal_repo
        self.user_book_repo = user_book_repo
        self.session_repo = session_repo

    def set_yearly_goal(self, user_id: int, year: int, target_books: int) -> ReadingGoal:
        if not isinstance(year, int) or year < 2000 or year > 2100:
            raise ValidationError("Укажите корректный год (2000–2100).")
        if not isinstance(target_books, int) or target_books <= 0 or target_books > 1000:
            raise ValidationError("Цель должна быть от 1 до 1000 книг.")
        return self.goal_repo.upsert_goal(user_id=user_id, year=year, target_books=target_books)

    def get_summary(self, user_id: int, year: int) -> ChallengeSummary:
        goal = self.goal_repo.get_goal(user_id=user_id, year=year)
        target = goal.target_books if goal else 12

        completed = self.user_book_repo.list_completed_in_year(user_id=user_id, year=year)
        completed_count = len(completed)
        progress_pct = round(min((completed_count / target) * 100.0, 100.0), 1) if target > 0 else 0.0

        logged_pages = self.session_repo.get_total_pages_in_year(user_id=user_id, year=year)
        completed_pages = sum(b.total_pages for b in completed)
        total_pages = max(logged_pages, completed_pages)

        ratings = [b.rating for b in completed if b.rating is not None]
        avg_rating = round(sum(ratings) / len(ratings), 2) if ratings else 0.0

        books_by_month = [0] * 12
        genre_counter: Counter[str] = Counter()
        for book in completed:
            genre_counter[book.genre] += 1
            if book.finished_at and len(book.finished_at) >= 7:
                try:
                    month_idx = int(book.finished_at[5:7]) - 1
                    if 0 <= month_idx < 12:
                        books_by_month[month_idx] += 1
                except ValueError:
                    pass

        favorite_genre = genre_counter.most_common(1)[0][0] if genre_counter else "Нет данных"

        return ChallengeSummary(
            year=year,
            target_books=target,
            completed_books_count=completed_count,
            progress_percent=progress_pct,
            total_pages_read=total_pages,
            avg_rating=avg_rating,
            favorite_genre=favorite_genre,
            books_by_month=books_by_month,
            genres_breakdown=dict(genre_counter),
            completed_books=completed,
        )

    def export_infographic_png(
        self, user_id: int, year: int, user_login: str, file_path: Union[str, Path]
    ) -> Path:
        summary = self.get_summary(user_id=user_id, year=year)
        out_path = Path(file_path)

        fig = Figure(figsize=(11, 7), dpi=150, facecolor="#F5F6FA")
        FigureCanvasAgg(fig)

        fig.suptitle(
            f"Итоги читательского года {summary.year} — {user_login}",
            fontsize=18,
            fontweight="bold",
            color="#1E293B",
            y=0.95,
        )

        # Верхняя строка KPI
        kpi_text = (
            f"Прочитано книг: {summary.completed_books_count} из {summary.target_books} ({summary.progress_percent}%)    |    "
            f"Страниц: {summary.total_pages_read}    |    "
            f"Любимый жанр: {summary.favorite_genre}    |    "
            f"Средняя оценка: {summary.avg_rating or '—'}"
        )
        fig.text(
            0.5,
            0.87,
            kpi_text,
            ha="center",
            va="center",
            fontsize=11,
            color="#334155",
            bbox=dict(boxstyle="round,pad=0.6", facecolor="#FFFFFF", edgecolor="#CBD5E1"),
        )

        # Левый график — книги по месяцам
        ax1 = fig.add_axes([0.07, 0.12, 0.50, 0.65])
        ax1.set_facecolor("#FFFFFF")
        ax1.bar(MONTH_NAMES_RU, summary.books_by_month, color="#6366F1", width=0.6)
        ax1.set_title("Прочитанные книги по месяцам", fontsize=12, fontweight="bold", color="#1E293B", pad=10)
        ax1.set_ylabel("Количество книг", color="#475569")
        ax1.yaxis.get_major_locator().set_params(integer=True)
        ax1.grid(axis="y", linestyle="--", alpha=0.4)
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)

        # Правый график — распределение жанров
        ax2 = fig.add_axes([0.63, 0.12, 0.33, 0.65])
        ax2.set_facecolor("#FFFFFF")
        if summary.genres_breakdown:
            labels = list(summary.genres_breakdown.keys())
            values = list(summary.genres_breakdown.values())
            colors = ["#6366F1", "#10B981", "#F59E0B", "#EC4899", "#3B82F6", "#8B5CF6"]
            ax2.pie(
                values,
                labels=labels,
                autopct="%1.0f%%",
                startangle=140,
                colors=colors[: len(labels)],
                textprops={"fontsize": 9, "color": "#1E293B"},
            )
            ax2.set_title("Распределение по жанрам", fontsize=12, fontweight="bold", color="#1E293B", pad=10)
        else:
            ax2.axis("off")
            ax2.text(
                0.5,
                0.5,
                "Пока нет прочитанных книг\nза этот год",
                ha="center",
                va="center",
                fontsize=11,
                color="#64748B",
            )

        fig.savefig(out_path, dpi=150, facecolor=fig.get_facecolor())
        return out_path