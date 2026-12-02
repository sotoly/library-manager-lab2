import customtkinter as ctk
from PIL import Image, ImageDraw

from services.exceptions import AppError
from ui.theme import COLORS, FONTS


def _make_eye_icon(opened: bool, color: str) -> ctk.CTkImage:
    """Рисует аккуратную векторную иконку глаза (обычный / перечёркнутый) без проблем Tcl/Emoji."""
    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Внешний контур глаза и зрачок
    draw.ellipse((6, 17, 58, 47), outline=color, width=5)
    draw.ellipse((24, 24, 40, 40), fill=color)

    if not opened:
        draw.line((12, 52, 52, 12), fill=color, width=5)

    resample = getattr(Image, "Resampling", Image).LANCZOS
    small = img.resize((20, 20), resample)
    return ctk.CTkImage(light_image=small, dark_image=small, size=(20, 20))


class AuthView(ctk.CTkFrame):
    def __init__(self, master, auth_service, on_login_success):
        super().__init__(master, fg_color=COLORS["bg"])
        self.auth_service = auth_service
        self.on_login_success = on_login_success
        self.is_register_mode = False
        self._show_password = False
        self._show_confirm = False

        self._icon_eye_show = _make_eye_icon(opened=True, color=COLORS["text_muted"])
        self._icon_eye_hide = _make_eye_icon(opened=False, color=COLORS["primary"])

        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.place(relx=0.5, rely=0.48, anchor="center")

        logo_row = ctk.CTkFrame(container, fg_color="transparent")
        logo_row.pack(pady=(0, 22))
        ctk.CTkLabel(logo_row, text="Book", font=("Segoe UI", 26, "bold"), text_color=COLORS["text"]).pack(side="left")
        ctk.CTkLabel(logo_row, text="Club", font=("Segoe UI", 26, "bold"), text_color=COLORS["primary"]).pack(side="left")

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

        # Пароль + глазик
        ctk.CTkLabel(inner, text="Пароль", font=FONTS["body_bold"], text_color=COLORS["text"]).pack(anchor="w")
        self.password_row = ctk.CTkFrame(inner, fg_color="transparent", width=336)
        self.password_row.pack(pady=(4, 12))

        self.password_entry = ctk.CTkEntry(
            self.password_row,
            width=288,
            height=40,
            corner_radius=10,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            placeholder_text="Минимум 6 символов",
            show="•",
            font=FONTS["body"],
        )
        self.password_entry.pack(side="left", padx=(0, 6))

        self.pw_eye_btn = ctk.CTkButton(
            self.password_row,
            text="",
            image=self._icon_eye_show,
            width=42,
            height=40,
            corner_radius=10,
            fg_color="#F8FAFC",
            hover_color=COLORS["primary_soft"],
            border_width=1,
            border_color=COLORS["border"],
            command=self._toggle_password_visibility,
        )
        self.pw_eye_btn.pack(side="left")

        # Повтор пароля + глазик (только для регистрации)
        self.confirm_frame = ctk.CTkFrame(inner, fg_color="transparent")
        ctk.CTkLabel(
            self.confirm_frame, text="Повторите пароль", font=FONTS["body_bold"], text_color=COLORS["text"]
        ).pack(anchor="w")

        confirm_row = ctk.CTkFrame(self.confirm_frame, fg_color="transparent", width=336)
        confirm_row.pack(pady=(4, 12))

        self.confirm_entry = ctk.CTkEntry(
            confirm_row,
            width=288,
            height=40,
            corner_radius=10,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            placeholder_text="Введите пароль ещё раз",
            show="•",
            font=FONTS["body"],
        )
        self.confirm_entry.pack(side="left", padx=(0, 6))

        self.confirm_eye_btn = ctk.CTkButton(
            confirm_row,
            text="",
            image=self._icon_eye_show,
            width=42,
            height=40,
            corner_radius=10,
            fg_color="#F8FAFC",
            hover_color=COLORS["primary_soft"],
            border_width=1,
            border_color=COLORS["border"],
            command=self._toggle_confirm_visibility,
        )
        self.confirm_eye_btn.pack(side="left")

        self.status_label = ctk.CTkLabel(
            inner,
            text="",
            font=FONTS["small"],
            text_color=COLORS["danger"],
            wraplength=330,
            justify="left",
        )
        self.status_label.pack(anchor="w", pady=(0, 8))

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

        self.login_entry.bind("<Return>", lambda _e: self._handle_submit())
        self.password_entry.bind("<Return>", lambda _e: self._handle_submit())
        self.confirm_entry.bind("<Return>", lambda _e: self._handle_submit())

    def _toggle_password_visibility(self) -> None:
        self._show_password = not self._show_password
        self.password_entry.configure(show="" if self._show_password else "•")
        self.pw_eye_btn.configure(
            image=self._icon_eye_hide if self._show_password else self._icon_eye_show,
            fg_color=COLORS["primary_soft"] if self._show_password else "#F8FAFC",
        )

    def _toggle_confirm_visibility(self) -> None:
        self._show_confirm = not self._show_confirm
        self.confirm_entry.configure(show="" if self._show_confirm else "•")
        self.confirm_eye_btn.configure(
            image=self._icon_eye_hide if self._show_confirm else self._icon_eye_show,
            fg_color=COLORS["primary_soft"] if self._show_confirm else "#F8FAFC",
        )

    def _reset_password_visibility(self) -> None:
        self._show_password = False
        self._show_confirm = False
        self.password_entry.configure(show="•")
        self.confirm_entry.configure(show="•")
        self.pw_eye_btn.configure(image=self._icon_eye_show, fg_color="#F8FAFC")
        self.confirm_eye_btn.configure(image=self._icon_eye_show, fg_color="#F8FAFC")

    def _toggle_mode(self) -> None:
        self.is_register_mode = not self.is_register_mode
        self.status_label.configure(text="")
        self.password_entry.delete(0, "end")
        self.confirm_entry.delete(0, "end")
        self._reset_password_visibility()

        if self.is_register_mode:
            self.title_label.configure(text="Регистрация")
            self.subtitle_label.configure(text="Создайте аккаунт, чтобы вести библиотеку и челлендж")
            self.confirm_frame.pack(after=self.password_row, fill="x")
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
