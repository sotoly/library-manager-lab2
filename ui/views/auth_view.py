import customtkinter as ctk

from services.exceptions import AppError
from ui.theme import COLORS, FONTS


class AuthView(ctk.CTkFrame):
    def __init__(self, master, auth_service, on_login_success):
        super().__init__(master, fg_color=COLORS["bg"])
        self.auth_service = auth_service
        self.on_login_success = on_login_success
        self.is_register_mode = False

        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.place(relx=0.5, rely=0.48, anchor="center")

        # Логотип сверху
        logo_row = ctk.CTkFrame(container, fg_color="transparent")
        logo_row.pack(pady=(0, 22))
        ctk.CTkLabel(logo_row, text="Book", font=("Segoe UI", 26, "bold"), text_color=COLORS["text"]).pack(side="left")
        ctk.CTkLabel(logo_row, text="Club", font=("Segoe UI", 26, "bold"), text_color=COLORS["primary"]).pack(side="left")

        # Белая карточка
        self.card = ctk.CTkFrame(
            container,
            width=400,
            fg_color=COLORS["surface"],
            corner_radius=16,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.card.pack()

        inner = ctk.CTkFrame(self.card, fg_color="transparent", width=340)
        inner.pack(padx=32, pady=30)

        self.title_label = ctk.CTkLabel(inner, text="Вход в BookClub", font=FONTS["h1"], text_color=COLORS["text"])
        self.title_label.pack(anchor="w")

        self.subtitle_label = ctk.CTkLabel(
            inner,
            text="Войдите в свой локальный читательский аккаунт",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        )
        self.subtitle_label.pack(anchor="w", pady=(4, 18))

        # Логин
        ctk.CTkLabel(inner, text="Логин", font=FONTS["body_bold"], text_color=COLORS["text"]).pack(anchor="w")
        self.login_entry = ctk.CTkEntry(
            inner,
            width=336,
            height=40,
            corner_radius=10,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            placeholder_text="Например, reader_01",
            font=FONTS["body"],
        )
        self.login_entry.pack(pady=(4, 12))

        # Пароль
        ctk.CTkLabel(inner, text="Пароль", font=FONTS["body_bold"], text_color=COLORS["text"]).pack(anchor="w")
        self.password_entry = ctk.CTkEntry(
            inner,
            width=336,
            height=40,
            corner_radius=10,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            placeholder_text="Минимум 6 символов",
            show="•",
            font=FONTS["body"],
        )
        self.password_entry.pack(pady=(4, 12))

        # Повтор пароля (только для регистрации)
        self.confirm_frame = ctk.CTkFrame(inner, fg_color="transparent")
        ctk.CTkLabel(
            self.confirm_frame, text="Повторите пароль", font=FONTS["body_bold"], text_color=COLORS["text"]
        ).pack(anchor="w")
        self.confirm_entry = ctk.CTkEntry(
            self.confirm_frame,
            width=336,
            height=40,
            corner_radius=10,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            placeholder_text="Введите пароль ещё раз",
            show="•",
            font=FONTS["body"],
        )
        self.confirm_entry.pack(pady=(4, 12))

        # Блок сообщений (ошибка / успех)
        self.status_label = ctk.CTkLabel(
            inner,
            text="",
            font=FONTS["small"],
            text_color=COLORS["danger"],
            wraplength=330,
            justify="left",
        )
        self.status_label.pack(anchor="w", pady=(0, 8))

        # Основная кнопка
        self.submit_btn = ctk.CTkButton(
            inner,
            text="Войти",
            width=336,
            height=42,
            corner_radius=10,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
            command=self._handle_submit,
        )
        self.submit_btn.pack(pady=(4, 12))

        # Переключение режима
        self.switch_btn = ctk.CTkButton(
            inner,
            text="Зарегистрироваться",
            fg_color="transparent",
            hover_color=COLORS["primary_soft"],
            text_color=COLORS["primary"],
            font=FONTS["body_bold"],
            command=self._toggle_mode,
        )
        self.switch_btn.pack()

        # Enter для быстрой отправки
        self.login_entry.bind("<Return>", lambda _e: self._handle_submit())
        self.password_entry.bind("<Return>", lambda _e: self._handle_submit())
        self.confirm_entry.bind("<Return>", lambda _e: self._handle_submit())

    def _toggle_mode(self) -> None:
        self.is_register_mode = not self.is_register_mode
        self.status_label.configure(text="")
        self.password_entry.delete(0, "end")
        self.confirm_entry.delete(0, "end")

        if self.is_register_mode:
            self.title_label.configure(text="Регистрация")
            self.subtitle_label.configure(text="Создайте аккаунт, чтобы вести библиотеку и челлендж")
            self.confirm_frame.pack(after=self.password_entry, fill="x")
            self.submit_btn.configure(text="Создать аккаунт")
            self.switch_btn.configure(text="Уже есть аккаунт? Войти")
        else:
            self.title_label.configure(text="Вход в BookClub")
            self.subtitle_label.configure(text="Войдите в свой локальный читательский аккаунт")
            self.confirm_frame.pack_forget()
            self.submit_btn.configure(text="Войти")
            self.switch_btn.configure(text="Зарегистрироваться")

    def _handle_submit(self) -> None:
        login = self.login_entry.get()
        password = self.password_entry.get()

        try:
            if self.is_register_mode:
                confirm = self.confirm_entry.get()
                self.auth_service.register(login, password, confirm)
                self._toggle_mode()
                self.login_entry.delete(0, "end")
                self.login_entry.insert(0, login.strip())
                self.status_label.configure(
                    text="Аккаунт создан! Теперь введите пароль для входа.",
                    text_color=COLORS["success"],
                )
            else:
                user = self.auth_service.authenticate(login, password)
                self.on_login_success(user)
        except AppError as exc:
            self.status_label.configure(text=str(exc), text_color=COLORS["danger"])