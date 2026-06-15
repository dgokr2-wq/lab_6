from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable

from db import init_db
from exceptions import AppError
from services import (
    AlphaTestService,
    BRANCHES,
    BookService,
    CategoryService,
    FavoriteService,
    FeedbackService,
    FEEDBACK_STATUS_LABELS,
    LOAN_STATUS_LABELS,
    LockService,
    REQUEST_STATUS_LABELS,
    ROLE_LABELS,
    STATUS_LABELS,
    RequestService,
    UserService,
)

WINDOW_BG = "#101820"
PANEL_BG = "#F8F3E8"
CARD_BG = "#FFF9EF"
SIDEBAR_BG = "#16261F"
ACCENT = "#C8912D"
ACCENT_DARK = "#8A5A12"
ACCENT_LIGHT = "#F3D69B"
MINT = "#E7F1E8"
GOLD = "#D9A441"
DANGER = "#C94848"
SUCCESS = "#2F7D59"
TEXT_MAIN = "#1E2A24"
TEXT_MUTED = "#6E756E"
BORDER = "#D8CBB6"
WARNING_BG = "#FFF2CF"
INK = "#0F1B23"
CREAM = "#F8F3E8"


def show_error(exc: Exception) -> None:
    messagebox.showerror("Ошибка", str(exc))


def show_info(text: str) -> None:
    messagebox.showinfo("Городская онлайн библиотека", text)


def configure_style() -> None:
    """Кастомная визуальная тема финальной версии v3.0: темная библиотека + теплые карточки."""
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    try:
        import tkinter.font as tkfont
        for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
            tkfont.nametofont(name).configure(family="Segoe UI", size=10)
    except Exception:
        pass

    # Фоны и панели
    style.configure("TFrame", background=CREAM)
    style.configure("Panel.TFrame", background=CARD_BG)
    style.configure("Card.TFrame", background=CARD_BG, relief="flat", borderwidth=0)
    style.configure("Hero.TFrame", background=SIDEBAR_BG)
    style.configure("Toolbar.TFrame", background="#EFE7D8")
    style.configure("Dark.TFrame", background=SIDEBAR_BG)
    style.configure("LoginCard.TFrame", background=CARD_BG, relief="flat", borderwidth=0)
    style.configure("MetricCard.TFrame", background="#FBF5E7", relief="flat", borderwidth=0)

    # Текст
    style.configure("TLabel", background=CREAM, foreground=TEXT_MAIN, font=("Segoe UI", 10))
    style.configure("Panel.TLabel", background=CARD_BG, foreground=TEXT_MAIN, font=("Segoe UI", 10))
    style.configure("Muted.TLabel", background=CARD_BG, foreground=TEXT_MUTED, font=("Segoe UI", 9))
    style.configure("Title.TLabel", background=CREAM, font=("Segoe UI", 24, "bold"), foreground=INK)
    style.configure("Subtitle.TLabel", background=CREAM, font=("Segoe UI", 11), foreground=TEXT_MUTED)
    style.configure("Header.TLabel", background=CREAM, font=("Segoe UI", 11, "bold"), foreground=TEXT_MAIN)
    style.configure("HeroTitle.TLabel", background=SIDEBAR_BG, font=("Segoe UI", 20, "bold"), foreground="#FFF6E5")
    style.configure("HeroSub.TLabel", background=SIDEBAR_BG, font=("Segoe UI", 10), foreground="#E7D5B4")
    style.configure("HeroBig.TLabel", background=SIDEBAR_BG, font=("Segoe UI", 28, "bold"), foreground="#FFF6E5")
    style.configure("HeroSmall.TLabel", background=SIDEBAR_BG, font=("Segoe UI", 10), foreground="#D6C3A1")
    style.configure("SectionTitle.TLabel", background=CARD_BG, font=("Segoe UI", 12, "bold"), foreground=INK)
    style.configure("Metric.TLabel", background="#FBF5E7", font=("Segoe UI", 22, "bold"), foreground=ACCENT_DARK, padding=12)
    style.configure("MetricName.TLabel", background="#FBF5E7", font=("Segoe UI", 9, "bold"), foreground=TEXT_MUTED)

    # Поля ввода
    style.configure("TEntry", fieldbackground="#FFFFFF", bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, padding=6, relief="flat")
    style.configure("TCombobox", fieldbackground="#FFFFFF", background="#FFFFFF", bordercolor=BORDER, arrowcolor=ACCENT_DARK, padding=5, relief="flat")
    style.map("TCombobox", fieldbackground=[("readonly", "#FFFFFF")])

    # Кнопки
    style.configure("TButton", font=("Segoe UI", 10, "bold"), padding=(13, 8), background="#EFE4D0", foreground=TEXT_MAIN, bordercolor="#CDBB9B", focusthickness=0, relief="flat")
    style.map("TButton", background=[("active", "#E4D1AC"), ("pressed", "#D6BE8F")], foreground=[("!disabled", TEXT_MAIN)])
    style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=(16, 9), background=ACCENT, foreground="#111111", bordercolor=ACCENT_DARK, relief="flat")
    style.map("Accent.TButton", background=[("active", "#E1AF4C"), ("pressed", ACCENT_DARK)], foreground=[("disabled", "#dddddd"), ("!disabled", "#111111")])
    style.configure("Ghost.TButton", font=("Segoe UI", 10, "bold"), padding=(13, 8), background=SIDEBAR_BG, foreground="#FFF6E5", bordercolor="#42584C", relief="flat")
    style.map("Ghost.TButton", background=[("active", "#253A31"), ("pressed", "#0B1217")], foreground=[("!disabled", "#FFF6E5")])
    style.configure("Danger.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 8), background=DANGER, foreground="#ffffff", bordercolor="#8F2D2D", relief="flat")

    # Вкладки и таблицы
    style.configure("TNotebook", background=CREAM, borderwidth=0)
    style.configure("TNotebook.Tab", padding=(18, 10), font=("Segoe UI", 10, "bold"), background="#D9C9AC", foreground=INK, borderwidth=0)
    style.map("TNotebook.Tab", background=[("selected", CARD_BG), ("active", "#EFE2C8")], foreground=[("selected", ACCENT_DARK), ("active", INK)])

    style.configure("Treeview", font=("Segoe UI", 9), rowheight=34, background="#FFFCF6", fieldbackground="#FFFCF6", foreground=TEXT_MAIN, bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER, relief="flat")
    style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background=SIDEBAR_BG, foreground="#FFF6E5", relief="flat", bordercolor=SIDEBAR_BG)
    style.map("Treeview", background=[("selected", "#285442")], foreground=[("selected", "#FFFFFF")])

    style.configure("TLabelframe", background=CARD_BG, bordercolor=BORDER, relief="solid", borderwidth=1)
    style.configure("TLabelframe.Label", background=CARD_BG, foreground=ACCENT_DARK, font=("Segoe UI", 10, "bold"))
    style.configure("TCheckbutton", background=CARD_BG, foreground=TEXT_MAIN, font=("Segoe UI", 10))


