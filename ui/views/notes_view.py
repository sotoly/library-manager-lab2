from tkinter import filedialog, messagebox
import customtkinter as ctk

from models.entities import Book, ReviewNote
from services.exceptions import AppError
from ui.theme import COLORS, FONTS, fit_and_center_dialog


class NotesView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"])
        self.app = app
        self.books_by_label: dict[str, Book] = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 14))

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left")
        ctk.CTkLabel(left, text="Цитаты и заметки", font=FONTS["h1"], text_color=COLORS["text"]).pack(anchor="w")
        ctk.CTkLabel(
            left,
            text="Сохраняйте цитаты с номером страницы, тегируйте мысли и экспортируйте подборки по книге",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")

        ctk.CTkButton(
            header,
            text="+ Добавить запись",
            height=38,
            corner_radius=10,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
            command=self._open_add_note_dialog,
        ).pack(side="right")

        filter_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        filter_card.pack(fill="x", padx=28, pady=(0, 14))

        row = ctk.CTkFrame(filter_card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=12)

        self.book_var = ctk.StringVar(value="Все книги")
        self.book_menu = ctk.CTkOptionMenu(
            row,
            width=250,
            height=36,
            corner_radius=8,
            fg_color="#F8FAFC",
            button_color=COLORS["border"],
            button_hover_color="#CBD5E1",
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            variable=self.book_var,
            values=["Все книги"],
            command=lambda _v: self._apply_filters(),
        )
        self.book_menu.pack(side="left", padx=(0, 10))

        self.type_var = ctk.StringVar(value="Все типы")
        self.type_menu = ctk.CTkOptionMenu(
            row,
            width=130,
            height=36,
            corner_radius=8,
            fg_color="#F8FAFC",
            button_color=COLORS["border"],
            button_hover_color="#CBD5E1",
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            variable=self.type_var,
            values=["Все типы", "Цитаты", "Рецензии"],
            command=lambda _v: self._apply_filters(),
        )
        self.type_menu.pack(side="left", padx=(0, 10))

        self.tag_entry = ctk.CTkEntry(
            row,
            placeholder_text="Поиск по тегу (например, смысл)",
            height=36,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        self.tag_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.tag_entry.bind("<Return>", lambda _e: self._apply_filters())

        ctk.CTkButton(
            row,
            text="Найти",
            width=85,
            height=36,
            corner_radius=8,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
            command=self._apply_filters,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            row,
            text="Экспорт по книге",
            width=145,
            height=36,
            corner_radius=8,
            fg_color=COLORS["primary_soft"],
            hover_color="#E0E7FF",
            text_color=COLORS["primary"],
            font=FONTS["body_bold"],
            command=self._export_selected_book,
        ).pack(side="left")

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def refresh(self) -> None:
        all_books = self.app.catalog_service.search_catalog(user_id=self.app.current_user.id)
        self.books_by_label = {f"{b.title} — {b.author}": b for b in all_books}
        values = ["Все книги"] + list(self.books_by_label.keys())
        self.book_menu.configure(values=values)
        if self.book_var.get() not in values:
            self.book_var.set("Все книги")
        self._apply_filters()

    def _selected_book(self) -> Book | None:
        return self.books_by_label.get(self.book_var.get())

    def _apply_filters(self) -> None:
        selected_book = self._selected_book()
        type_map = {"Все типы": None, "Цитаты": "quote", "Рецензии": "review"}
        notes = self.app.notes_service.list_notes(
            user_id=self.app.current_user.id,
            book_id=selected_book.id if selected_book else None,
            entry_type=type_map[self.type_var.get()],
            tag_filter=self.tag_entry.get(),
        )
        self._render_notes(notes)

    def _render_notes(self, notes: list[ReviewNote]) -> None:
        for w in self.list_frame.winfo_children():
            w.destroy()

        if not notes:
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
                text="Заметок и цитат пока нет.\nНажмите «+ Добавить запись», чтобы сохранить первую цитату или рецензию.",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            ).pack(pady=36)
            return

        for note in notes:
            self._create_note_card(note)

    def _create_note_card(self, note: ReviewNote) -> None:
        card = ctk.CTkFrame(
            self.list_frame,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", pady=6, padx=4)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=14)

        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.pack(fill="x")

        is_quote = note.entry_type == "quote"
        pill_bg = COLORS["primary_soft"] if is_quote else COLORS["success_soft"]
        pill_fg = COLORS["primary"] if is_quote else COLORS["success"]
        pill_text = "  Цитата  " if is_quote else "  Рецензия  "

        ctk.CTkLabel(
            top,
            text=pill_text,
            font=FONTS["caption"],
            fg_color=pill_bg,
            text_color=pill_fg,
            corner_radius=6,
        ).pack(side="left")

        book_info = f"{note.book_title} ({note.book_author})"
        if note.page_number:
            book_info += f"  •  стр. {note.page_number}"
        ctk.CTkLabel(top, text=book_info, font=FONTS["body_bold"], text_color=COLORS["text"]).pack(
            side="left", padx=(10, 0)
        )

        ctk.CTkButton(
            top,
            text="Удалить",
            width=76,
            height=28,
            corner_radius=7,
            fg_color=COLORS["danger_soft"],
            hover_color="#FEE2E2",
            text_color=COLORS["danger"],
            font=FONTS["caption"],
            command=lambda n=note: self._confirm_delete(n),
        ).pack(side="right")

        ctk.CTkButton(
            top,
            text="Изменить",
            width=84,
            height=28,
            corner_radius=7,
            fg_color="#F8FAFC",
            border_width=1,
            border_color=COLORS["border"],
            hover_color="#F1F5F9",
            text_color=COLORS["text"],
            font=FONTS["caption"],
            command=lambda n=note: self._open_edit_note_dialog(n),
        ).pack(side="right", padx=(0, 8))

        ctk.CTkLabel(top, text=note.created_at, font=FONTS["caption"], text_color=COLORS["text_muted"]).pack(
            side="right", padx=(0, 12)
        )

        display_text = f"«{note.content}»" if is_quote else note.content
        text_box = ctk.CTkFrame(inner, fg_color="#F8FAFC", corner_radius=10)
        text_box.pack(fill="x", pady=(10, 8))
        ctk.CTkLabel(
            text_box,
            text=display_text,
            font=("Segoe UI", 13, "italic") if is_quote else FONTS["body"],
            text_color=COLORS["text"],
            wraplength=820,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=14, pady=10)

        if note.tags:
            tags_row = ctk.CTkFrame(inner, fg_color="transparent")
            tags_row.pack(anchor="w")
            for tag in [t.strip() for t in note.tags.split(",") if t.strip()]:
                ctk.CTkLabel(
                    tags_row,
                    text=f"  #{tag}  ",
                    font=FONTS["caption"],
                    fg_color="#F1F5F9",
                    text_color=COLORS["text_muted"],
                    corner_radius=6,
                ).pack(side="left", padx=(0, 6))

    def _open_add_note_dialog(self) -> None:
        if not self.books_by_label:
            self.app.notify("Сначала добавьте хотя бы одну книгу в каталог.", error=True)
            return

        owner = self.winfo_toplevel()
        dialog = ctk.CTkToplevel(owner)
        dialog.title("Новая цитата или рецензия")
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

        ctk.CTkLabel(inner, text="Добавить запись", font=FONTS["h2"], text_color=COLORS["text"]).pack(
            anchor="w", pady=(0, 12)
        )

        book_names = list(self.books_by_label.keys())
        default_book = self.book_var.get() if self.book_var.get() in self.books_by_label else book_names[0]
        book_var = ctk.StringVar(value=default_book)

        ctk.CTkLabel(inner, text="Книга", font=FONTS["small"], text_color=COLORS["text"]).pack(anchor="w")
        ctk.CTkOptionMenu(
            inner,
            width=420,
            height=36,
            corner_radius=8,
            fg_color="#F8FAFC",
            button_color=COLORS["border"],
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            variable=book_var,
            values=book_names,
        ).pack(fill="x", pady=(3, 10))

        row_meta = ctk.CTkFrame(inner, fg_color="transparent")
        row_meta.pack(fill="x", pady=(0, 10))

        type_var = ctk.StringVar(value="Цитата")
        left_m = ctk.CTkFrame(row_meta, fg_color="transparent")
        left_m.pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkLabel(left_m, text="Тип записи", font=FONTS["small"], text_color=COLORS["text"]).pack(anchor="w")
        ctk.CTkOptionMenu(
            left_m,
            height=36,
            corner_radius=8,
            fg_color="#F8FAFC",
            button_color=COLORS["border"],
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            variable=type_var,
            values=["Цитата", "Рецензия"],
        ).pack(fill="x", pady=(3, 0))

        right_m = ctk.CTkFrame(row_meta, fg_color="transparent")
        right_m.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(right_m, text="Страница (необязательно)", font=FONTS["small"], text_color=COLORS["text"]).pack(
            anchor="w"
        )
        page_entry = ctk.CTkEntry(
            right_m,
            height=36,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            placeholder_text="Например, 142",
            font=FONTS["body"],
        )
        page_entry.pack(fill="x", pady=(3, 0))

        ctk.CTkLabel(inner, text="Текст цитаты или рецензии", font=FONTS["small"], text_color=COLORS["text"]).pack(
            anchor="w"
        )
        content_box = ctk.CTkTextbox(
            inner,
            width=420,
            height=120,
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        content_box.pack(fill="x", pady=(3, 10))

        ctk.CTkLabel(inner, text="Теги (через запятую)", font=FONTS["small"], text_color=COLORS["text"]).pack(
            anchor="w"
        )
        tags_entry = ctk.CTkEntry(
            inner,
            height=36,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            placeholder_text="философия, любимое, финал",
            font=FONTS["body"],
        )
        tags_entry.pack(fill="x", pady=(3, 6))

        err_label = ctk.CTkLabel(inner, text="", font=FONTS["caption"], text_color=COLORS["danger"], wraplength=410)
        err_label.pack(anchor="w", pady=(0, 4))

        submitted = {"done": False}

        def save(_event=None):
            if submitted["done"]:
                return "break"
            book = self.books_by_label[book_var.get()]
            entry_type = "quote" if type_var.get() == "Цитата" else "review"
            raw_page = page_entry.get().strip()
            page_num = None
            if raw_page:
                try:
                    page_num = int(raw_page)
                except ValueError:
                    err_label.configure(text="Номер страницы должен быть целым числом.")
                    return "break"

            try:
                self.app.notes_service.add_note(
                    user_id=self.app.current_user.id,
                    book_id=book.id,
                    entry_type=entry_type,
                    content=content_box.get("1.0", "end"),
                    page_number=page_num,
                    tags=tags_entry.get(),
                )
                submitted["done"] = True
                dialog.destroy()
                self.app.notify("Запись успешно сохранена.")
                self.refresh()
            except AppError as exc:
                err_label.configure(text=str(exc))
            return "break"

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

        ctk.CTkLabel(
            btns,
            text="Ctrl+Enter — сохранить",
            font=FONTS["caption"],
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=12)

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

        page_entry.bind("<Return>", save)
        tags_entry.bind("<Return>", save)
        dialog.bind("<Control-Return>", save)
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        fit_and_center_dialog(dialog, owner, min_width=500, min_height=510)
        dialog.grab_set()
        dialog.after(80, content_box.focus_set)

    def _open_edit_note_dialog(self, note: ReviewNote) -> None:
        owner = self.winfo_toplevel()
        dialog = ctk.CTkToplevel(owner)
        dialog.title("Редактировать запись")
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

        label_type = "Цитата" if note.entry_type == "quote" else "Рецензия"
        ctk.CTkLabel(
            inner,
            text=f"Редактирование: {label_type}",
            font=FONTS["h2"],
            text_color=COLORS["text"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            inner,
            text=f"{note.book_title} — {note.book_author}",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(2, 12))

        ctk.CTkLabel(inner, text="Страница (необязательно)", font=FONTS["small"], text_color=COLORS["text"]).pack(
            anchor="w"
        )
        page_entry = ctk.CTkEntry(
            inner,
            width=420,
            height=36,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        if note.page_number is not None:
            page_entry.insert(0, str(note.page_number))
        page_entry.pack(fill="x", pady=(3, 10))

        ctk.CTkLabel(inner, text="Текст записи", font=FONTS["small"], text_color=COLORS["text"]).pack(anchor="w")
        content_box = ctk.CTkTextbox(
            inner,
            width=420,
            height=130,
            corner_radius=8,
            border_width=1,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        content_box.insert("1.0", note.content)
        content_box.pack(fill="x", pady=(3, 10))

        ctk.CTkLabel(inner, text="Теги (через запятую)", font=FONTS["small"], text_color=COLORS["text"]).pack(
            anchor="w"
        )
        tags_entry = ctk.CTkEntry(
            inner,
            height=36,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        tags_entry.insert(0, note.tags)
        tags_entry.pack(fill="x", pady=(3, 6))

        err_label = ctk.CTkLabel(inner, text="", font=FONTS["caption"], text_color=COLORS["danger"], wraplength=410)
        err_label.pack(anchor="w", pady=(0, 4))

        submitted = {"done": False}

        def save(_event=None):
            if submitted["done"]:
                return "break"
            raw_page = page_entry.get().strip()
            page_num = None
            if raw_page:
                try:
                    page_num = int(raw_page)
                except ValueError:
                    err_label.configure(text="Номер страницы должен быть целым числом.")
                    return "break"

            try:
                self.app.notes_service.update_note(
                    user_id=self.app.current_user.id,
                    note_id=note.id,
                    content=content_box.get("1.0", "end"),
                    page_number=page_num,
                    tags=tags_entry.get(),
                )
                submitted["done"] = True
                dialog.destroy()
                self.app.notify("Запись обновлена.")
                self.refresh()
            except AppError as exc:
                err_label.configure(text=str(exc))
            return "break"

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

        ctk.CTkLabel(
            btns,
            text="Ctrl+Enter — сохранить",
            font=FONTS["caption"],
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=12)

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

        page_entry.bind("<Return>", save)
        tags_entry.bind("<Return>", save)
        dialog.bind("<Control-Return>", save)
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        fit_and_center_dialog(dialog, owner, min_width=500, min_height=470)
        dialog.grab_set()
        dialog.after(80, content_box.focus_set)

    def _export_selected_book(self) -> None:
        book = self._selected_book()
        if book is None:
            self.app.notify("Выберите конкретную книгу в фильтре слева, чтобы экспортировать её цитаты.", error=True)
            return

        file_path = filedialog.asksaveasfilename(
            title="Экспорт заметок и цитат по книге",
            defaultextension=".txt",
            initialfile=f"quotes_{book.title}.txt",
            filetypes=[("Текстовый файл (*.txt)", "*.txt"), ("Markdown (*.md)", "*.md")],
        )
        if not file_path:
            return

        try:
            saved = self.app.notes_service.export_book_notes(
                user_id=self.app.current_user.id,
                book_id=book.id,
                file_path=file_path,
                only_quotes=(self.type_var.get() == "Цитаты"),
            )
            self.app.notify(f"Экспорт завершён: {saved.name}")
        except AppError as exc:
            self.app.notify(str(exc), error=True)

    def _confirm_delete(self, note: ReviewNote) -> None:
        if messagebox.askyesno("Удаление записи", "Удалить выбранную цитату/рецензию без возможности восстановления?"):
            self.app.notes_service.delete_note(self.app.current_user.id, note.id)
            self.app.notify("Запись удалена.")
            self.refresh()