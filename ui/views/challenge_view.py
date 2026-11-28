from datetime import date
from tkinter import filedialog
import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from services.challenge_service import ChallengeSummary, MONTH_NAMES_RU
from services.exceptions import AppError
from ui.theme import COLORS, FONTS


class ChallengeView(ctk.CTkFrame):
    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"])
        self.app = app
        self.selected_year = date.today().year
        self.chart_canvas: FigureCanvasTkAgg | None = None
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        # Шапка
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 14))

        left = ctk.CTkFrame(header, fg_color="transparent")
        left.pack(side="left")
        ctk.CTkLabel(left, text="Годовой челлендж чтения", font=FONTS["h1"], text_color=COLORS["text"]).pack(
            anchor="w"
        )
        ctk.CTkLabel(
            left,
            text="Ставьте цель на год, следите за прогрессом и выгружайте инфографический отчёт в PNG",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")

        ctk.CTkButton(
            header,
            text="Выгрузить PNG-инфографику",
            height=38,
            corner_radius=10,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
            command=self._export_infographic,
        ).pack(side="right")

        # Панель управления годом и целью
        controls = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        controls.pack(fill="x", padx=28, pady=(0, 14))

        c_row = ctk.CTkFrame(controls, fg_color="transparent")
        c_row.pack(fill="x", padx=18, pady=12)

        ctk.CTkLabel(c_row, text="Год:", font=FONTS["body_bold"], text_color=COLORS["text"]).pack(
            side="left", padx=(0, 8)
        )
        years = [str(y) for y in range(self.selected_year - 2, self.selected_year + 2)]
        self.year_var = ctk.StringVar(value=str(self.selected_year))
        ctk.CTkOptionMenu(
            c_row,
            width=100,
            height=34,
            corner_radius=8,
            fg_color="#F8FAFC",
            button_color=COLORS["border"],
            text_color=COLORS["text"],
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color=COLORS["text"],
            variable=self.year_var,
            values=years,
            command=self._on_year_change,
        ).pack(side="left", padx=(0, 24))

        ctk.CTkLabel(c_row, text="Цель (книг за год):", font=FONTS["body_bold"], text_color=COLORS["text"]).pack(
            side="left", padx=(0, 8)
        )
        self.goal_entry = ctk.CTkEntry(
            c_row,
            width=90,
            height=34,
            corner_radius=8,
            border_color=COLORS["border"],
            fg_color="#FFFFFF",
            text_color=COLORS["text"],
            font=FONTS["body"],
        )
        self.goal_entry.pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            c_row,
            text="Сохранить цель",
            width=135,
            height=34,
            corner_radius=8,
            fg_color=COLORS["primary_soft"],
            hover_color="#E0E7FF",
            text_color=COLORS["primary"],
            font=FONTS["body_bold"],
            command=self._save_goal,
        ).pack(side="left")

        # Строка 4 KPI карточек
        kpi_row = ctk.CTkFrame(self, fg_color="transparent")
        kpi_row.pack(fill="x", padx=28, pady=(0, 12))
        for i in range(4):
            kpi_row.columnconfigure(i, weight=1)

        self.kpi_books = self._make_kpi_card(kpi_row, 0, "Прочитано книг", "0 / 12")
        self.kpi_pages = self._make_kpi_card(kpi_row, 1, "Прочитано страниц", "0")
        self.kpi_genre = self._make_kpi_card(kpi_row, 2, "Любимый жанр", "Нет данных")
        self.kpi_rating = self._make_kpi_card(kpi_row, 3, "Средняя оценка", "—")

        # Карточка прогресса цели
        prog_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        prog_card.pack(fill="x", padx=28, pady=(0, 14))

        p_inner = ctk.CTkFrame(prog_card, fg_color="transparent")
        p_inner.pack(fill="x", padx=20, pady=14)

        p_top = ctk.CTkFrame(p_inner, fg_color="transparent")
        p_top.pack(fill="x", pady=(0, 8))
        self.progress_title = ctk.CTkLabel(p_top, text="Выполнение цели", font=FONTS["body_bold"], text_color=COLORS["text"])
        self.progress_title.pack(side="left")
        self.progress_pct_label = ctk.CTkLabel(p_top, text="0%", font=FONTS["body_bold"], text_color=COLORS["primary"])
        self.progress_pct_label.pack(side="right")

        self.progress_bar = ctk.CTkProgressBar(
            p_inner,
            height=14,
            corner_radius=7,
            fg_color="#E2E8F0",
            progress_color=COLORS["primary"],
        )
        self.progress_bar.pack(fill="x")
        self.progress_bar.set(0.0)

        # Контейнер под встроенные графики Matplotlib
        self.chart_card = ctk.CTkFrame(
            self,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        self.chart_card.pack(fill="both", expand=True, padx=28, pady=(0, 20))

    def _make_kpi_card(self, parent, col: int, title: str, initial_val: str) -> ctk.CTkLabel:
        card = ctk.CTkFrame(
            parent,
            fg_color=COLORS["surface"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
        )
        padx = (0, 8) if col < 3 else (0, 0)
        card.grid(row=0, column=col, sticky="nsew", padx=padx)

        ctk.CTkLabel(card, text=title, font=FONTS["small"], text_color=COLORS["text_muted"]).pack(
            anchor="w", padx=16, pady=(12, 2)
        )
        val_label = ctk.CTkLabel(card, text=initial_val, font=("Segoe UI", 20, "bold"), text_color=COLORS["text"])
        val_label.pack(anchor="w", padx=16, pady=(0, 12))
        return val_label

    def _on_year_change(self, val: str) -> None:
        self.selected_year = int(val)
        self.refresh()

    def _save_goal(self) -> None:
        try:
            target = int(self.goal_entry.get().strip())
        except ValueError:
            self.app.notify("Введите целое положительное число книг.", error=True)
            return

        try:
            self.app.challenge_service.set_yearly_goal(
                user_id=self.app.current_user.id,
                year=self.selected_year,
                target_books=target,
            )
            self.app.notify(f"Цель на {self.selected_year} год обновлена: {target} книг.")
            self.refresh()
        except AppError as exc:
            self.app.notify(str(exc), error=True)

    def refresh(self) -> None:
        summary = self.app.challenge_service.get_summary(
            user_id=self.app.current_user.id,
            year=self.selected_year,
        )
        self.goal_entry.delete(0, "end")
        self.goal_entry.insert(0, str(summary.target_books))

        self.kpi_books.configure(text=f"{summary.completed_books_count} / {summary.target_books}")
        self.kpi_pages.configure(text=f"{summary.total_pages_read:,}".replace(",", " "))
        self.kpi_genre.configure(text=summary.favorite_genre)
        self.kpi_rating.configure(text=f"★ {summary.avg_rating:.1f}" if summary.avg_rating else "—")

        self.progress_title.configure(
            text=f"Прогресс цели на {summary.year} год: прочитано {summary.completed_books_count} из {summary.target_books}"
        )
        self.progress_pct_label.configure(text=f"{summary.progress_percent:.1f}%")
        self.progress_bar.set(min(max(summary.progress_percent / 100.0, 0.0), 1.0))
        self.progress_bar.configure(
            progress_color=COLORS["success"] if summary.progress_percent >= 100 else COLORS["primary"]
        )

        self._render_charts(summary)

    def _render_charts(self, summary: ChallengeSummary) -> None:
        if self.chart_canvas is not None:
            self.chart_canvas.get_tk_widget().destroy()
            self.chart_canvas = None

        fig = Figure(figsize=(9.2, 3.3), dpi=100, facecolor="#FFFFFF")
        ax1 = fig.add_axes([0.07, 0.16, 0.52, 0.70])
        ax1.set_facecolor("#FFFFFF")
        ax1.bar(MONTH_NAMES_RU, summary.books_by_month, color=COLORS["primary"], width=0.58)
        ax1.set_title("Книги по месяцам", fontsize=11, fontweight="bold", color=COLORS["text"], pad=8)
        ax1.yaxis.get_major_locator().set_params(integer=True)
        ax1.grid(axis="y", linestyle="--", alpha=0.35)
        ax1.spines["top"].set_visible(False)
        ax1.spines["right"].set_visible(False)

        ax2 = fig.add_axes([0.65, 0.12, 0.31, 0.76])
        ax2.set_facecolor("#FFFFFF")
        if summary.genres_breakdown:
            labels = list(summary.genres_breakdown.keys())
            vals = list(summary.genres_breakdown.values())
            palette = ["#6366F1", "#10B981", "#F59E0B", "#EC4899", "#3B82F6", "#8B5CF6"]
            ax2.pie(
                vals,
                labels=labels,
                autopct="%1.0f%%",
                startangle=140,
                colors=palette[: len(labels)],
                textprops={"fontsize": 9, "color": COLORS["text"]},
            )
            ax2.set_title("Жанры года", fontsize=11, fontweight="bold", color=COLORS["text"], pad=6)
        else:
            ax2.axis("off")
            ax2.text(
                0.5,
                0.5,
                "Завершите хотя бы одну книгу\nв этом году, чтобы увидеть\nдиаграмму жанров",
                ha="center",
                va="center",
                fontsize=10,
                color=COLORS["text_muted"],
            )

        self.chart_canvas = FigureCanvasTkAgg(fig, master=self.chart_card)
        self.chart_canvas.draw()
        self.chart_canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)

    def _export_infographic(self) -> None:
        file_path = filedialog.asksaveasfilename(
            title="Сохранить инфографический отчёт года",
            defaultextension=".png",
            initialfile=f"bookclub_report_{self.selected_year}.png",
            filetypes=[("Изображение PNG (*.png)", "*.png")],
        )
        if not file_path:
            return
        try:
            saved = self.app.challenge_service.export_infographic_png(
                user_id=self.app.current_user.id,
                year=self.selected_year,
                user_login=self.app.current_user.login,
                file_path=file_path,
            )
            self.app.notify(f"Инфографический отчёт сохранён: {saved.name}")
        except AppError as exc:
            self.app.notify(str(exc), error=True)