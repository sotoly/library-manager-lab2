from datetime import datetime
from pathlib import Path
from typing import Optional, Union

from database.repositories import BookRepository, ReviewNoteRepository
from models.entities import ReviewNote
from services.exceptions import NotFoundError, ValidationError


class NotesService:
    def __init__(self, note_repo: ReviewNoteRepository, book_repo: BookRepository):
        self.note_repo = note_repo
        self.book_repo = book_repo

    @staticmethod
    def normalize_tags(raw_tags: str) -> str:
        parts = [t.strip().lstrip("#").lower() for t in raw_tags.split(",") if t.strip()]
        unique_parts = list(dict.fromkeys(parts))
        return ", ".join(unique_parts)

    @staticmethod
    def _validate_page_number(page_number: Optional[int], total_pages: int) -> None:
        if page_number is not None:
            if isinstance(page_number, bool) or not isinstance(page_number, int) or page_number <= 0:
                raise ValidationError("Номер страницы должен быть положительным целым числом.")
            if page_number > total_pages:
                raise ValidationError(f"В книге всего {total_pages} стр.")

    def add_note(
        self,
        user_id: int,
        book_id: int,
        entry_type: str,
        content: str,
        page_number: Optional[int] = None,
        tags: str = "",
    ) -> ReviewNote:
        if entry_type not in ("quote", "review"):
            raise ValidationError("Тип записи должен быть 'quote' (цитата) или 'review' (рецензия).")

        clean_content = content.strip()
        if not clean_content:
            raise ValidationError("Текст заметки или цитаты не может быть пустым.")

        book = self.book_repo.get_by_id(book_id)
        if book is None:
            raise NotFoundError("Выбранная книга не найдена.")

        self._validate_page_number(page_number, book.total_pages)

        clean_tags = self.normalize_tags(tags)
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        return self.note_repo.create(
            user_id=user_id,
            book_id=book_id,
            entry_type=entry_type,
            content=clean_content,
            page_number=page_number,
            tags=clean_tags,
            created_at=created_at,
        )

    def update_note(
        self,
        user_id: int,
        note_id: int,
        content: str,
        page_number: Optional[int] = None,
        tags: str = "",
    ) -> ReviewNote:
        existing = self.note_repo.get_by_id(note_id)
        if existing is None or existing.user_id != user_id:
            raise NotFoundError("Запись не найдена.")

        clean_content = content.strip()
        if not clean_content:
            raise ValidationError("Текст заметки или цитаты не может быть пустым.")

        book = self.book_repo.get_by_id(existing.book_id)
        if book is None:
            raise NotFoundError("Связанная книга не найдена.")

        self._validate_page_number(page_number, book.total_pages)

        clean_tags = self.normalize_tags(tags)
        self.note_repo.update(
            note_id=note_id,
            user_id=user_id,
            content=clean_content,
            page_number=page_number,
            tags=clean_tags,
        )
        return self.note_repo.get_by_id(note_id)

    def list_notes(
        self,
        user_id: int,
        book_id: Optional[int] = None,
        entry_type: Optional[str] = None,
        tag_filter: str = "",
    ) -> list[ReviewNote]:
        return self.note_repo.list_notes(
            user_id=user_id,
            book_id=book_id,
            entry_type=entry_type,
            tag_filter=tag_filter,
        )

    def delete_note(self, user_id: int, note_id: int) -> None:
        self.note_repo.delete(note_id=note_id, user_id=user_id)

    def export_book_notes(
        self,
        user_id: int,
        book_id: int,
        file_path: Union[str, Path],
        only_quotes: bool = False,
    ) -> Path:
        book = self.book_repo.get_by_id(book_id)
        if book is None:
            raise NotFoundError("Книга не найдена.")

        entry_type = "quote" if only_quotes else None
        notes = self.note_repo.list_notes(user_id=user_id, book_id=book_id, entry_type=entry_type)
        if not notes:
            raise ValidationError("По выбранной книге нет записей для экспорта.")

        out_path = Path(file_path)
        is_md = out_path.suffix.lower() == ".md"

        lines: list[str] = []
        if is_md:
            lines.append(f"# {book.title} — {book.author}")
            lines.append(f"*Жанр: {book.genre} | Экспорт от {datetime.now().strftime('%d.%m.%Y')}*\n")
        else:
            lines.append(f"Книга: {book.title} ({book.author})")
            lines.append(f"Жанр: {book.genre} | Дата экспорта: {datetime.now().strftime('%d.%m.%Y')}")
            lines.append("=" * 60)

        for idx, note in enumerate(notes, start=1):
            label = "Цитата" if note.entry_type == "quote" else "Рецензия"
            page_info = f", стр. {note.page_number}" if note.page_number else ""
            tags_info = f" | Теги: {note.tags}" if note.tags else ""
            if is_md:
                lines.append(f"### {idx}. {label}{page_info}")
                lines.append(f"> {note.content}" if note.entry_type == "quote" else note.content)
                if note.tags:
                    lines.append(f"\nТеги: `{note.tags}`")
                lines.append("")
            else:
                lines.append(f"\n[{idx}] {label}{page_info}{tags_info}")
                lines.append(f"«{note.content}»" if note.entry_type == "quote" else note.content)

        out_path.write_text("\n".join(lines), encoding="utf-8")
        return out_path