class LoginWindow(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        configure_style()
        self.title("Городская онлайн библиотека v3.0")
        self.geometry("1050x680")
        self.minsize(980, 640)
        self.configure(bg=CREAM)
        init_db()
        self._build_ui()

    def _build_ui(self) -> None:
        shell = tk.Frame(self, bg=CREAM)
        shell.pack(fill="both", expand=True, padx=24, pady=24)

        # Левая брендовая панель — заметно отличается от предыдущей технической формы.
        brand = tk.Frame(shell, bg=SIDEBAR_BG, width=390)
        brand.pack(side="left", fill="both")
        brand.pack_propagate(False)

        tk.Label(brand, text="CITYLIB", bg=SIDEBAR_BG, fg=ACCENT_LIGHT, font=("Segoe UI", 13, "bold"), anchor="w").pack(fill="x", padx=34, pady=(34, 0))
        tk.Label(brand, text="Городская\nонлайн\nбиблиотека", bg=SIDEBAR_BG, fg="#FFF6E5", font=("Segoe UI", 31, "bold"), justify="left", anchor="w").pack(fill="x", padx=34, pady=(26, 8))
        tk.Label(
            brand,
            text="Финальная версия v3.0: быстрый подбор книг, заявки по филиалам, избранное, обратная связь и аудит действий.",
            bg=SIDEBAR_BG,
            fg="#D6C3A1",
            font=("Segoe UI", 11),
            justify="left",
            wraplength=310,
            anchor="w",
        ).pack(fill="x", padx=34, pady=(6, 26))

        for icon, title, desc in [
            ("⌕", "Умный каталог", "поиск по автору, году, категории и доступности"),
            ("★", "Избранное", "читатель сохраняет книги и возвращается к ним позже"),
            ("↺", "Выдача и возврат", "статусы заявок, сроки возврата и филиалы"),
            ("✓", "Аудит", "журнал действий и безопасная авторизация"),
        ]:
            card = tk.Frame(brand, bg="#20362D", highlightthickness=1, highlightbackground="#355244")
            card.pack(fill="x", padx=34, pady=6)
            tk.Label(card, text=icon, bg="#20362D", fg=ACCENT_LIGHT, font=("Segoe UI", 20, "bold"), width=3).pack(side="left", padx=(12, 4), pady=10)
            text_box = tk.Frame(card, bg="#20362D")
            text_box.pack(side="left", fill="x", expand=True, padx=6, pady=8)
            tk.Label(text_box, text=title, bg="#20362D", fg="#FFF6E5", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
            tk.Label(text_box, text=desc, bg="#20362D", fg="#D6C3A1", font=("Segoe UI", 8), anchor="w", wraplength=245).pack(fill="x")

        # Правая карточка авторизации.
        right = tk.Frame(shell, bg=CREAM)
        right.pack(side="left", fill="both", expand=True)

        top = tk.Frame(right, bg=CREAM)
        top.pack(fill="x", padx=34, pady=(18, 0))
        tk.Label(top, text="Добро пожаловать", bg=CREAM, fg=INK, font=("Segoe UI", 24, "bold"), anchor="w").pack(fill="x")
        tk.Label(top, text="Войдите в систему или зарегистрируйте нового читателя", bg=CREAM, fg=TEXT_MUTED, font=("Segoe UI", 11), anchor="w").pack(fill="x", pady=(3, 0))

        card_wrap = tk.Frame(right, bg=CARD_BG, highlightthickness=1, highlightbackground=BORDER)
        card_wrap.pack(fill="both", expand=True, padx=34, pady=24)

        notebook = ttk.Notebook(card_wrap)
        notebook.pack(fill="both", expand=True, padx=18, pady=18)

        login_frame = ttk.Frame(notebook, style="Panel.TFrame")
        register_frame = ttk.Frame(notebook, style="Panel.TFrame")
        notebook.add(login_frame, text="Вход")
        notebook.add(register_frame, text="Регистрация читателя")

        self._build_login_tab(login_frame)
        self._build_register_tab(register_frame)

    def _build_login_tab(self, parent: ttk.Frame) -> None:
        form = ttk.Frame(parent, style="Panel.TFrame")
        form.pack(pady=(42, 20))

        ttk.Label(form, text="Вход в рабочую область", style="SectionTitle.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 18))
        ttk.Label(form, text="Логин", style="Panel.TLabel").grid(row=1, column=0, sticky="w", padx=8, pady=(4, 4))
        self.login_username = ttk.Entry(form, width=38)
        self.login_username.grid(row=2, column=0, columnspan=2, sticky="we", padx=8, pady=(0, 12), ipady=4)
        ttk.Label(form, text="Пароль", style="Panel.TLabel").grid(row=3, column=0, sticky="w", padx=8, pady=(4, 4))
        self.login_password = ttk.Entry(form, show="*", width=38)
        self.login_password.grid(row=4, column=0, columnspan=2, sticky="we", padx=8, pady=(0, 18), ipady=4)
        ttk.Button(form, text="Войти в библиотеку", style="Accent.TButton", command=self.login).grid(row=5, column=0, columnspan=2, sticky="we", padx=8, pady=6)

        demo = tk.Frame(parent, bg="#F2E8D5", highlightthickness=1, highlightbackground="#E0CFAD")
        demo.pack(fill="x", padx=70, pady=22)
        tk.Label(demo, text="Демо-доступ", bg="#F2E8D5", fg=ACCENT_DARK, font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=18, pady=(12, 4))
        for text in [
            "Администратор:  admin / admin123",
            "Библиотекарь:  librarian / librarian123",
            "Читатель:  reader / reader123",
        ]:
            tk.Label(demo, text=text, bg="#F2E8D5", fg=TEXT_MAIN, font=("Segoe UI", 10), anchor="w").pack(fill="x", padx=18, pady=4)
        tk.Label(demo, text="Версия 3.0 подготовлена для финального sprint и лендинга GitHub Pages.", bg="#F2E8D5", fg=TEXT_MUTED, font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=18, pady=(8, 14))

        self.login_username.insert(0, "admin")
        self.login_password.insert(0, "admin123")
        self.bind("<Return>", lambda _event: self.login())

    def _build_register_tab(self, parent: ttk.Frame) -> None:
        form = ttk.Frame(parent, style="Panel.TFrame")
        form.pack(pady=30)
        ttk.Label(form, text="Новая читательская учетная запись", style="SectionTitle.TLabel").grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))
        self.reg_entries: dict[str, ttk.Entry] = {}
        fields = [
            ("username", "Логин"),
            ("full_name", "ФИО"),
            ("email", "Email"),
            ("password", "Пароль"),
            ("confirm", "Повтор пароля"),
        ]
        for i, (key, label) in enumerate(fields, start=1):
            ttk.Label(form, text=f"{label}", style="Panel.TLabel").grid(row=i * 2 - 1, column=0, columnspan=2, sticky="w", padx=8, pady=(4, 2))
            entry = ttk.Entry(form, width=42, show="*" if "password" in key or key == "confirm" else "")
            entry.grid(row=i * 2, column=0, columnspan=2, sticky="we", padx=8, pady=(0, 8), ipady=4)
            self.reg_entries[key] = entry
        ttk.Button(form, text="Создать читателя", style="Accent.TButton", command=self.register).grid(row=len(fields) * 2 + 1, column=0, columnspan=2, sticky="we", padx=8, pady=14)
        note = ttk.Label(
            parent,
            text="Новый пользователь получает роль читателя. Администратор может изменить роль, статус и блокировку в рабочем окне.",
            style="Panel.TLabel",
            wraplength=620,
            justify="center",
        )
        note.pack(pady=10)

    def login(self) -> None:
        try:
            user = UserService.login(self.login_username.get(), self.login_password.get())
        except AppError as exc:
            show_error(exc)
            return
        self.withdraw()
        MainWindow(self, user)

    def register(self) -> None:
        try:
            UserService.register(
                self.reg_entries["username"].get(),
                self.reg_entries["full_name"].get(),
                self.reg_entries["email"].get(),
                self.reg_entries["password"].get(),
                self.reg_entries["confirm"].get(),
            )
        except AppError as exc:
            show_error(exc)
            return
        for entry in self.reg_entries.values():
            entry.delete(0, "end")
        show_info("Пользователь зарегистрирован. Теперь можно войти как читатель.")


class MainWindow(tk.Toplevel):
    def __init__(self, root: LoginWindow, user: dict[str, Any]) -> None:
        super().__init__(root)
        self.root = root
        self.user = user
        self.title("Городская онлайн библиотека v3.0 — рабочее окно")
        self.geometry("1280x760")
        self.minsize(1120, 680)
        self.protocol("WM_DELETE_WINDOW", self.logout)
        self.configure(bg=WINDOW_BG)

        self.selected_book_id: int | None = None
        self.selected_favorite_book_id: int | None = None
        self.selected_request_id: int | None = None
        self.selected_user_id: int | None = None
        self.selected_lock_id: int | None = None
        self.selected_feedback_id: int | None = None
        self.categories: list[dict[str, Any]] = []

        self._build_ui()
        self.refresh_all()

    def _build_ui(self) -> None:
        # Общий layout теперь похож не на стандартную форму Tkinter, а на финальную рабочую панель.
        shell = tk.Frame(self, bg=CREAM)
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg=SIDEBAR_BG, width=260)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(sidebar, text="📚", bg=SIDEBAR_BG, fg=ACCENT_LIGHT, font=("Segoe UI Emoji", 32)).pack(anchor="w", padx=24, pady=(26, 2))
        tk.Label(sidebar, text="CityLib v3.0", bg=SIDEBAR_BG, fg="#FFF6E5", font=("Segoe UI", 21, "bold"), anchor="w").pack(fill="x", padx=24)
        tk.Label(sidebar, text="городская онлайн\nбиблиотека", bg=SIDEBAR_BG, fg="#D6C3A1", font=("Segoe UI", 10), justify="left", anchor="w").pack(fill="x", padx=24, pady=(0, 24))

        role_label = ROLE_LABELS.get(self.user["role"], self.user["role"])
        user_card = tk.Frame(sidebar, bg="#20362D", highlightthickness=1, highlightbackground="#355244")
        user_card.pack(fill="x", padx=18, pady=(0, 18))
        tk.Label(user_card, text=self.user["full_name"], bg="#20362D", fg="#FFF6E5", font=("Segoe UI", 10, "bold"), anchor="w", wraplength=200).pack(fill="x", padx=14, pady=(12, 2))
        tk.Label(user_card, text=f"роль: {role_label}", bg="#20362D", fg=ACCENT_LIGHT, font=("Segoe UI", 9), anchor="w").pack(fill="x", padx=14, pady=(0, 12))

        for title, desc in [
            ("Каталог", "фонд книг и фильтры"),
            ("Заявки", "выдача, возврат, статусы"),
            ("Отзывы", "feedback пользователей"),
            ("Аудит", "журнал и безопасность"),
        ]:
            item = tk.Frame(sidebar, bg=SIDEBAR_BG)
            item.pack(fill="x", padx=18, pady=4)
            tk.Label(item, text="▸", bg=SIDEBAR_BG, fg=ACCENT_LIGHT, font=("Segoe UI", 12, "bold")).pack(side="left", padx=(4, 8))
            box = tk.Frame(item, bg=SIDEBAR_BG)
            box.pack(side="left", fill="x", expand=True)
            tk.Label(box, text=title, bg=SIDEBAR_BG, fg="#FFF6E5", font=("Segoe UI", 10, "bold"), anchor="w").pack(fill="x")
            tk.Label(box, text=desc, bg=SIDEBAR_BG, fg="#AEBDAE", font=("Segoe UI", 8), anchor="w").pack(fill="x")

        tk.Label(sidebar, text="Финальная версия после β-тестирования", bg=SIDEBAR_BG, fg="#D6C3A1", font=("Segoe UI", 8), wraplength=190, justify="left").pack(side="bottom", fill="x", padx=24, pady=(0, 18))
        ttk.Button(sidebar, text="Выйти", style="Ghost.TButton", command=self.logout).pack(side="bottom", fill="x", padx=24, pady=16)

        content = tk.Frame(shell, bg=CREAM)
        content.pack(side="left", fill="both", expand=True)

        hero = tk.Frame(content, bg=CREAM)
        hero.pack(fill="x", padx=22, pady=(18, 8))
        left = tk.Frame(hero, bg=CREAM)
        left.pack(side="left", fill="x", expand=True)
        tk.Label(left, text="Рабочая панель библиотеки", bg=CREAM, fg=INK, font=("Segoe UI", 24, "bold"), anchor="w").pack(fill="x")
        tk.Label(left, text="каталог, заявки, избранное, feedback, аудит и управление пользователями", bg=CREAM, fg=TEXT_MUTED, font=("Segoe UI", 10), anchor="w").pack(fill="x", pady=(2, 0))

        chips = tk.Frame(hero, bg=CREAM)
        chips.pack(side="right")
        for value, label in [("v3.0", "релиз"), ("SQLite", "БД"), ("Tkinter", "GUI")]:
            chip = tk.Frame(chips, bg="#FBF5E7", highlightthickness=1, highlightbackground="#E0CFAD")
            chip.pack(side="left", padx=5)
            tk.Label(chip, text=value, bg="#FBF5E7", fg=ACCENT_DARK, font=("Segoe UI", 12, "bold")).pack(padx=14, pady=(7, 0))
            tk.Label(chip, text=label, bg="#FBF5E7", fg=TEXT_MUTED, font=("Segoe UI", 8)).pack(padx=14, pady=(0, 7))

        self.notebook = ttk.Notebook(content)
        self.notebook.pack(fill="both", expand=True, padx=22, pady=(0, 20))

        self.catalog_tab = ttk.Frame(self.notebook, style="Panel.TFrame")
        self.notebook.add(self.catalog_tab, text="Каталог")
        self._build_catalog_tab(self.catalog_tab)

        if self.user["role"] == "reader":
            self.favorites_tab = ttk.Frame(self.notebook, style="Panel.TFrame")
            self.notebook.add(self.favorites_tab, text="Избранное")
            self._build_favorites_tab(self.favorites_tab)

            self.my_requests_tab = ttk.Frame(self.notebook, style="Panel.TFrame")
            self.notebook.add(self.my_requests_tab, text="Мои заявки")
            self._build_reader_requests_tab(self.my_requests_tab)

            self.feedback_tab = ttk.Frame(self.notebook, style="Panel.TFrame")
            self.notebook.add(self.feedback_tab, text="Обратная связь")
            self._build_reader_feedback_tab(self.feedback_tab)
        else:
            self.requests_tab = ttk.Frame(self.notebook, style="Panel.TFrame")
            self.notebook.add(self.requests_tab, text="Заявки и выдачи")
            self._build_requests_tab(self.requests_tab)

            self.feedback_tab = ttk.Frame(self.notebook, style="Panel.TFrame")
            self.notebook.add(self.feedback_tab, text="Отзывы")
            self._build_feedback_list_tab(self.feedback_tab)

        if self.user["role"] == "admin":
            self.alpha_tab = ttk.Frame(self.notebook, style="Panel.TFrame")
            self.notebook.add(self.alpha_tab, text="α-тест")
            self._build_alpha_tab(self.alpha_tab)

            self.users_tab = ttk.Frame(self.notebook, style="Panel.TFrame")
            self.notebook.add(self.users_tab, text="Пользователи")
            self._build_users_tab(self.users_tab)

            self.locks_tab = ttk.Frame(self.notebook, style="Panel.TFrame")
            self.notebook.add(self.locks_tab, text="Блокировки")
            self._build_locks_tab(self.locks_tab)

    def _build_catalog_tab(self, parent: ttk.Frame) -> None:
        filter_box = ttk.LabelFrame(parent, text="Фильтры каталога после β-тестирования")
        filter_box.pack(fill="x", padx=8, pady=8)

        self.search_var = tk.StringVar()
        self.author_var = tk.StringVar()
        self.category_var = tk.StringVar(value="Все категории")
        self.year_from_var = tk.StringVar()
        self.year_to_var = tk.StringVar()
        self.available_only_var = tk.BooleanVar(value=False)
        self.sort_var = tk.StringVar(value="По названию")

        ttk.Label(filter_box, text="Поиск:").grid(row=0, column=0, sticky="w", padx=6, pady=6)
        ttk.Entry(filter_box, textvariable=self.search_var, width=25).grid(row=0, column=1, sticky="w", padx=6, pady=6)
        ttk.Label(filter_box, text="Автор:").grid(row=0, column=2, sticky="w", padx=6, pady=6)
        ttk.Entry(filter_box, textvariable=self.author_var, width=22).grid(row=0, column=3, sticky="w", padx=6, pady=6)
        ttk.Label(filter_box, text="Категория:").grid(row=0, column=4, sticky="w", padx=6, pady=6)
        self.category_combo = ttk.Combobox(filter_box, textvariable=self.category_var, width=28, state="readonly")
        self.category_combo.grid(row=0, column=5, sticky="w", padx=6, pady=6)

        ttk.Label(filter_box, text="Год от:").grid(row=1, column=0, sticky="w", padx=6, pady=6)
        ttk.Entry(filter_box, textvariable=self.year_from_var, width=12).grid(row=1, column=1, sticky="w", padx=6, pady=6)
        ttk.Label(filter_box, text="Год до:").grid(row=1, column=2, sticky="w", padx=6, pady=6)
        ttk.Entry(filter_box, textvariable=self.year_to_var, width=12).grid(row=1, column=3, sticky="w", padx=6, pady=6)
        ttk.Checkbutton(filter_box, text="Только доступные", variable=self.available_only_var).grid(row=1, column=4, sticky="w", padx=6, pady=6)
        ttk.Label(filter_box, text="Сортировка:").grid(row=1, column=5, sticky="w", padx=6, pady=6)
        self.sort_combo = ttk.Combobox(filter_box, textvariable=self.sort_var, width=18, state="readonly", values=["По названию", "Сначала новые", "По доступности", "По категории"])
        self.sort_combo.grid(row=1, column=6, sticky="w", padx=6, pady=6)
        ttk.Button(filter_box, text="Найти", style="Accent.TButton", command=self.refresh_catalog).grid(row=1, column=7, sticky="w", padx=6, pady=6)

        work = ttk.Frame(parent)
        work.pack(fill="both", expand=True, padx=8, pady=6)
        table_frame = ttk.Frame(work)
        table_frame.pack(side="left", fill="both", expand=True)
        side_panel = ttk.LabelFrame(work, text="Карточка выбранной книги")
        side_panel.pack(side="right", fill="y", padx=(8, 0))

        columns = ("id", "isbn", "title", "author", "category", "year", "publisher", "available", "status")
        self.catalog_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=20)
        labels = {
            "id": "ID", "isbn": "ISBN", "title": "Название", "author": "Автор", "category": "Категория",
            "year": "Год", "publisher": "Издательство", "available": "Доступно", "status": "Статус",
        }
        widths = {"id": 45, "isbn": 130, "title": 220, "author": 150, "category": 160, "year": 60, "publisher": 130, "available": 85, "status": 80}
        for col in columns:
            self.catalog_tree.heading(col, text=labels[col])
            self.catalog_tree.column(col, width=widths[col], anchor="w")
        self.catalog_tree.column("id", anchor="center")
        self.catalog_tree.column("year", anchor="center")
        self.catalog_tree.column("available", anchor="center")
        self.catalog_tree.pack(side="left", fill="both", expand=True)
        self.catalog_tree.bind("<<TreeviewSelect>>", self._on_catalog_select)
        scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.catalog_tree.yview)
        self.catalog_tree.configure(yscrollcommand=scroll_y.set)
        scroll_y.pack(side="right", fill="y")

        self.book_details = tk.Text(side_panel, width=38, height=17, wrap="word", bg="#ffffff")
        self.book_details.pack(fill="x", padx=10, pady=10)
        self.book_details.insert("1.0", "Выберите книгу в каталоге, чтобы увидеть описание, доступность и действия.")
        self.book_details.configure(state="disabled")

        if self.user["role"] == "reader":
            ttk.Button(side_panel, text="Оставить заявку", style="Accent.TButton", command=self.request_selected_book).pack(fill="x", padx=10, pady=4)
            ttk.Button(side_panel, text="Добавить / убрать избранное", command=self.toggle_favorite_selected_book).pack(fill="x", padx=10, pady=4)
        else:
            ttk.Button(side_panel, text="Новая книга", command=self.add_book).pack(fill="x", padx=10, pady=4)
            ttk.Button(side_panel, text="Изменить", command=self.edit_selected_book).pack(fill="x", padx=10, pady=4)
            ttk.Button(side_panel, text="Снять с выдачи", command=self.archive_selected_book).pack(fill="x", padx=10, pady=4)
        ttk.Button(side_panel, text="Обновить", command=self.refresh_catalog).pack(fill="x", padx=10, pady=(12, 4))

    def _build_favorites_tab(self, parent: ttk.Frame) -> None:
        top = ttk.Frame(parent)
        top.pack(fill="x", padx=8, pady=8)
        ttk.Button(top, text="Обновить", command=self.refresh_favorites).pack(side="left", padx=4)
        ttk.Button(top, text="Оставить заявку по выбранной книге", command=self.request_selected_favorite).pack(side="left", padx=4)
        ttk.Button(top, text="Удалить из избранного", command=self.remove_selected_favorite).pack(side="left", padx=4)
        columns = ("id", "title", "author", "category", "year", "available", "favorite_at")
        self.favorites_tree = ttk.Treeview(parent, columns=columns, show="headings", height=20)
        labels = {"id": "ID", "title": "Книга", "author": "Автор", "category": "Категория", "year": "Год", "available": "Доступно", "favorite_at": "Добавлено"}
        widths = {"id": 60, "title": 280, "author": 180, "category": 190, "year": 80, "available": 90, "favorite_at": 170}
        for col in columns:
            self.favorites_tree.heading(col, text=labels[col])
            self.favorites_tree.column(col, width=widths[col], anchor="w")
        self.favorites_tree.pack(fill="both", expand=True, padx=8, pady=8)
        self.favorites_tree.bind("<<TreeviewSelect>>", self._on_favorite_select)

    def _build_reader_requests_tab(self, parent: ttk.Frame) -> None:
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill="x", padx=8, pady=8)
        ttk.Button(toolbar, text="Обновить", command=self.refresh_reader_requests).pack(side="left")
        columns = ("id", "title", "status", "branch", "phone", "visit", "created", "due", "loan_status")
        self.reader_requests_tree = ttk.Treeview(parent, columns=columns, show="headings", height=20)
        labels = {
            "id": "ID", "title": "Книга", "status": "Статус заявки", "branch": "Филиал", "phone": "Телефон",
            "visit": "Дата визита", "created": "Создана", "due": "Срок возврата", "loan_status": "Выдача",
        }
        widths = {"id": 55, "title": 250, "status": 140, "branch": 240, "phone": 120, "visit": 115, "created": 150, "due": 115, "loan_status": 110}
        for col in columns:
            self.reader_requests_tree.heading(col, text=labels[col])
            self.reader_requests_tree.column(col, width=widths[col], anchor="w")
        self.reader_requests_tree.pack(fill="both", expand=True, padx=8, pady=8)

    def _build_requests_tab(self, parent: ttk.Frame) -> None:
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill="x", padx=8, pady=8)
        ttk.Button(toolbar, text="Обновить", command=self.refresh_requests).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Одобрить и выдать", command=self.approve_selected_request).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Отклонить", command=self.reject_selected_request).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Принять возврат", command=self.return_selected_request).pack(side="left", padx=4)
        columns = ("id", "reader", "book", "status", "branch", "phone", "visit", "due", "loan_status", "comment")
        self.requests_tree = ttk.Treeview(parent, columns=columns, show="headings", height=20)
        labels = {
            "id": "ID", "reader": "Читатель", "book": "Книга", "status": "Статус", "branch": "Филиал",
            "phone": "Телефон", "visit": "Дата визита", "due": "Срок возврата", "loan_status": "Выдача", "comment": "Комментарий",
        }
        widths = {"id": 50, "reader": 160, "book": 230, "status": 125, "branch": 210, "phone": 120, "visit": 105, "due": 105, "loan_status": 100, "comment": 240}
        for col in columns:
            self.requests_tree.heading(col, text=labels[col])
            self.requests_tree.column(col, width=widths[col], anchor="w")
        self.requests_tree.column("id", anchor="center")
        self.requests_tree.pack(fill="both", expand=True, padx=8, pady=8)
        self.requests_tree.bind("<<TreeviewSelect>>", self._on_request_select)

    def _build_reader_feedback_tab(self, parent: ttk.Frame) -> None:
        form = ttk.LabelFrame(parent, text="Форма обратной связи по MVP")
        form.pack(fill="x", padx=8, pady=8)
        self.feedback_rating_var = tk.StringVar(value="5")
        self.feedback_category_var = tk.StringVar(value="Каталог")
        ttk.Label(form, text="Оценка 1–5:").grid(row=0, column=0, sticky="w", padx=8, pady=8)
        ttk.Combobox(form, textvariable=self.feedback_rating_var, values=["1", "2", "3", "4", "5"], width=8, state="readonly").grid(row=0, column=1, sticky="w", padx=8, pady=8)
        ttk.Label(form, text="Категория:").grid(row=0, column=2, sticky="w", padx=8, pady=8)
        ttk.Combobox(form, textvariable=self.feedback_category_var, values=["Каталог", "Избранное", "Заявка", "Статус", "Интерфейс", "Другое"], width=18, state="readonly").grid(row=0, column=3, sticky="w", padx=8, pady=8)
        ttk.Label(form, text="Комментарий:").grid(row=1, column=0, sticky="nw", padx=8, pady=8)
        self.feedback_message_text = tk.Text(form, width=90, height=8, wrap="word")
        self.feedback_message_text.grid(row=1, column=1, columnspan=3, sticky="we", padx=8, pady=8)
        ttk.Button(form, text="Отправить отзыв", style="Accent.TButton", command=self.send_feedback).grid(row=2, column=1, sticky="w", padx=8, pady=8)
        hint = ttk.Label(parent, text="Отзывы используются для следующего sprint: они попадают в список замечаний библиотекаря и администратора.", wraplength=850)
        hint.pack(anchor="w", padx=12, pady=8)

    def _build_feedback_list_tab(self, parent: ttk.Frame) -> None:
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill="x", padx=8, pady=8)
        ttk.Button(toolbar, text="Обновить", command=self.refresh_feedback).pack(side="left", padx=4)
        if self.user["role"] == "admin":
            ttk.Button(toolbar, text="Отметить обработанным", command=self.process_selected_feedback).pack(side="left", padx=4)
        columns = ("id", "reader", "rating", "category", "message", "status", "created")
        self.feedback_tree = ttk.Treeview(parent, columns=columns, show="headings", height=20)
        labels = {"id": "ID", "reader": "Читатель", "rating": "Оценка", "category": "Категория", "message": "Текст", "status": "Статус", "created": "Создан"}
        widths = {"id": 50, "reader": 170, "rating": 70, "category": 120, "message": 520, "status": 120, "created": 160}
        for col in columns:
            self.feedback_tree.heading(col, text=labels[col])
            self.feedback_tree.column(col, width=widths[col], anchor="w")
        self.feedback_tree.pack(fill="both", expand=True, padx=8, pady=8)
        self.feedback_tree.bind("<<TreeviewSelect>>", self._on_feedback_select)

    def _build_alpha_tab(self, parent: ttk.Frame) -> None:
        summary = AlphaTestService.summary()
        cards = ttk.Frame(parent)
        cards.pack(fill="x", padx=10, pady=12)
        metrics = [
            ("Участников проверки", summary["participants"]),
            ("Выявленных замечаний", summary["notes"]),
            ("Высоких приоритетов", summary["high_priority"]),
            ("Блокирующих сбоев", summary["blocking_failures"]),
        ]
        for label, value in metrics:
            frame = ttk.LabelFrame(cards, text=label)
            frame.pack(side="left", fill="x", expand=True, padx=6)
            ttk.Label(frame, text=str(value), style="Metric.TLabel", anchor="center").pack(fill="x", padx=10, pady=10)
        columns = ("code", "problem", "priority", "decision")
        self.alpha_tree = ttk.Treeview(parent, columns=columns, show="headings", height=10)
        labels = {"code": "Код", "problem": "Замечание", "priority": "Приоритет", "decision": "Корректировка"}
        widths = {"code": 80, "problem": 420, "priority": 120, "decision": 520}
        for col in columns:
            self.alpha_tree.heading(col, text=labels[col])
            self.alpha_tree.column(col, width=widths[col], anchor="w")
        self.alpha_tree.pack(fill="both", expand=True, padx=10, pady=8)
        rows = [(n["code"], n["problem"], n["priority"], n["decision"]) for n in summary["notes_table"]]
        self._fill_tree(self.alpha_tree, rows)
        ttk.Label(parent, text="Вывод β-теста: версия 3.0 закрывает замечания P1 и готовится к размещению с лендинговой страницей.", font=("Arial", 11, "bold")).pack(anchor="w", padx=12, pady=10)

    def _build_users_tab(self, parent: ttk.Frame) -> None:
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill="x", padx=8, pady=8)
        ttk.Button(toolbar, text="Обновить", command=self.refresh_users).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Сохранить роль и статус", command=self.save_selected_user).pack(side="left", padx=4)
        edit_panel = ttk.LabelFrame(parent, text="Изменение выбранного пользователя")
        edit_panel.pack(fill="x", padx=8, pady=6)
        ttk.Label(edit_panel, text="Роль:").pack(side="left", padx=(8, 4), pady=8)
        self.user_role_var = tk.StringVar()
        ttk.Combobox(edit_panel, textvariable=self.user_role_var, state="readonly", values=["reader", "librarian", "admin"], width=16).pack(side="left", padx=4)
        ttk.Label(edit_panel, text="Статус:").pack(side="left", padx=(16, 4), pady=8)
        self.user_status_var = tk.StringVar()
        ttk.Combobox(edit_panel, textvariable=self.user_status_var, state="readonly", values=["active", "blocked"], width=16).pack(side="left", padx=4)
        columns = ("id", "username", "full_name", "email", "role", "status", "created")
        self.users_tree = ttk.Treeview(parent, columns=columns, show="headings", height=18)
        labels = {"id": "ID", "username": "Логин", "full_name": "ФИО", "email": "Email", "role": "Роль", "status": "Статус", "created": "Создан"}
        widths = {"id": 60, "username": 130, "full_name": 220, "email": 220, "role": 130, "status": 130, "created": 160}
        for col in columns:
            self.users_tree.heading(col, text=labels[col])
            self.users_tree.column(col, width=widths[col], anchor="w")
        self.users_tree.pack(fill="both", expand=True, padx=8, pady=8)
        self.users_tree.bind("<<TreeviewSelect>>", self._on_user_select)

    def _build_locks_tab(self, parent: ttk.Frame) -> None:
        toolbar = ttk.Frame(parent)
        toolbar.pack(fill="x", padx=8, pady=8)
        ttk.Button(toolbar, text="Обновить", command=self.refresh_locks).pack(side="left", padx=4)
        ttk.Button(toolbar, text="Очистить выбранную блокировку", command=self.clear_selected_lock).pack(side="left", padx=4)
        columns = ("id", "object_type", "object_id", "username", "full_name", "locked_at")
        self.locks_tree = ttk.Treeview(parent, columns=columns, show="headings", height=20)
        labels = {"id": "ID", "object_type": "Тип объекта", "object_id": "ID объекта", "username": "Логин", "full_name": "Пользователь", "locked_at": "Время блокировки"}
        widths = {"id": 60, "object_type": 160, "object_id": 100, "username": 160, "full_name": 240, "locked_at": 190}
        for col in columns:
            self.locks_tree.heading(col, text=labels[col])
            self.locks_tree.column(col, width=widths[col], anchor="w")
        self.locks_tree.pack(fill="both", expand=True, padx=8, pady=8)
        self.locks_tree.bind("<<TreeviewSelect>>", self._on_lock_select)

    def refresh_all(self) -> None:
        self.refresh_categories()
        self.refresh_catalog()
        if self.user["role"] == "reader":
            self.refresh_favorites()
            self.refresh_reader_requests()
        else:
            self.refresh_requests()
            self.refresh_feedback()
        if self.user["role"] == "admin":
            self.refresh_users()
            self.refresh_locks()

    def refresh_categories(self) -> None:
        self.categories = CategoryService.list_categories()
        self.category_combo["values"] = ["Все категории"] + [cat["name"] for cat in self.categories]
        if not self.category_var.get():
            self.category_var.set("Все категории")

    def _selected_category_id(self) -> int | None:
        selected = self.category_var.get()
        for cat in self.categories:
            if cat["name"] == selected:
                return cat["id"]
        return None

    def refresh_catalog(self) -> None:
        self.selected_book_id = None
        self._clear_details()
        try:
            books = BookService.list_books(
                search=self.search_var.get(),
                category_id=self._selected_category_id(),
                include_archived=self.user["role"] != "reader",
                author=self.author_var.get(),
                year_from=self.year_from_var.get(),
                year_to=self.year_to_var.get(),
                available_only=self.available_only_var.get(),
                sort_by={"По названию": "title", "Сначала новые": "year_desc", "По доступности": "available_desc", "По категории": "category"}.get(self.sort_var.get(), "title"),
            )
        except AppError as exc:
            show_error(exc)
            return
        values = [(b["id"], b["isbn"], b["title"], b["author"], b["category_name"], b["publish_year"], b["publisher"], f"{b['available_copies']} из {b['total_copies']}", "Активна" if b["status"] == "active" else "Архив") for b in books]
        self._fill_tree(self.catalog_tree, values)

    def refresh_favorites(self) -> None:
        if self.user["role"] != "reader":
            return
        self.selected_favorite_book_id = None
        try:
            rows = FavoriteService.list_favorites(self.user)
        except AppError as exc:
            show_error(exc)
            return
        values = [(b["id"], b["title"], b["author"], b["category_name"], b["publish_year"], f"{b['available_copies']} из {b['total_copies']}", b["favorite_at"]) for b in rows]
        self._fill_tree(self.favorites_tree, values)

    def refresh_reader_requests(self) -> None:
        try:
            requests = RequestService.list_requests(self.user, only_mine=True)
        except AppError as exc:
            show_error(exc)
            return
        values = []
        for item in requests:
            values.append((
                item["id"], item["title"], REQUEST_STATUS_LABELS.get(item["status"], item["status"]),
                item.get("pickup_branch") or "—", item.get("phone") or "—", item.get("planned_visit_date") or "—",
                item["created_at"], item.get("due_date") or "—", LOAN_STATUS_LABELS.get(item.get("loan_status"), item.get("loan_status") or "—"),
            ))
        self._fill_tree(self.reader_requests_tree, values)

    def refresh_requests(self) -> None:
        self.selected_request_id = None
        try:
            requests = RequestService.list_requests(self.user)
        except AppError as exc:
            show_error(exc)
            return
        values = []
        for item in requests:
            values.append((
                item["id"], item["full_name"], item["title"], REQUEST_STATUS_LABELS.get(item["status"], item["status"]),
                item.get("pickup_branch") or "—", item.get("phone") or "—", item.get("planned_visit_date") or "—",
                item.get("due_date") or "—", LOAN_STATUS_LABELS.get(item.get("loan_status"), item.get("loan_status") or "—"), item.get("comment") or "—",
            ))
        self._fill_tree(self.requests_tree, values)

    def refresh_feedback(self) -> None:
        if self.user["role"] == "reader":
            return
        self.selected_feedback_id = None
        try:
            feedback = FeedbackService.list_feedback(self.user)
        except AppError as exc:
            show_error(exc)
            return
        values = [(f["id"], f.get("full_name") or f.get("username") or "—", f["rating"], f["category"], f["message"], FEEDBACK_STATUS_LABELS.get(f["status"], f["status"]), f["created_at"]) for f in feedback]
        self._fill_tree(self.feedback_tree, values)

    def refresh_users(self) -> None:
        self.selected_user_id = None
        try:
            users = UserService.list_users(self.user)
        except AppError as exc:
            show_error(exc)
            return
        values = [(u["id"], u["username"], u["full_name"], u["email"], u["role"], u["status"], u["created_at"]) for u in users]
        self._fill_tree(self.users_tree, values)

    def refresh_locks(self) -> None:
        self.selected_lock_id = None
        try:
            locks = LockService.list_locks(self.user)
        except AppError as exc:
            show_error(exc)
            return
        values = [(l["id"], l["object_type"], l["object_id"], l["username"], l["full_name"], l["locked_at"]) for l in locks]
        self._fill_tree(self.locks_tree, values)

    @staticmethod
    def _fill_tree(tree: ttk.Treeview, rows: list[tuple[Any, ...]]) -> None:
        for item in tree.get_children():
            tree.delete(item)
        tree.tag_configure("evenrow", background="#FFFCF6")
        tree.tag_configure("oddrow", background="#F3EAD8")
        tree.tag_configure("high", foreground="#B42318")
        tree.tag_configure("medium", foreground="#A05A00")
        tree.tag_configure("ok", foreground=SUCCESS)
        tree.tag_configure("archive", foreground="#777777")
        for index, row in enumerate(rows):
            text = " ".join(str(value) for value in row)
            tags: list[str] = ["oddrow" if index % 2 else "evenrow"]
            if "Высокий" in text or "blocked" in text or "Отклонена" in text:
                tags.append("high")
            elif "Средний" in text or "Низкий" in text:
                tags.append("medium")
            elif "Активна" in text or "active" in text or "Выдана" in text or "Возвращена" in text:
                tags.append("ok")
            if "Архив" in text:
                tags.append("archive")
            tree.insert("", "end", values=row, tags=tuple(tags))

    def _clear_details(self) -> None:
        self.book_details.configure(state="normal")
        self.book_details.delete("1.0", "end")
        self.book_details.insert("1.0", "Выберите книгу в каталоге, чтобы увидеть описание, доступность и действия.")
        self.book_details.configure(state="disabled")

    def _on_catalog_select(self, _event: Any) -> None:
        selection = self.catalog_tree.selection()
        if not selection:
            self.selected_book_id = None
            self._clear_details()
            return
        values = self.catalog_tree.item(selection[0], "values")
        self.selected_book_id = int(values[0])
        try:
            book = BookService.get_book(self.selected_book_id)
        except AppError as exc:
            show_error(exc)
            return
        favorite = "Да" if FavoriteService.is_favorite(self.user, self.selected_book_id) else "Нет"
        detail = (
            f"Название: {book['title']}\n"
            f"Автор: {book['author']}\n"
            f"Категория: {book['category_name']}\n"
            f"Год: {book['publish_year']}\n"
            f"Издательство: {book['publisher']}\n"
            f"Доступно: {book['available_copies']} из {book['total_copies']}\n"
            f"В избранном: {favorite}\n\n"
            f"Описание:\n{book.get('description') or 'Описание не заполнено.'}"
        )
        self.book_details.configure(state="normal")
        self.book_details.delete("1.0", "end")
        self.book_details.insert("1.0", detail)
        self.book_details.configure(state="disabled")

    def _on_favorite_select(self, _event: Any) -> None:
        selection = self.favorites_tree.selection()
        self.selected_favorite_book_id = None if not selection else int(self.favorites_tree.item(selection[0], "values")[0])

    def _on_request_select(self, _event: Any) -> None:
        selection = self.requests_tree.selection()
        self.selected_request_id = None if not selection else int(self.requests_tree.item(selection[0], "values")[0])

    def _on_user_select(self, _event: Any) -> None:
        selection = self.users_tree.selection()
        if not selection:
            self.selected_user_id = None
            return
        values = self.users_tree.item(selection[0], "values")
        self.selected_user_id = int(values[0])
        self.user_role_var.set(values[4])
        self.user_status_var.set(values[5])

    def _on_lock_select(self, _event: Any) -> None:
        selection = self.locks_tree.selection()
        self.selected_lock_id = None if not selection else int(self.locks_tree.item(selection[0], "values")[0])

    def _on_feedback_select(self, _event: Any) -> None:
        selection = self.feedback_tree.selection()
        self.selected_feedback_id = None if not selection else int(self.feedback_tree.item(selection[0], "values")[0])

    def _require_selected_book(self) -> int:
        if self.selected_book_id is None:
            raise AppError("Выберите книгу в каталоге.")
        return self.selected_book_id

    def _require_selected_request(self) -> int:
        if self.selected_request_id is None:
            raise AppError("Выберите заявку в таблице.")
        return self.selected_request_id

    def request_selected_book(self) -> None:
        try:
            book_id = self._require_selected_book()
        except AppError as exc:
            show_error(exc)
            return
        RequestDialog(self, self.user, book_id, on_saved=self.refresh_all)

    def request_selected_favorite(self) -> None:
        if self.selected_favorite_book_id is None:
            show_error(AppError("Выберите книгу в избранном."))
            return
        RequestDialog(self, self.user, self.selected_favorite_book_id, on_saved=self.refresh_all)

    def toggle_favorite_selected_book(self) -> None:
        try:
            book_id = self._require_selected_book()
            if FavoriteService.is_favorite(self.user, book_id):
                FavoriteService.remove_favorite(self.user, book_id)
                show_info("Книга удалена из избранного.")
            else:
                FavoriteService.add_favorite(self.user, book_id)
                show_info("Книга добавлена в избранное.")
        except AppError as exc:
            show_error(exc)
            return
        self.refresh_all()

    def remove_selected_favorite(self) -> None:
        if self.selected_favorite_book_id is None:
            show_error(AppError("Выберите книгу в избранном."))
            return
        try:
            FavoriteService.remove_favorite(self.user, self.selected_favorite_book_id)
        except AppError as exc:
            show_error(exc)
            return
        show_info("Книга удалена из избранного.")
        self.refresh_all()

    def send_feedback(self) -> None:
        try:
            FeedbackService.create_feedback(
                self.user,
                self.feedback_rating_var.get(),
                self.feedback_category_var.get(),
                self.feedback_message_text.get("1.0", "end").strip(),
            )
        except AppError as exc:
            show_error(exc)
            return
        self.feedback_message_text.delete("1.0", "end")
        show_info("Отзыв отправлен. Он будет учтен в следующей итерации MVP.")

    def process_selected_feedback(self) -> None:
        if self.selected_feedback_id is None:
            show_error(AppError("Выберите отзыв."))
            return
        try:
            FeedbackService.mark_processed(self.user, self.selected_feedback_id)
        except AppError as exc:
            show_error(exc)
            return
        show_info("Отзыв отмечен как обработанный.")
        self.refresh_feedback()

    def add_book(self) -> None:
        BookDialog(self, self.user, None, on_saved=self.refresh_all)

    def edit_selected_book(self) -> None:
        try:
            book_id = self._require_selected_book()
            LockService.acquire_lock(self.user, "book", book_id)
            BookDialog(self, self.user, book_id, on_saved=self.refresh_all)
        except AppError as exc:
            show_error(exc)

    def archive_selected_book(self) -> None:
        try:
            book_id = self._require_selected_book()
        except AppError as exc:
            show_error(exc)
            return
        if not messagebox.askyesno("Подтверждение", "Снять выбранную книгу с выдачи?"):
            return
        try:
            BookService.archive_book(self.user, book_id)
        except AppError as exc:
            show_error(exc)
            return
        show_info("Книга снята с выдачи.")
        self.refresh_all()

    def approve_selected_request(self) -> None:
        try:
            RequestService.approve_request(self.user, self._require_selected_request())
        except AppError as exc:
            show_error(exc)
            return
        show_info("Заявка одобрена, книга выдана читателю.")
        self.refresh_all()

    def reject_selected_request(self) -> None:
        try:
            RequestService.reject_request(self.user, self._require_selected_request())
        except AppError as exc:
            show_error(exc)
            return
        show_info("Заявка отклонена.")
        self.refresh_all()

    def return_selected_request(self) -> None:
        try:
            RequestService.return_book(self.user, self._require_selected_request())
        except AppError as exc:
            show_error(exc)
            return
        show_info("Возврат книги зафиксирован.")
        self.refresh_all()

    def save_selected_user(self) -> None:
        if self.selected_user_id is None:
            show_error(AppError("Выберите пользователя."))
            return
        try:
            UserService.update_user(self.user, self.selected_user_id, self.user_role_var.get(), self.user_status_var.get())
        except AppError as exc:
            show_error(exc)
            return
        show_info("Роль и статус пользователя сохранены.")
        self.refresh_users()

    def clear_selected_lock(self) -> None:
        if self.selected_lock_id is None:
            show_error(AppError("Выберите блокировку."))
            return
        try:
            LockService.clear_lock(self.user, self.selected_lock_id)
        except AppError as exc:
            show_error(exc)
            return
        show_info("Блокировка очищена.")
        self.refresh_locks()

    def logout(self) -> None:
        self.destroy()
        self.root.deiconify()


