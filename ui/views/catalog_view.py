import customtkinter as ctk

from models.entities import Book
from services.exceptions import AppError
from ui.theme import COLORS, FONTS, STATUS_COLORS, STATUS_LABELS, fit_and_center_dialog


class CatalogView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"])
        self.app = app
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 14))

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left")
        ctk.CTkLabel(left, text="Каталог книг", font=FONTS["h1"], text_color=COLORS["text"]).pack(anchor="w")
        ctk.CTkLabel(
            left,
            text="Многоуровневый поиск по жанрам, авторам, рейтингу сообщества и статусу на полке",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")

        ctk.CTkButton(
            header,
            text="+ Добавить книгу",
            height=38,
            corner_radius=10,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
            command=self._open_add_book_dialog,
        ).pack(side="right")

        filter_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        filter_card.pack(fill="x", padx=28, pady=(0, 14))

        row1 = ctk.CTkFrame(filter_card, fg_color="transparent")
        row1.pack(fill="x", padx=16, pady=(14, 8))

        self.search_entry = ctk.CTkEntry(
            row1,
            placeholder_text="Поиск по названию или автору...",
            height=36,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        self.search_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.search_entry.bind("<Return>", lambda _e: self._apply_filters())

        self.author_entry = ctk.CTkEntry(
            row1,
            width=200,
            placeholder_text="Фильтр по автору",
            height=36,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        self.author_entry.pack(side="left", padx=(0, 10))
        self.author_entry.bind("<Return>", lambda _e: self._apply_filters())

        self.genre_var = ctk.StringVar(value="Все жанры")
        self.genre_menu = ctk.CTkOptionMenu(
            row1,
            width=165,
            height=36,
            corner_radius=8,
            fg_color="#F8FAFC",
            button_color=COLORS["border"],
            button_hover_color="#CBD5E1",
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            variable=self.genre_var,
            values=["Все жанры"],
            command=lambda _v: self._apply_filters(),
        )
        self.genre_menu.pack(side="left", padx=(0, 10))

        self.rating_var = ctk.StringVar(value="Рейтинг: любой")
        self.rating_menu = ctk.CTkOptionMenu(
            row1,
            width=155,
            height=36,
            corner_radius=8,
            fg_color="#F8FAFC",
            button_color=COLORS["border"],
            button_hover_color="#CBD5E1",
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            variable=self.rating_var,
            values=["Рейтинг: любой", "От 3.0 ★", "От 4.0 ★", "От 4.5 ★"],
            command=lambda _v: self._apply_filters(),
        )
        self.rating_menu.pack(side="left")

        row2 = ctk.CTkFrame(filter_card, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=(0, 12))

        self.unread_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            row2,
            text="Только непрочитанное на моей полке",
            variable=self.unread_var,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color=COLORS["text"],
            font=FONTS["small"],
            command=self._apply_filters,
        ).pack(side="left")

        self.count_label = ctk.CTkLabel(row2, text="", font=FONTS["small"], text_color=COLORS["text_muted"])
        self.count_label.pack(side="left", padx=18)

        ctk.CTkButton(
            row2,
            text="Сбросить",
            width=95,
            height=32,
            corner_radius=8,
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color="#F1F5F9",
            font=FONTS["small"],
            command=self._reset_filters,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            row2,
            text="Найти",
            width=100,
            height=32,
            corner_radius=8,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
            command=self._apply_filters,
        ).pack(side="right")

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def refresh(self) -> None:
        genres = ["Все жанры"] + self.app.catalog_service.get_genres()
        self.genre_menu.configure(values=genres)
        if self.genre_var.get() not in genres:
            self.genre_var.set("Все жанры")
        self._apply_filters()

    def _parse_min_rating(self) -> float:
        mapping = {
            "Рейтинг: любой": 0.0,
            "От 3.0 ★": 3.0,
            "От 4.0 ★": 4.0,
            "От 4.5 ★": 4.5,
        }
        return mapping.get(self.rating_var.get(), 0.0)

    def _reset_filters(self) -> None:
        self.search_entry.delete(0, "end")
        self.author_entry.delete(0, "end")
        self.genre_var.set("Все жанры")
        self.rating_var.set("Рейтинг: любой")
        self.unread_var.set(False)
        self._apply_filters()

    def _apply_filters(self) -> None:
        books = self.app.catalog_service.search_catalog(
            user_id=self.app.current_user.id,
            query=self.search_entry.get(),
            author=self.author_entry.get(),
            genre=self.genre_var.get(),
            min_rating=self._parse_min_rating(),
            unread_on_shelf=self.unread_var.get(),
        )
        self.count_label.configure(text=f"Найдено книг: {len(books)}")
        self._render_books(books)

    def _render_books(self, books: list[Book]) -> None:
        for widget in self.list_frame.winfo_children():
            widget.destroy()

        if not books:
            empty = ctk.CTkFrame(
                self.list_frame,
                fg_color=COLORS["surface"],
                corner_radius=14,
                border_width=1,
                border_color=COLORS["border"],
            )
            empty.pack(fill="x", pady=12, padx=4)
            ctk.CTkLabel(
                empty,
                text="По заданным фильтрам книги не найдены.\nПопробуйте сбросить фильтры или добавьте новую книгу.",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            ).pack(pady=36)
            return

        for book in books:
            self._create_book_card(book)

    def _create_book_card(self, book: Book) -> None:
        card = ctk.CTkFrame(
            self.list_frame,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", pady=6, padx=4)

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="x", padx=18, pady=14)

        info = ctk.CTkFrame(body, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True)

        title_row = ctk.CTkFrame(info, fg_color="transparent")
        title_row.pack(anchor="w")
        ctk.CTkLabel(title_row, text=book.title, font=FONTS["h2"], text_color=COLORS["text"]).pack(side="left")

        ctk.CTkLabel(
            title_row,
            text=f"  {book.genre}  ",
            font=FONTS["caption"],
            fg_color="#F1F5F9",
            text_color=COLORS["text_muted"],
            corner_radius=6,
        ).pack(side="left", padx=(10, 0))

        if book.user_status:
            bg_c, fg_c = STATUS_COLORS[book.user_status]
            ctk.CTkLabel(
                title_row,
                text=f"  {STATUS_LABELS[book.user_status]}  ",
                font=FONTS["caption"],
                fg_color=bg_c,
                text_color=fg_c,
                corner_radius=6,
            ).pack(side="left", padx=(8, 0))

        rating_str = f"★ {book.avg_rating:.1f} ({book.ratings_count} оц.)" if book.ratings_count else "★ Нет оценок"
        meta_text = f"{book.author}   •   {book.total_pages} стр.   •   Рейтинг клуба: {rating_str}"
        ctk.CTkLabel(info, text=meta_text, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(
            anchor="w", pady=(4, 0)
        )

        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.pack(side="right")

        if book.user_status is None:
            ctk.CTkButton(
                actions,
                text="В планы",
                width=96,
                height=34,
                corner_radius=8,
                fg_color=COLORS["primary_soft"],
                hover_color="#E0E7FF",
                text_color=COLORS["primary"],
                font=FONTS["body_bold"],
                command=lambda b=book: self._add_to_shelf(b, "planned"),
            ).pack(side="left", padx=(0, 8))

            ctk.CTkButton(
                actions,
                text="Читать",
                width=96,
                height=34,
                corner_radius=8,
                fg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                font=FONTS["body_bold"],
                command=lambda b=book: self._add_to_shelf(b, "reading"),
            ).pack(side="left")
        else:
            ctk.CTkButton(
                actions,
                text="Открыть на полке →",
                width=160,
                height=34,
                corner_radius=8,
                fg_color="transparent",
                border_width=1,
                border_color=COLORS["primary"],
                text_color=COLORS["primary"],
                hover_color=COLORS["primary_soft"],
                font=FONTS["body_bold"],
                command=lambda: self.app.show_view("shelf"),
            ).pack(side="left")

    def _add_to_shelf(self, book: Book, status: str) -> None:
        try:
            self.app.catalog_service.add_or_update_shelf(
                user_id=self.app.current_user.id, book_id=book.id, status=status
            )
            self.app.notify(f"Книга «{book.title}» добавлена на полку ({STATUS_LABELS[status]}).")
            self.refresh()
        except AppError as exc:
            self.app.notify(str(exc), error=True)

    def _open_add_book_dialog(self) -> None:
        owner = self.winfo_toplevel()
        dialog = ctk.CTkToplevel(owner)
        dialog.title("Добавить книгу в каталог")
        dialog.configure(fg_color=COLORS["bg"])
        dialog.transient(owner)

        card = ctk.CTkFrame(
            dialog,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=22, pady=18)

        ctk.CTkLabel(inner, text="Новая книга в каталоге", font=FONTS["h2"], text_color=COLORS["text"]).pack(
            anchor="w", pady=(0, 12)
        )

        entries: dict[str, ctk.CTkEntry] = {}
        fields = [
            ("title", "Название", "Например, Три товарища"),
            ("author", "Автор", "Например, Эрих Мария Ремарк"),
            ("genre", "Жанр", "Например, Классика / Фантастика"),
            ("pages", "Количество страниц", "Например, 480"),
        ]
        for key, label, placeholder in fields:
            ctk.CTkLabel(inner, text=label, font=FONTS["small"], text_color=COLORS["text"]).pack(anchor="w")
            entry = ctk.CTkEntry(
                inner,
                width=360,
                height=36,
                corner_radius=8,
                border_color=COLORS["border"],
                fg_color="#FFFFFF",
                text_color=COLORS["text"],
                placeholder_text=placeholder,
                font=FONTS["body"],
            )
            entry.pack(fill="x", pady=(3, 10))
            entries[key] = entry

        err_label = ctk.CTkLabel(inner, text="", font=FONTS["caption"], text_color=COLORS["danger"], wraplength=350)
        err_label.pack(anchor="w", pady=(0, 6))

        submitted = {"done": False}

        def save(_event=None):
            if submitted["done"]:
                return
            raw_pages = entries["pages"].get().strip()
            try:
                pages_int = int(raw_pages)
            except ValueError:
                err_label.configure(text="Количество страниц должно быть целым числом.")
                return

            try:
                book = self.app.catalog_service.add_book_to_catalog(
                    title=entries["title"].get(),
                    author=entries["author"].get(),
                    genre=entries["genre"].get(),
                    total_pages=pages_int,
                    added_by=self.app.current_user.id,
                )
                submitted["done"] = True
                dialog.destroy()
                self.app.notify(f"Книга «{book.title}» добавлена в общий каталог.")
                self.refresh()
            except AppError as exc:
                err_label.configure(text=str(exc))

        btns = ctk.CTkFrame(inner, fg_color="transparent")
        btns.pack(fill="x", pady=(8, 0))
        ctk.CTkButton(
            btns,
            text="Отмена",
            width=115,
            height=38,
            corner_radius=8,
            fg_color="transparent",
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color="#F1F5F9",
            font=FONTS["body"],
            command=dialog.destroy,
        ).pack(side="left")

        ctk.CTkButton(
            btns,
            text="Сохранить",
            width=145,
            height=38,
            corner_radius=8,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
            command=save,
        ).pack(side="right")

        dialog.bind("<Return>", save)
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        fit_and_center_dialog(dialog, owner, min_width=440, min_height=450)
        dialog.grab_set()
        dialog.after(80, entries["title"].focus_set)