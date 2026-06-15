import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
from security import hash_password

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "city_library_v3.db"
BACKUP_DIR = BASE_DIR / "backups"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _column_exists(conn: sqlite3.Connection, table: str, column: str) -> bool:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(row["name"] == column for row in rows)


def _add_column_if_missing(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    if not _column_exists(conn, table, column):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def create_backup_if_needed() -> None:
    """Создает резервную копию существующей БД перед обновлением схемы."""
    if DB_PATH.exists():
        BACKUP_DIR.mkdir(exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = BACKUP_DIR / f"city_library_before_v3_{stamp}.db"
        if not any(BACKUP_DIR.glob("city_library_before_v3_*.db")):
            shutil.copy2(DB_PATH, backup_path)


def init_db() -> None:
    create_backup_if_needed()
    with get_connection() as conn:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('reader','librarian','admin')),
                status TEXT NOT NULL CHECK(status IN ('active','blocked')) DEFAULT 'active',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                failed_login_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until TEXT,
                last_login_at TEXT
            );

            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                description TEXT
            );

            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                isbn TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                author TEXT NOT NULL,
                category_id INTEGER NOT NULL REFERENCES categories(id),
                publish_year INTEGER NOT NULL,
                publisher TEXT NOT NULL,
                description TEXT,
                total_copies INTEGER NOT NULL CHECK(total_copies >= 0),
                available_copies INTEGER NOT NULL CHECK(available_copies >= 0),
                status TEXT NOT NULL CHECK(status IN ('active','archived')) DEFAULT 'active',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS borrow_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                book_id INTEGER NOT NULL REFERENCES books(id),
                status TEXT NOT NULL CHECK(status IN ('new','approved','rejected','returned','cancelled')) DEFAULT 'new',
                comment TEXT,
                phone TEXT,
                pickup_branch TEXT,
                planned_visit_date TEXT,
                purpose TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                due_date TEXT
            );

            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                request_id INTEGER NOT NULL UNIQUE REFERENCES borrow_requests(id),
                user_id INTEGER NOT NULL REFERENCES users(id),
                book_id INTEGER NOT NULL REFERENCES books(id),
                issued_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                due_date TEXT NOT NULL,
                returned_at TEXT,
                status TEXT NOT NULL CHECK(status IN ('issued','returned','overdue')) DEFAULT 'issued'
            );

            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                book_id INTEGER NOT NULL REFERENCES books(id),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, book_id)
            );

            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                category TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('new','processed')) DEFAULT 'new',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS schema_version (
                id INTEGER PRIMARY KEY CHECK(id = 1),
                version TEXT NOT NULL,
                applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER REFERENCES users(id),
                username TEXT,
                action TEXT NOT NULL,
                object_type TEXT,
                object_id INTEGER,
                details TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS data_locks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                object_type TEXT NOT NULL,
                object_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL REFERENCES users(id),
                locked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                lock_until TEXT,
                UNIQUE(object_type, object_id)
            );
            """
        )
        # Миграция на случай запуска поверх базы первой версии.
        for column, definition in [
            ("phone", "TEXT"),
            ("pickup_branch", "TEXT"),
            ("planned_visit_date", "TEXT"),
            ("purpose", "TEXT"),
        ]:
            _add_column_if_missing(conn, "borrow_requests", column, definition)
        for column, definition in [
            ("failed_login_attempts", "INTEGER NOT NULL DEFAULT 0"),
            ("locked_until", "TEXT"),
            ("last_login_at", "TEXT"),
        ]:
            _add_column_if_missing(conn, "users", column, definition)
        _add_column_if_missing(conn, "data_locks", "lock_until", "TEXT")
        conn.execute("INSERT OR REPLACE INTO schema_version(id, version, applied_at) VALUES(1, '3.0', CURRENT_TIMESTAMP)")
        seed_data(conn)
        conn.commit()


def seed_data(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM users")
    if cur.fetchone()[0] == 0:
        users = [
            ("admin", "Администратор библиотеки", "admin@library.local", hash_password("admin123"), "admin"),
            ("librarian", "Главный библиотекарь", "librarian@library.local", hash_password("librarian123"), "librarian"),
            ("reader", "Иван Петров", "reader@library.local", hash_password("reader123"), "reader"),
        ]
        cur.executemany(
            "INSERT INTO users(username, full_name, email, password_hash, role) VALUES(?,?,?,?,?)",
            users,
        )

    cur.execute("SELECT COUNT(*) FROM categories")
    if cur.fetchone()[0] == 0:
        categories = [
            ("Художественная литература", "Романы, повести и рассказы для массового чтения"),
            ("Научная литература", "Книги по естественным и техническим наукам"),
            ("История города", "Издания об истории, архитектуре и культуре города"),
            ("Детская литература", "Книги для детей и подростков"),
            ("Учебная литература", "Учебники, пособия и справочные материалы"),
            ("Электронные ресурсы", "Книги и пособия, доступные в электронном фонде"),
        ]
        cur.executemany("INSERT INTO categories(name, description) VALUES(?,?)", categories)

    cur.execute("SELECT COUNT(*) FROM books")
    if cur.fetchone()[0] == 0:
        category_id = {row["name"]: row["id"] for row in cur.execute("SELECT id, name FROM categories")}
        books = [
            ("978-5-17-123456-1", "Мастер и Маргарита", "М. А. Булгаков", category_id["Художественная литература"], 1967, "Городское издательство", "Классический роман для фонда городской библиотеки. Подходит для школьной и самостоятельной программы чтения.", 8, 8),
            ("978-5-04-987654-2", "Преступление и наказание", "Ф. М. Достоевский", category_id["Художественная литература"], 1866, "Литературный дом", "Произведение русской классики, часто запрашиваемое читателями старших классов и студентами.", 6, 6),
            ("978-5-222-111111-3", "История родного города", "А. Н. Соколов", category_id["История города"], 2021, "Муниципальная типография", "Книга о городских кварталах, памятниках, улицах и известных жителях города.", 4, 4),
            ("978-5-699-333333-4", "Основы программирования", "С. В. Кузнецов", category_id["Учебная литература"], 2023, "ТехноПресс", "Учебное пособие по базовым алгоритмам, структурам данных и практическим заданиям.", 10, 10),
            ("978-5-001-222222-5", "Краткая история времени", "С. Хокинг", category_id["Научная литература"], 1988, "Наука", "Научно-популярная книга о космологии, времени и устройстве Вселенной.", 5, 5),
            ("978-5-389-456789-6", "Приключения Незнайки", "Н. Н. Носов", category_id["Детская литература"], 1954, "Детская книга", "Детская повесть для младшего и среднего школьного возраста.", 7, 7),
            ("978-5-777-908070-7", "Архитектура городских библиотек", "Е. В. Морозова", category_id["История города"], 2020, "Урбанистика", "Книга о развитии библиотечных пространств, открытых читальных залов и городских культурных центров.", 3, 3),
            ("978-5-000-135791-8", "Базы данных для начинающих", "П. И. Орлов", category_id["Учебная литература"], 2022, "Информатика", "Учебник по проектированию реляционных баз данных и SQL-запросов.", 9, 9),
            ("978-5-555-202401-9", "Электронный каталог библиотек", "Н. В. Белова", category_id["Электронные ресурсы"], 2024, "DigitalLibrary", "Пособие по организации электронных каталогов, поиску по фонду и онлайн-заявкам читателей.", 5, 5),
            ("978-5-555-202313-0", "Городские легенды и архивы", "В. П. Антонов", category_id["История города"], 2023, "Архивный дом", "Сборник материалов городского архива, легенд, фотографий и исследовательских заметок.", 2, 2),
            ("978-5-555-202212-4", "Python для школьников", "О. И. Павлова", category_id["Учебная литература"], 2022, "КодКласс", "Практикум по Python с заданиями для кружков, школ и самостоятельного обучения.", 6, 6),
        ]
        cur.executemany(
            """
            INSERT INTO books(isbn, title, author, category_id, publish_year, publisher,
                              description, total_copies, available_copies)
            VALUES(?,?,?,?,?,?,?,?,?)
            """,
            books,
        )

    cur.execute("SELECT COUNT(*) FROM feedback")
    if cur.fetchone()[0] == 0:
        reader_id = cur.execute("SELECT id FROM users WHERE username='reader'").fetchone()[0]
        demo_feedback = [
            (reader_id, 5, "Каталог", "После добавления фильтра по доступности стало быстрее искать книги, которые можно забрать сейчас.", "processed"),
            (reader_id, 4, "Заявка", "Нужно видеть филиал получения и дату визита прямо в списке заявок.", "new"),
        ]
        cur.executemany(
            "INSERT INTO feedback(user_id, rating, category, message, status) VALUES(?,?,?,?,?)",
            demo_feedback,
        )