class RequestDialog(tk.Toplevel):
    def __init__(self, parent: MainWindow, user: dict[str, Any], book_id: int, on_saved: Callable[[], None]) -> None:
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.book_id = book_id
        self.on_saved = on_saved
        self.title("Расширенная заявка на выдачу книги")
        self.geometry("580x520")
        self.resizable(False, False)
        self._build_ui()
        self.grab_set()
        self.transient(parent)

    def _build_ui(self) -> None:
        book = BookService.get_book(self.book_id)
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True, padx=18, pady=14)
        ttk.Label(frame, text=f"Книга: {book['title']}", font=("Arial", 12, "bold")).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.phone_var = tk.StringVar(value="+7 900 000-00-00")
        self.branch_var = tk.StringVar(value=BRANCHES[0])
        self.visit_var = tk.StringVar()
        self.purpose_var = tk.StringVar(value="Учеба / личное чтение")
        fields = [
            ("Телефон:", self.phone_var),
            ("Желаемая дата визита (ГГГГ-ММ-ДД):", self.visit_var),
            ("Цель обращения:", self.purpose_var),
        ]
        row = 1
        ttk.Label(frame, text="Филиал получения:").grid(row=row, column=0, sticky="e", padx=6, pady=6)
        ttk.Combobox(frame, textvariable=self.branch_var, values=BRANCHES, state="readonly", width=38).grid(row=row, column=1, sticky="w", padx=6, pady=6)
        row += 1
        for label, var in fields:
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="e", padx=6, pady=6)
            ttk.Entry(frame, textvariable=var, width=40).grid(row=row, column=1, sticky="w", padx=6, pady=6)
            row += 1
        ttk.Label(frame, text="Комментарий библиотекарю:").grid(row=row, column=0, sticky="ne", padx=6, pady=6)
        self.comment_text = tk.Text(frame, width=40, height=8, wrap="word")
        self.comment_text.grid(row=row, column=1, sticky="w", padx=6, pady=6)
        self.comment_text.insert("1.0", "Прошу подготовить книгу к выдаче. Если экземпляра нет, сообщите о ближайшей дате возврата.")
        row += 1
        note = ttk.Label(frame, text="После одобрения заявка получит статус «Одобрена / выдана», а срок возврата будет рассчитан автоматически на 14 дней.", wraplength=500)
        note.grid(row=row, column=0, columnspan=2, sticky="w", pady=8)
        row += 1
        buttons = ttk.Frame(frame)
        buttons.grid(row=row, column=0, columnspan=2, pady=16)
        ttk.Button(buttons, text="Создать заявку", style="Accent.TButton", command=self.save).pack(side="left", padx=8, ipadx=18)
        ttk.Button(buttons, text="Отмена", command=self.destroy).pack(side="left", padx=8, ipadx=18)

    def save(self) -> None:
        data = {
            "phone": self.phone_var.get(),
            "pickup_branch": self.branch_var.get(),
            "planned_visit_date": self.visit_var.get(),
            "purpose": self.purpose_var.get(),
            "comment": self.comment_text.get("1.0", "end").strip(),
        }
        try:
            RequestService.request_book(self.user, self.book_id, data)
        except AppError as exc:
            show_error(exc)
            return
        show_info("Заявка создана. Статус можно отслеживать во вкладке «Мои заявки».")
        self.on_saved()
        self.destroy()


