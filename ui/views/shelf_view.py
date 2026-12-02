from datetime import date
from tkinter import messagebox
import customtkinter as ctk

from models.entities import UserBook
from services.exceptions import AppError
from ui.theme import COLORS, FONTS, STATUS_COLORS, STATUS_LABELS, fit_and_center_dialog


class ShelfView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"])
        self.app = app
        self.current_filter = "all"
        self.filter_buttons: dict[str, ctk.CTkButton] = {}
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 14))

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left")
        ctk.CTkLabel(left, text="Моя полка и темп чтения", font=FONTS["h1"], text_color=COLORS["text"]).pack(
            anchor="w"
        )
        ctk.CTkLabel(
            left,
            text="Фиксируйте прочитанные страницы — система автоматически рассчитает дату окончания книги",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")

        self.speed_badge = ctk.CTkLabel(
            header,
            text="  Средний темп: 0.0 стр/день  ",
            font=FONTS["body_bold"],
            fg_color=COLORS["primary_soft"],
            text_color=COLORS["primary"],
            corner_radius=10,
            height=36,
        )
        self.speed_badge.pack(side="right")

        tabs = ctk.CTkFrame(self, fg_color="transparent")
        tabs.pack(fill="x", padx=28, pady=(0, 12))

        for code, title in [("all", "Все"), ("reading", "Читаю"), ("planned", "В планах"), ("completed", "Прочитано")]:
            btn = ctk.CTkButton(
                tabs,
                text=title,
                width=110,
                height=34,
                corner_radius=8,
                font=FONTS["body_bold"],
                command=lambda c=code: self._set_filter(c),
            )
            btn.pack(side="left", padx=(0, 8))
            self.filter_buttons[code] = btn

        self.list_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.list_frame.pack(fill="both", expand=True, padx=24, pady=(0, 20))

    def _set_filter(self, code: str) -> None:
        self.current_filter = code
        self.refresh()

    def _update_tab_styles(self) -> None:
        for code, btn in self.filter_buttons.items():
            if code == self.current_filter:
                btn.configure(
                    fg_color=COLORS["primary"],
                    text_color="#FFFFFF",
                    hover_color=COLORS["primary_hover"],
                    border_width=0,
                )
            else:
                btn.configure(
                    fg_color=COLORS["surface"],
                    text_color=COLORS["text"],
                    hover_color="#F1F5F9",
                    border_width=1,
                    border_color=COLORS["border"],
                )

    def refresh(self) -> None:
        self._update_tab_styles()
        avg_speed = self.app.reading_service.get_user_average_speed(self.app.current_user.id)
        self.speed_badge.configure(text=f"  Средний темп: {avg_speed:.1f} стр/день  ")

        books = self.app.catalog_service.get_user_shelf(
            user_id=self.app.current_user.id,
            status=None if self.current_filter == "all" else self.current_filter,
        )
        self._render_shelf(books)

    def _render_shelf(self, items: list[UserBook]) -> None:
        for w in self.list_frame.winfo_children():
            w.destroy()

        if not items:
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
                text="На полке пока пусто.\nПерейдите в «Каталог книг» и добавьте первую книгу для чтения.",
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
            ).pack(pady=36)
            return

        for ub in items:
            self._create_shelf_card(ub)

    def _create_shelf_card(self, ub: UserBook) -> None:
        report = self.app.reading_service.get_book_pace_report(self.app.current_user.id, ub.book_id)

        card = ctk.CTkFrame(
            self.list_frame,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        card.pack(fill="x", pady=7, padx=4)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=20, pady=16)

        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.pack(fill="x")

        title_box = ctk.CTkFrame(top, fg_color="transparent")
        title_box.pack(side="left", fill="x", expand=True)

        row_t = ctk.CTkFrame(title_box, fg_color="transparent")
        row_t.pack(anchor="w")
        ctk.CTkLabel(row_t, text=ub.title, font=FONTS["h2"], text_color=COLORS["text"]).pack(side="left")

        bg_c, fg_c = STATUS_COLORS[ub.status]
        ctk.CTkLabel(
            row_t,
            text=f"  {STATUS_LABELS[ub.status]}  ",
            font=FONTS["caption"],
            fg_color=bg_c,
            text_color=fg_c,
            corner_radius=6,
        ).pack(side="left", padx=(10, 0))

        if ub.rating:
            ctk.CTkLabel(
                row_t,
                text=f"  ★ {ub.rating}/5  ",
                font=FONTS["caption"],
                fg_color="#FEF3C7",
                text_color="#B45309",
                corner_radius=6,
            ).pack(side="left", padx=(8, 0))

        ctk.CTkLabel(
            title_box,
            text=f"{ub.author}   •   {ub.genre}",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(2, 0))

        actions = ctk.CTkFrame(top, fg_color="transparent")
        actions.pack(side="right")

        if ub.status != "completed":
            ctk.CTkButton(
                actions,
                text="+ Записать чтение",
                width=148,
                height=34,
                corner_radius=8,
                fg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                font=FONTS["body_bold"],
                command=lambda item=ub: self._open_log_dialog(item),
            ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Статус / Оценка",
            width=128,
            height=34,
            corner_radius=8,
            fg_color="#F8FAFC",
            border_width=1,
            border_color=COLORS["border"],
            text_color=COLORS["text"],
            hover_color="#F1F5F9",
            font=FONTS["small"],
            command=lambda item=ub: self._open_edit_dialog(item),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text="Удалить",
            width=82,
            height=34,
            corner_radius=8,
            fg_color=COLORS["danger_soft"],
            hover_color="#FEE2E2",
            text_color=COLORS["danger"],
            font=FONTS["small"],
            command=lambda item=ub: self._confirm_delete(item),
        ).pack(side="left")

        prog_row = ctk.CTkFrame(inner, fg_color="transparent")
        prog_row.pack(fill="x", pady=(12, 4))

        bar = ctk.CTkProgressBar(
            prog_row,
            height=10,
            corner_radius=5,
            fg_color="#E2E8F0",
            progress_color=COLORS["success"] if ub.status == "completed" else COLORS["primary"],
        )
        bar.pack(side="left", fill="x", expand=True, padx=(0, 12))
        bar.set(min(max(report.progress_percent / 100.0, 0.0), 1.0))

        ctk.CTkLabel(
            prog_row,
            text=f"{ub.current_page} / {ub.total_pages} стр. ({report.progress_percent:.1f}%)",
            font=FONTS["body_bold"],
            text_color=COLORS["text"],
        ).pack(side="right")

        if ub.status == "completed":
            pace_text = f"Книга завершена ({report.estimated_finish_date or 'дата не указана'})."
        elif report.estimated_finish_date is not None:
            pace_text = (
                f"Темп: {report.avg_pages_per_day:.1f} стр/день   •   "
                f"Осталось: {report.remaining_pages} стр.   •   "
                f"Прогноз окончания: {report.estimated_finish_date} (через {report.estimated_days_left} дн.)"
            )
        else:
            pace_text = (
                f"Осталось: {report.remaining_pages} стр.   •   "
                f"Зафиксируйте первую сессию чтения, чтобы рассчитать дату окончания."
            )

        ctk.CTkLabel(inner, text=pace_text, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(anchor="w")

    def _open_log_dialog(self, ub: UserBook) -> None:
        owner = self.winfo_toplevel()
        dialog = ctk.CTkToplevel(owner)
        dialog.title("Зафиксировать чтение")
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

        ctk.CTkLabel(inner, text=ub.title, font=FONTS["h2"], text_color=COLORS["text"], wraplength=350).pack(anchor="w")
        remaining = ub.total_pages - ub.current_page
        ctk.CTkLabel(
            inner,
            text=f"Текущая страница: {ub.current_page} из {ub.total_pages} (осталось {remaining} стр.)",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", pady=(3, 14))

        ctk.CTkLabel(
            inner, text="Сколько страниц прочитано сейчас?", font=FONTS["small"], text_color=COLORS["text"]
        ).pack(anchor="w")
        pages_entry = ctk.CTkEntry(
            inner,
            width=350,
            height=38,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            placeholder_text=f"От 1 до {remaining}",
            font=FONTS["body"],
        )
        pages_entry.pack(fill="x", pady=(4, 12))

        ctk.CTkLabel(inner, text="Дата (ГГГГ-ММ-ДД)", font=FONTS["small"], text_color=COLORS["text"]).pack(anchor="w")
        date_entry = ctk.CTkEntry(
            inner,
            width=350,
            height=38,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        date_entry.insert(0, date.today().isoformat())
        date_entry.pack(fill="x", pady=(4, 8))

        err_label = ctk.CTkLabel(inner, text="", font=FONTS["caption"], text_color=COLORS["danger"], wraplength=350)
        err_label.pack(anchor="w", pady=(0, 6))

        submitted = {"done": False}

        def save(_event=None):
            if submitted["done"]:
                return
            try:
                pages = int(pages_entry.get().strip())
            except ValueError:
                err_label.configure(text="Введите целое положительное число страниц.")
                return
            try:
                report = self.app.reading_service.log_pages_read(
                    user_id=self.app.current_user.id,
                    book_id=ub.book_id,
                    pages_read=pages,
                    session_date=date_entry.get().strip(),
                )
                submitted["done"] = True
                dialog.destroy()
                if report.user_book.status == "completed":
                    self.app.notify(f"Поздравляем! Книга «{ub.title}» полностью прочитана!")
                else:
                    self.app.notify(
                        f"Записано +{pages} стр. Прогноз окончания: {report.estimated_finish_date}."
                    )
                self.refresh()
            except AppError as exc:
                err_label.configure(text=str(exc))

        btns = ctk.CTkFrame(inner, fg_color="transparent")
        btns.pack(fill="x", pady=(10, 0))
        ctk.CTkButton(
            btns,
            text="Отмена",
            width=110,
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
            width=140,
            height=38,
            corner_radius=8,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
            command=save,
        ).pack(side="right")

        dialog.bind("<Return>", save)
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        fit_and_center_dialog(dialog, owner, min_width=430, min_height=340)
        dialog.grab_set()
        dialog.after(80, pages_entry.focus_set)

    def _open_edit_dialog(self, ub: UserBook) -> None:
        owner = self.winfo_toplevel()
        dialog = ctk.CTkToplevel(owner)
        dialog.title("Статус и оценка книги")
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

        ctk.CTkLabel(inner, text=ub.title, font=FONTS["h2"], text_color=COLORS["text"], wraplength=340).pack(
            anchor="w", pady=(0, 14)
        )

        reverse_status = {v: k for k, v in STATUS_LABELS.items()}
        status_var = ctk.StringVar(value=STATUS_LABELS[ub.status])
        ctk.CTkLabel(inner, text="Статус чтения", font=FONTS["small"], text_color=COLORS["text"]).pack(anchor="w")
        ctk.CTkOptionMenu(
            inner,
            width=340,
            height=38,
            corner_radius=8,
            fg_color="#F8FAFC",
            button_color=COLORS["border"],
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            variable=status_var,
            values=list(STATUS_LABELS.values()),
        ).pack(fill="x", pady=(4, 14))

        rating_var = ctk.StringVar(value=str(ub.rating) if ub.rating else "Без оценки")
        ctk.CTkLabel(
            inner, text="Ваша оценка (влияет на рейтинг клуба)", font=FONTS["small"], text_color=COLORS["text"]
        ).pack(anchor="w")
        ctk.CTkOptionMenu(
            inner,
            width=340,
            height=38,
            corner_radius=8,
            fg_color="#F8FAFC",
            button_color=COLORS["border"],
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            variable=rating_var,
            values=["Без оценки", "1", "2", "3", "4", "5"],
        ).pack(fill="x", pady=(4, 18))

        submitted = {"done": False}

        def save(_event=None):
            if submitted["done"]:
                return
            new_status = reverse_status[status_var.get()]
            raw_r = rating_var.get()
            new_rating = int(raw_r) if raw_r.isdigit() else None
            try:
                self.app.catalog_service.add_or_update_shelf(
                    user_id=self.app.current_user.id,
                    book_id=ub.book_id,
                    status=new_status,
                    rating=new_rating,
                )
                submitted["done"] = True
                dialog.destroy()
                self.app.notify(f"Обновлено: «{ub.title}».")
                self.refresh()
            except AppError as exc:
                self.app.notify(str(exc), error=True)

        btns = ctk.CTkFrame(inner, fg_color="transparent")
        btns.pack(fill="x", pady=(4, 0))
        ctk.CTkButton(
            btns,
            text="Отмена",
            width=110,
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
            width=140,
            height=38,
            corner_radius=8,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
            command=save,
        ).pack(side="right")

        dialog.bind("<Return>", save)
        dialog.bind("<Escape>", lambda _e: dialog.destroy())
        fit_and_center_dialog(dialog, owner, min_width=410, min_height=310)
        dialog.grab_set()

    def _confirm_delete(self, ub: UserBook) -> None:
        ok = messagebox.askyesno(
            "Подтверждение удаления",
            f"Убрать книгу «{ub.title}» с вашей полки?\nИстория сессий чтения этой книги также будет удалена.",
        )
        if ok:
            self.app.catalog_service.remove_from_shelf(self.app.current_user.id, ub.id)
            self.app.notify(f"Книга «{ub.title}» удалена с полки.")
            self.refresh()