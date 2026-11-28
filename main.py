import customtkinter as ctk

from config import DEFAULT_DB_PATH
from database.connection import DatabaseManager
from database.repositories import (
    BookRepository,
    ReadingGoalRepository,
    ReadingSessionRepository,
    ReviewNoteRepository,
    UserBookRepository,
    UserRepository,
)
from services.auth_service import AuthService
from services.catalog_service import CatalogService
from services.challenge_service import ChallengeService
from services.notes_service import NotesService
from services.reading_service import ReadingService
from ui.app import BookClubApp


def main() -> None:
    ctk.set_appearance_mode("light")

    db = DatabaseManager(DEFAULT_DB_PATH)
    db.initialize(seed_demo_books=True)

    user_repo = UserRepository(db)
    book_repo = BookRepository(db)
    user_book_repo = UserBookRepository(db)
    session_repo = ReadingSessionRepository(db)
    note_repo = ReviewNoteRepository(db)
    goal_repo = ReadingGoalRepository(db)

    auth_service = AuthService(user_repo)
    catalog_service = CatalogService(book_repo, user_book_repo)
    reading_service = ReadingService(user_book_repo, session_repo)
    notes_service = NotesService(note_repo, book_repo)
    challenge_service = ChallengeService(goal_repo, user_book_repo, session_repo)

    app = BookClubApp(
        auth_service=auth_service,
        catalog_service=catalog_service,
        reading_service=reading_service,
        notes_service=notes_service,
        challenge_service=challenge_service,
    )
    app.mainloop()


if __name__ == "__main__":
    main()