class BookDialog(tk.Toplevel):
    def __init__(self, parent: MainWindow, user: dict[str, Any], book_id: int | None, on_saved: Callable[[], None]) -> None:
        super().__init__(parent)
        self.parent = parent
        self.user = user
        self.book_id = book_id
        self.on_saved = on_saved
        self.categories = CategoryService.list_categories()
        self.title("Карточка книги")
        self.geometry("580x590")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self._build_ui()
        if book_id is not None:
            self._load_book(book_id)
        self.grab_set()
        self.transient(parent)

    def _build_ui(self) -> None:
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True, padx=18, pady=14)
        self.vars: dict[str, tk.StringVar] = {}
        fields = [
            ("isbn", "ISBN"),
            ("title", "Название"),
            ("author", "Автор"),
            ("publish_year", "Год издания"),
            ("publisher", "Издательство"),
            ("total_copies", "Всего экземпляров"),
            ("available_copies", "Доступно экземпляров"),
        ]
        row = 0
        for key, label in fields:
            ttk.Label(frame, text=f"{label}:").grid(row=row, column=0, sticky="e", padx=6, pady=6)
            var = tk.StringVar()
            ttk.Entry(frame, textvariable=var, width=42).grid(row=row, column=1, sticky="w", padx=6, pady=6)
            self.vars[key] = var
            row += 1
        ttk.Label(frame, text="Категория:").grid(row=row, column=0, sticky="e", padx=6, pady=6)
        self.category_var = tk.StringVar()
        ttk.Combobox(frame, textvariable=self.category_var, values=[cat["name"] for cat in self.categories], state="readonly", width=40).grid(row=row, column=1, sticky="w", padx=6, pady=6)
        row += 1
        ttk.Label(frame, text="Описание:").grid(row=row, column=0, sticky="ne", padx=6, pady=6)
        self.description_text = tk.Text(frame, width=42, height=9, wrap="word")
        self.description_text.grid(row=row, column=1, sticky="w", padx=6, pady=6)
        row += 1
        buttons = ttk.Frame(frame)
        buttons.grid(row=row, column=0, columnspan=2, pady=16)
        ttk.Button(buttons, text="Сохранить", style="Accent.TButton", command=self.save).pack(side="left", padx=8, ipadx=20)
        ttk.Button(buttons, text="Отмена", command=self.close).pack(side="left", padx=8, ipadx=20)
        if self.categories:
            self.category_var.set(self.categories[0]["name"])

    def _load_book(self, book_id: int) -> None:
        try:
            book = BookService.get_book(book_id)
        except AppError as exc:
            show_error(exc)
            self.close()
            return
        for key in ["isbn", "title", "author", "publish_year", "publisher", "total_copies", "available_copies"]:
            self.vars[key].set(str(book[key]))
        self.category_var.set(book["category_name"])
        self.description_text.insert("1.0", book.get("description") or "")

    def _category_id(self) -> int | None:
        for cat in self.categories:
            if cat["name"] == self.category_var.get():
                return cat["id"]
        return None

    def save(self) -> None:
        data = {key: var.get() for key, var in self.vars.items()}
        data["category_id"] = self._category_id()
        data["description"] = self.description_text.get("1.0", "end").strip()
        try:
            if self.book_id is None:
                BookService.create_book(self.user, data)
            else:
                BookService.update_book(self.user, self.book_id, data)
        except AppError as exc:
            show_error(exc)
            return
        show_info("Карточка книги сохранена.")
        self.on_saved()
        self.close()

    def close(self) -> None:
        if self.book_id is not None:
            try:
                LockService.release_lock(self.user, "book", self.book_id)
            except Exception:
                pass
        self.destroy()


def run_app() -> None:
    app = LoginWindow()
    app.mainloop()
