import customtkinter as ctk

from ui.theme import COLORS, FONTS


SECTIONS = [
    (
        "1. Каталог книг и многоуровневая фильтрация",
        "В разделе «Каталог книг» доступны все книги книжного клуба. Вы можете искать книги по названию или автору, "
        "фильтровать по жанру, минимальному рейтингу сообщества (рассчитывается автоматически по оценкам пользователей) "
        "и включить фильтр «Только непрочитанное на моей полке». Новую книгу можно добавить кнопкой «+ Добавить книгу».",
    ),
    (
        "2. Моя полка и трекинг темпа чтения",
        "Добавьте книгу с каталога на полку со статусом «В планах» или «Читаю». Нажимайте «+ Записать чтение», чтобы "
        "фиксировать прочитанные страницы. Приложение вычисляет вашу среднюю скорость (страниц в активный день) и "
        "автоматически прогнозирует дату окончания книги. Когда текущая страница достигает конца книги, статус сам "
        "меняется на «Прочитано».",
    ),
    (
        "3. Сборник цитат и заметок",
        "Сохраняйте понравившиеся цитаты с указанием номера страницы или пишите полноценные рецензии. Добавляйте теги "
        "через запятую для быстрого поиска, редактируйте записи кнопкой «Изменить». Чтобы выгрузить подборку по "
        "конкретной книге, выберите её в фильтре и нажмите «Экспорт по книге» (поддерживаются форматы .txt и .md).",
    ),
    (
        "4. Годовой челлендж чтения и инфографика",
        "Установите личную цель на год (например, 20 или 30 книг). Прогресс, статистика страниц и графики по месяцам "
        "и жанрам обновляются автоматически по мере завершения книг. Кнопка «Выгрузить PNG-инфографику» формирует "
        "готовый итоговый отчёт года в виде изображения.",
    ),
    (
        "5. Горячие клавиши и быстрые действия",
        "• Enter — быстрое сохранение в модальных окнах (добавление книги, запись страниц, смена статуса) и поиск в фильтрах.\n"
        "• Ctrl + Enter — сохранение цитаты или рецензии при вводе многострочного текста.\n"
        "• Esc — быстрое закрытие любого модального окна без сохранения изменений.",
    ),
]


class HelpView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"])
        self.app = app
        self._build_ui()

    def _build_ui(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 14))

        ctk.CTkLabel(header, text="Справка по работе с BookClub", font=FONTS["h1"], text_color=COLORS["text"]).pack(
            anchor="w"
        )
        ctk.CTkLabel(
            header,
            text="Краткое руководство по всем возможностям цифровой библиотеки",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")

        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=24, pady=(0, 20))

        for title, body in SECTIONS:
            card = ctk.CTkFrame(
                scroll,
                fg_color=COLORS["surface"],
                corner_radius=14,
                border_width=1,
                border_color=COLORS["border"],
            )
            card.pack(fill="x", pady=6, padx=4)

            ctk.CTkLabel(card, text=title, font=FONTS["h2"], text_color=COLORS["primary"]).pack(
                anchor="w", padx=20, pady=(14, 4)
            )
            ctk.CTkLabel(
                card,
                text=body,
                font=FONTS["body"],
                text_color=COLORS["text"],
                wraplength=840,
                justify="left",
                anchor="w",
            ).pack(fill="x", padx=20, pady=(0, 16))

    def refresh(self) -> None:
        pass
