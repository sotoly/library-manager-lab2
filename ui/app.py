from tkinter import messagebox
import customtkinter as ctk

from config import APP_TITLE, MIN_WINDOW_SIZE, WINDOW_SIZE
from models.entities import User
from ui.theme import COLORS, FONTS
from ui.views.auth_view import AuthView
from ui.views.catalog_view import CatalogView
from ui.views.challenge_view import ChallengeView
from ui.views.help_view import HelpView
from ui.views.notes_view import NotesView
from ui.views.shelf_view import ShelfView


class BookClubApp(ctk.CTk):
    def __init__(self, auth_service, catalog_service, reading_service, notes_service, challenge_service):
        super().__init__()
        self.auth_service = auth_service
        self.catalog_service = catalog_service
        self.reading_service = reading_service
        self.notes_service = notes_service
        self.challenge_service = challenge_service

        self.current_user: User | None = None
        self.active_view_name: str = ""
        self.nav_buttons: dict[str, ctk.CTkButton] = {}
        self._toast_after_id: str | None = None

        self.title(APP_TITLE)
        self.geometry(WINDOW_SIZE)
        self.minsize(*MIN_WINDOW_SIZE)
        self.configure(fg_color=COLORS["bg"])

        self.root_container = ctk.CTkFrame(self, fg_color=COLORS["bg"])
        self.root_container.pack(fill="both", expand=True)

        self._show_auth_screen()

    def _clear_root(self) -> None:
        if self._toast_after_id is not None:
            self.after_cancel(self._toast_after_id)
            self._toast_after_id = None
        for w in self.root_container.winfo_children():
            w.destroy()

    def _show_auth_screen(self) -> None:
        self._clear_root()
        self.current_user = None
        auth_view = AuthView(self.root_container, self.auth_service, self._on_login_success)
        auth_view.pack(fill="both", expand=True)

    def _on_login_success(self, user: User) -> None:
        self.current_user = user
        self._build_main_shell()
        self.show_view("catalog")
        self.notify(f"Добро пожаловать, {user.login}!")

    def _build_main_shell(self) -> None:
        self._clear_root()

        # Левая боковая панель навигации
        sidebar = ctk.CTkFrame(
            self.root_container,
            width=235,
            corner_radius=0,
            fg_color=COLORS["sidebar"],
            border_width=1,
            border_color=COLORS["border"],
        )
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # Логотип
        logo_box = ctk.CTkFrame(sidebar, fg_color="transparent")
        logo_box.pack(fill="x", padx=22, pady=(24, 24))
        ctk.CTkLabel(logo_box, text="Book", font=FONTS["logo"], text_color=COLORS["text"]).pack(side="left")
        ctk.CTkLabel(logo_box, text="Club", font=FONTS["logo"], text_color=COLORS["primary"]).pack(side="left")

        # Пункты меню
        self.nav_buttons.clear()
        nav_items = [
            ("catalog", "Каталог книг"),
            ("shelf", "Моя полка"),
            ("notes", "Цитаты и заметки"),
            ("challenge", "Челлендж года"),
            ("help", "Справка"),
        ]
        for key, label in nav_items:
            btn = ctk.CTkButton(
                sidebar,
                text=f"  {label}",
                anchor="w",
                height=42,
                corner_radius=10,
                font=FONTS["body_bold"],
                command=lambda k=key: self.show_view(k),
            )
            btn.pack(fill="x", padx=14, pady=3)
            self.nav_buttons[key] = btn

        # Нижняя панель пользователя и кнопка выхода
        bottom = ctk.CTkFrame(sidebar, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=14, pady=18)

        user_pill = ctk.CTkFrame(
            bottom, fg_color="#F8FAFC", corner_radius=10, border_width=1, border_color=COLORS["border"]
        )
        user_pill.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(
            user_pill,
            text="Читатель",
            font=FONTS["caption"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w", padx=12, pady=(8, 0))
        ctk.CTkLabel(
            user_pill,
            text=self.current_user.login,
            font=FONTS["body_bold"],
            text_color=COLORS["text"],
        ).pack(anchor="w", padx=12, pady=(0, 8))

        ctk.CTkButton(
            bottom,
            text="Выйти из аккаунта",
            height=36,
            corner_radius=10,
            fg_color=COLORS["danger_soft"],
            hover_color="#FEE2E2",
            text_color=COLORS["danger"],
            font=FONTS["body_bold"],
            command=self._handle_logout,
        ).pack(fill="x")

        # Правая рабочая область
        self.right_area = ctk.CTkFrame(self.root_container, fg_color=COLORS["bg"])
        self.right_area.pack(side="right", fill="both", expand=True)

        # Полоса системных уведомлений (показывается динамически без обрезки)
        self.toast_frame = ctk.CTkFrame(self.right_area, fg_color="transparent")
        self.toast_label = ctk.CTkLabel(
            self.toast_frame,
            text="",
            font=FONTS["body_bold"],
            corner_radius=10,
            height=38,
        )
        self.toast_label.pack(fill="x")

        self.content_area = ctk.CTkFrame(self.right_area, fg_color=COLORS["bg"])
        self.content_area.pack(fill="both", expand=True)

    def show_view(self, view_name: str) -> None:
        self.active_view_name = view_name
        for key, btn in self.nav_buttons.items():
            if key == view_name:
                btn.configure(
                    fg_color=COLORS["primary_soft"],
                    text_color=COLORS["primary"],
                    hover_color="#E0E7FF",
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLORS["text_muted"],
                    hover_color="#F1F5F9",
                )

        for w in self.content_area.winfo_children():
            w.destroy()

        views_map = {
            "catalog": CatalogView,
            "shelf": ShelfView,
            "notes": NotesView,
            "challenge": ChallengeView,
            "help": HelpView,
        }
        view_cls = views_map[view_name]
        view = view_cls(self.content_area, self)
        view.pack(fill="both", expand=True)

    def notify(self, message: str, error: bool = False) -> None:
        if not hasattr(self, "toast_frame") or not self.toast_frame.winfo_exists():
            return
        if self._toast_after_id is not None:
            self.after_cancel(self._toast_after_id)
            self._toast_after_id = None

        bg = COLORS["danger_soft"] if error else COLORS["success_soft"]
        fg = COLORS["danger"] if error else COLORS["success"]
        self.toast_label.configure(text=f"   {message}   ", fg_color=bg, text_color=fg)
        if not self.toast_frame.winfo_ismapped():
            self.toast_frame.pack(fill="x", padx=28, pady=(12, 0), before=self.content_area)
        self._toast_after_id = self.after(4500, self._hide_toast)

    def _hide_toast(self) -> None:
        self._toast_after_id = None
        if hasattr(self, "toast_frame") and self.toast_frame.winfo_exists():
            self.toast_frame.pack_forget()

    def _handle_logout(self) -> None:
        if messagebox.askyesno("Выход", "Выйти из текущего аккаунта?"):
            self._show_auth_screen()