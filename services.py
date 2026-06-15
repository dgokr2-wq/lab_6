from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Any

from db import get_connection
from exceptions import AccessDeniedError, LockError, NotFoundError, ValidationError
from security import hash_password, verify_password, validate_password_strength
from logger_setup import logger

ROLE_LABELS = {
    "reader": "Читатель",
    "librarian": "Библиотекарь",
    "admin": "Администратор",
}

STATUS_LABELS = {
    "active": "Активен",
    "blocked": "Заблокирован",
}

REQUEST_STATUS_LABELS = {
    "new": "Новая",
    "approved": "Одобрена / выдана",
    "rejected": "Отклонена",
    "returned": "Возвращена",
    "cancelled": "Отменена",
}

LOAN_STATUS_LABELS = {
    "issued": "Выдана",
    "returned": "Возвращена",
    "overdue": "Просрочена",
}

FEEDBACK_STATUS_LABELS = {
    "new": "Новый",
    "processed": "Обработан",
}

ROLE_PERMISSIONS = {
    "reader": {
        "view_catalog",
        "request_book",
        "view_own_requests",
        "register_reader",
        "manage_own_favorites",
        "send_feedback",
    },
    "librarian": {
        "view_catalog",
        "view_all_requests",
        "approve_request",
        "reject_request",
        "return_book",
        "manage_books",
        "view_loans",
        "view_feedback",
    },
    "admin": {
        "view_catalog",
        "view_all_requests",
        "approve_request",
        "reject_request",
        "return_book",
        "manage_books",
        "manage_users",
        "manage_locks",
        "view_loans",
        "view_feedback",
        "process_feedback",
        "view_audit_log",
    },
}

BRANCHES = [
    "Центральная городская библиотека",
    "Детская библиотека",
    "Библиотека микрорайона Северный",
    "Электронная выдача / читальный зал",
]

ALPHA_TEST_NOTES = [
    {
        "code": "A-01",
        "problem": "Читателю сложно быстро найти книгу по автору, категории, году и наличию.",
        "priority": "Высокий",
        "decision": "Добавлена расширенная фильтрация каталога и флаг «только доступные»."
    },
    {
        "code": "A-02",
        "problem": "Нет возможности отложить интересные книги и вернуться к ним позже.",
        "priority": "Средний",
        "decision": "Добавлен раздел «Избранное» для читателя."
    },
    {
        "code": "A-03",
        "problem": "Первая версия заявки была слишком короткой для обработки библиотекарем.",
        "priority": "Высокий",
        "decision": "Добавлены телефон, филиал получения, желаемая дата визита и цель обращения."
    },
    {
        "code": "A-04",
        "problem": "Читатель хотел видеть понятный статус заявки и срок возврата.",
        "priority": "Высокий",
        "decision": "Расширен список «Мои заявки» и таблица выдач."
    },
    {
        "code": "A-05",
        "problem": "Не было отдельного канала обратной связи после проверки MVP.",
        "priority": "Средний",
        "decision": "Добавлен feedback-модуль с оценкой, категорией и текстом замечания."
    },
]


def row_to_dict(row: Any) -> dict[str, Any] | None:
    if row is None:
        return None
    return dict(row)


def _current_time() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def write_audit(action: str, user: dict[str, Any] | None = None, object_type: str = "", object_id: int | None = None, details: str = "") -> None:
    """Пишет событие в таблицу audit_log и файл logs/app.log."""
    username = user.get("username") if user else None
    user_id = user.get("id") if user else None
    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO audit_log(user_id, username, action, object_type, object_id, details) VALUES(?,?,?,?,?,?)",
                (user_id, username, action, object_type or None, object_id, details or None),
            )
            conn.commit()
    except Exception:
        # Журнал не должен ломать основную бизнес-операцию.
        pass
    logger.info("%s | user=%s | object=%s:%s | %s", action, username or "anonymous", object_type or "-", object_id or "-", details)


def require_permission(user: dict[str, Any], permission: str) -> None:
    if user is None:
        raise AccessDeniedError("Пользователь не авторизован.")
    if user.get("status") != "active":
        raise AccessDeniedError("Учетная запись заблокирована.")
    if permission not in ROLE_PERMISSIONS.get(user.get("role"), set()):
        raise AccessDeniedError("Недостаточно прав для выполнения операции.")


def validate_non_empty(value: str, field_name: str) -> str:
    value = (value or "").strip()
    if not value:
        raise ValidationError(f"Поле «{field_name}» обязательно для заполнения.")
    return value


def validate_optional_date(value: str, field_name: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    try:
        datetime.strptime(value, "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError(f"Поле «{field_name}» должно быть в формате ГГГГ-ММ-ДД.") from exc
    return value


class UserService:
    @staticmethod
    def login(username: str, password: str) -> dict[str, Any]:
        username = validate_non_empty(username, "логин")
        password = validate_non_empty(password, "пароль")
        now = _current_time()
        with get_connection() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
            if row is None:
                write_audit("login_failed", None, "user", None, f"unknown username={username}")
                raise ValidationError("Неверный логин или пароль.")
            if row["locked_until"] and row["locked_until"] > now:
                write_audit("login_locked", row_to_dict(row), "user", row["id"], f"locked_until={row['locked_until']}")
                raise AccessDeniedError(f"Учетная запись временно заблокирована до {row['locked_until']}.")
            if not verify_password(password, row["password_hash"]):
                attempts = int(row["failed_login_attempts"] or 0) + 1
                locked_until = None
                if attempts >= 5:
                    locked_until = (datetime.now() + timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M:%S")
                    attempts = 0
                conn.execute(
                    "UPDATE users SET failed_login_attempts=?, locked_until=? WHERE id=?",
                    (attempts, locked_until, row["id"]),
                )
                conn.commit()
                write_audit("login_failed", row_to_dict(row), "user", row["id"], "wrong password")
                raise ValidationError("Неверный логин или пароль.")
            conn.execute(
                "UPDATE users SET failed_login_attempts=0, locked_until=NULL, last_login_at=CURRENT_TIMESTAMP WHERE id=?",
                (row["id"],),
            )
            conn.commit()
        user = row_to_dict(row)
        if user["status"] != "active":
            write_audit("login_blocked", user, "user", user["id"], "account status blocked")
            raise AccessDeniedError("Учетная запись заблокирована администратором.")
        write_audit("login_success", user, "user", user["id"], "")
        return user

    @staticmethod
    def register(username: str, full_name: str, email: str, password: str, confirm: str) -> int:
        username = validate_non_empty(username, "логин")
        full_name = validate_non_empty(full_name, "ФИО")
        email = validate_non_empty(email, "email")
        password = validate_non_empty(password, "пароль")
        confirm = validate_non_empty(confirm, "повтор пароля")
        if len(username) < 3:
            raise ValidationError("Логин должен быть не короче 3 символов.")
        if not re.match(r"^[\w.\-]+@[\w.\-]+\.\w+$", email):
            raise ValidationError("Email указан некорректно.")
        try:
            validate_password_strength(password)
        except ValueError as exc:
            raise ValidationError(str(exc)) from exc
        if password != confirm:
            raise ValidationError("Пароли не совпадают.")
        with get_connection() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO users(username, full_name, email, password_hash, role, status)
                    VALUES(?,?,?,?, 'reader', 'active')
                    """,
                    (username, full_name, email, hash_password(password)),
                )
                conn.commit()
                write_audit("user_register", {"id": cur.lastrowid, "username": username}, "user", cur.lastrowid, "reader created")
                return cur.lastrowid
            except Exception as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValidationError("Пользователь с таким логином или email уже существует.") from exc
                raise

    @staticmethod
    def list_users(current_user: dict[str, Any]) -> list[dict[str, Any]]:
        require_permission(current_user, "manage_users")
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT id, username, full_name, email, role, status, created_at FROM users ORDER BY id"
            ).fetchall()
        return [row_to_dict(row) for row in rows]

    @staticmethod
    def update_user(current_user: dict[str, Any], user_id: int, role: str, status: str) -> None:
        require_permission(current_user, "manage_users")
        if role not in ROLE_LABELS:
            raise ValidationError("Выбрана некорректная роль.")
        if status not in STATUS_LABELS:
            raise ValidationError("Выбран некорректный статус пользователя.")
        if int(user_id) == int(current_user["id"]) and status == "blocked":
            raise ValidationError("Нельзя заблокировать собственную учетную запись.")
        with get_connection() as conn:
            cur = conn.execute("UPDATE users SET role = ?, status = ? WHERE id = ?", (role, status, user_id))
            if cur.rowcount == 0:
                raise NotFoundError("Пользователь не найден.")
            conn.commit()
            write_audit("user_update", current_user, "user", user_id, f"role={role}; status={status}")


class CategoryService:
    @staticmethod
    def list_categories() -> list[dict[str, Any]]:
        with get_connection() as conn:
            rows = conn.execute("SELECT * FROM categories ORDER BY name").fetchall()
        return [row_to_dict(row) for row in rows]


class BookService:
    @staticmethod
    def list_books(
        search: str = "",
        category_id: int | None = None,
        include_archived: bool = False,
        author: str = "",
        year_from: str = "",
        year_to: str = "",
        available_only: bool = False,
        sort_by: str = "title",
    ) -> list[dict[str, Any]]:
        query = [
            """
            SELECT b.*, c.name AS category_name
            FROM books b
            JOIN categories c ON c.id = b.category_id
            WHERE 1=1
            """
        ]
        params: list[Any] = []
        if not include_archived:
            query.append("AND b.status = 'active'")
        if search.strip():
            like = f"%{search.strip()}%"
            query.append("AND (b.title LIKE ? OR b.author LIKE ? OR b.isbn LIKE ? OR b.publisher LIKE ? OR b.description LIKE ?)")
            params.extend([like, like, like, like, like])
        if author.strip():
            query.append("AND b.author LIKE ?")
            params.append(f"%{author.strip()}%")
        if category_id:
            query.append("AND b.category_id = ?")
            params.append(category_id)
        if year_from.strip():
            try:
                y_from = int(year_from)
            except ValueError as exc:
                raise ValidationError("Год «от» должен быть целым числом.") from exc
            query.append("AND b.publish_year >= ?")
            params.append(y_from)
        if year_to.strip():
            try:
                y_to = int(year_to)
            except ValueError as exc:
                raise ValidationError("Год «до» должен быть целым числом.") from exc
            query.append("AND b.publish_year <= ?")
            params.append(y_to)
        if available_only:
            query.append("AND b.available_copies > 0")
        sort_options = {
            "title": "b.title COLLATE NOCASE ASC",
            "year_desc": "b.publish_year DESC, b.title COLLATE NOCASE ASC",
            "available_desc": "b.available_copies DESC, b.title COLLATE NOCASE ASC",
            "category": "c.name COLLATE NOCASE ASC, b.title COLLATE NOCASE ASC",
        }
        query.append("ORDER BY " + sort_options.get(sort_by, sort_options["title"]))
        with get_connection() as conn:
            rows = conn.execute(" ".join(query), params).fetchall()
        return [row_to_dict(row) for row in rows]

    @staticmethod
    def get_book(book_id: int) -> dict[str, Any]:
        with get_connection() as conn:
            row = conn.execute(
                """
                SELECT b.*, c.name AS category_name
                FROM books b JOIN categories c ON c.id = b.category_id
                WHERE b.id = ?
                """,
                (book_id,),
            ).fetchone()
        if row is None:
            raise NotFoundError("Книга не найдена.")
        return row_to_dict(row)

    @staticmethod
    def validate_book_data(data: dict[str, Any], old_available: int | None = None, old_total: int | None = None) -> dict[str, Any]:
        isbn = validate_non_empty(data.get("isbn", ""), "ISBN")
        title = validate_non_empty(data.get("title", ""), "название")
        author = validate_non_empty(data.get("author", ""), "автор")
        publisher = validate_non_empty(data.get("publisher", ""), "издательство")
        description = (data.get("description") or "").strip()
        try:
            category_id = int(data.get("category_id"))
        except Exception as exc:
            raise ValidationError("Не выбрана категория книги.") from exc
        try:
            publish_year = int(data.get("publish_year"))
        except Exception as exc:
            raise ValidationError("Год издания должен быть целым числом.") from exc
        current_year = datetime.now().year + 1
        if publish_year < 1450 or publish_year > current_year:
            raise ValidationError("Год издания указан некорректно.")
        try:
            total_copies = int(data.get("total_copies"))
            available_copies = int(data.get("available_copies"))
        except Exception as exc:
            raise ValidationError("Количество экземпляров должно быть целым числом.") from exc
        if total_copies < 0 or available_copies < 0:
            raise ValidationError("Количество экземпляров не может быть отрицательным.")
        if available_copies > total_copies:
            raise ValidationError("Доступных экземпляров не может быть больше общего количества.")
        if old_total is not None and old_available is not None:
            issued = old_total - old_available
            if total_copies < issued:
                raise ValidationError(f"Общее количество нельзя сделать меньше числа выданных экземпляров: {issued}.")
            if total_copies - available_copies < issued:
                raise ValidationError("Нельзя списать экземпляры, которые уже выданы читателям.")
        return {
            "isbn": isbn,
            "title": title,
            "author": author,
            "category_id": category_id,
            "publish_year": publish_year,
            "publisher": publisher,
            "description": description,
            "total_copies": total_copies,
            "available_copies": available_copies,
        }

    @staticmethod
    def create_book(current_user: dict[str, Any], data: dict[str, Any]) -> int:
        require_permission(current_user, "manage_books")
        clean = BookService.validate_book_data(data)
        with get_connection() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO books(isbn, title, author, category_id, publish_year, publisher,
                                      description, total_copies, available_copies)
                    VALUES(:isbn, :title, :author, :category_id, :publish_year, :publisher,
                           :description, :total_copies, :available_copies)
                    """,
                    clean,
                )
                conn.commit()
                write_audit("book_create", current_user, "book", cur.lastrowid, clean["title"])
                return cur.lastrowid
            except Exception as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValidationError("Книга с таким ISBN уже существует.") from exc
                raise

    @staticmethod
    def update_book(current_user: dict[str, Any], book_id: int, data: dict[str, Any]) -> None:
        require_permission(current_user, "manage_books")
        old = BookService.get_book(book_id)
        clean = BookService.validate_book_data(data, old_available=old["available_copies"], old_total=old["total_copies"])
        with get_connection() as conn:
            try:
                cur = conn.execute(
                    """
                    UPDATE books
                    SET isbn = :isbn, title = :title, author = :author, category_id = :category_id,
                        publish_year = :publish_year, publisher = :publisher, description = :description,
                        total_copies = :total_copies, available_copies = :available_copies,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = :id
                    """,
                    {**clean, "id": book_id},
                )
                if cur.rowcount == 0:
                    raise NotFoundError("Книга не найдена.")
                conn.commit()
                write_audit("book_update", current_user, "book", book_id, clean["title"])
            except Exception as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ValidationError("Книга с таким ISBN уже существует.") from exc
                raise

    @staticmethod
    def archive_book(current_user: dict[str, Any], book_id: int) -> None:
        require_permission(current_user, "manage_books")
        with get_connection() as conn:
            issued = conn.execute("SELECT COUNT(*) FROM loans WHERE book_id = ? AND status = 'issued'", (book_id,)).fetchone()[0]
            if issued:
                raise ValidationError("Нельзя снять с выдачи книгу, у которой есть активные выдачи.")
            cur = conn.execute("UPDATE books SET status='archived', updated_at=CURRENT_TIMESTAMP WHERE id=?", (book_id,))
            if cur.rowcount == 0:
                raise NotFoundError("Книга не найдена.")
            conn.commit()
            write_audit("book_archive", current_user, "book", book_id, "archived")


class FavoriteService:
    @staticmethod
    def add_favorite(current_user: dict[str, Any], book_id: int) -> None:
        require_permission(current_user, "manage_own_favorites")
        book = BookService.get_book(book_id)
        if book["status"] != "active":
            raise ValidationError("Нельзя добавить в избранное книгу, снятую с выдачи.")
        with get_connection() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO favorites(user_id, book_id) VALUES(?,?)",
                (current_user["id"], book_id),
            )
            conn.commit()
            write_audit("favorite_toggle", current_user, "book", book_id, "add")

    @staticmethod
    def remove_favorite(current_user: dict[str, Any], book_id: int) -> None:
        require_permission(current_user, "manage_own_favorites")
        with get_connection() as conn:
            conn.execute("DELETE FROM favorites WHERE user_id=? AND book_id=?", (current_user["id"], book_id))
            conn.commit()
            write_audit("favorite_toggle", current_user, "book", book_id, "remove")

    @staticmethod
    def list_favorites(current_user: dict[str, Any]) -> list[dict[str, Any]]:
        require_permission(current_user, "manage_own_favorites")
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT f.created_at AS favorite_at, b.*, c.name AS category_name
                FROM favorites f
                JOIN books b ON b.id = f.book_id
                JOIN categories c ON c.id = b.category_id
                WHERE f.user_id = ?
                ORDER BY f.created_at DESC
                """,
                (current_user["id"],),
            ).fetchall()
        return [row_to_dict(row) for row in rows]

    @staticmethod
    def is_favorite(current_user: dict[str, Any], book_id: int) -> bool:
        if current_user.get("role") != "reader":
            return False
        with get_connection() as conn:
            row = conn.execute(
                "SELECT id FROM favorites WHERE user_id=? AND book_id=?",
                (current_user["id"], book_id),
            ).fetchone()
        return row is not None


class RequestService:
    @staticmethod
    def request_book(current_user: dict[str, Any], book_id: int, data: dict[str, Any] | None = None) -> int:
        require_permission(current_user, "request_book")
        data = data or {}
        book = BookService.get_book(book_id)
        if book["status"] != "active":
            raise ValidationError("Книга снята с выдачи.")
        if book["available_copies"] <= 0:
            raise ValidationError("Нет доступных экземпляров для выдачи.")
        phone = validate_non_empty(data.get("phone", ""), "телефон")
        if not re.match(r"^[+\d\s()\-]{6,24}$", phone):
            raise ValidationError("Телефон указан некорректно.")
        pickup_branch = validate_non_empty(data.get("pickup_branch", ""), "филиал получения")
        if pickup_branch not in BRANCHES:
            raise ValidationError("Выбран некорректный филиал получения.")
        planned_visit_date = validate_optional_date(data.get("planned_visit_date", ""), "желаемая дата визита")
        purpose = (data.get("purpose") or "").strip()
        comment = (data.get("comment") or "").strip()
        if len(comment) > 500 or len(purpose) > 300:
            raise ValidationError("Комментарий или цель обращения слишком длинные.")
        with get_connection() as conn:
            existing = conn.execute(
                """
                SELECT COUNT(*) FROM borrow_requests
                WHERE user_id = ? AND book_id = ? AND status IN ('new','approved')
                """,
                (current_user["id"], book_id),
            ).fetchone()[0]
            if existing:
                raise ValidationError("По этой книге уже есть активная заявка или выдача.")
            cur = conn.execute(
                """
                INSERT INTO borrow_requests(user_id, book_id, status, comment, phone, pickup_branch, planned_visit_date, purpose)
                VALUES(?,?, 'new', ?, ?, ?, ?, ?)
                """,
                (current_user["id"], book_id, comment, phone, pickup_branch, planned_visit_date, purpose),
            )
            conn.commit()
            write_audit("request_create", current_user, "borrow_request", cur.lastrowid, f"book_id={book_id}")
            return cur.lastrowid

    @staticmethod
    def list_requests(current_user: dict[str, Any], only_mine: bool = False) -> list[dict[str, Any]]:
        if only_mine or current_user["role"] == "reader":
            require_permission(current_user, "view_own_requests")
            where = "WHERE r.user_id = ?"
            params = [current_user["id"]]
        else:
            require_permission(current_user, "view_all_requests")
            where = ""
            params = []
        with get_connection() as conn:
            rows = conn.execute(
                f"""
                SELECT r.*, u.username, u.full_name, b.title, b.author, b.isbn,
                       l.id AS loan_id, l.issued_at, l.returned_at, l.status AS loan_status
                FROM borrow_requests r
                JOIN users u ON u.id = r.user_id
                JOIN books b ON b.id = r.book_id
                LEFT JOIN loans l ON l.request_id = r.id
                {where}
                ORDER BY r.id DESC
                """,
                params,
            ).fetchall()
        return [row_to_dict(row) for row in rows]

    @staticmethod
    def approve_request(current_user: dict[str, Any], request_id: int) -> None:
        require_permission(current_user, "approve_request")
        due_date = (datetime.now() + timedelta(days=14)).strftime("%Y-%m-%d")
        with get_connection() as conn:
            req = conn.execute("SELECT * FROM borrow_requests WHERE id = ?", (request_id,)).fetchone()
            if req is None:
                raise NotFoundError("Заявка не найдена.")
            if req["status"] != "new":
                raise ValidationError("Одобрить можно только новую заявку.")
            book = conn.execute("SELECT * FROM books WHERE id = ?", (req["book_id"],)).fetchone()
            if book is None or book["status"] != "active":
                raise ValidationError("Книга недоступна для выдачи.")
            if book["available_copies"] <= 0:
                raise ValidationError("Нет доступных экземпляров для выдачи.")
            conn.execute("UPDATE books SET available_copies = available_copies - 1, updated_at=CURRENT_TIMESTAMP WHERE id = ?", (req["book_id"],))
            conn.execute("UPDATE borrow_requests SET status='approved', due_date=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (due_date, request_id))
            conn.execute(
                """
                INSERT INTO loans(request_id, user_id, book_id, due_date, status)
                VALUES(?,?,?,?, 'issued')
                """,
                (request_id, req["user_id"], req["book_id"], due_date),
            )
            conn.commit()
            write_audit("request_approve", current_user, "borrow_request", request_id, f"due_date={due_date}")

    @staticmethod
    def reject_request(current_user: dict[str, Any], request_id: int) -> None:
        require_permission(current_user, "reject_request")
        with get_connection() as conn:
            cur = conn.execute("UPDATE borrow_requests SET status='rejected', updated_at=CURRENT_TIMESTAMP WHERE id=? AND status='new'", (request_id,))
            if cur.rowcount == 0:
                raise ValidationError("Отклонить можно только новую заявку.")
            conn.commit()
            write_audit("request_reject", current_user, "borrow_request", request_id, "rejected")

    @staticmethod
    def return_book(current_user: dict[str, Any], request_id: int) -> None:
        require_permission(current_user, "return_book")
        with get_connection() as conn:
            loan = conn.execute("SELECT * FROM loans WHERE request_id = ? AND status = 'issued'", (request_id,)).fetchone()
            if loan is None:
                raise ValidationError("По заявке нет активной выдачи.")
            conn.execute("UPDATE loans SET status='returned', returned_at=CURRENT_TIMESTAMP WHERE id=?", (loan["id"],))
            conn.execute("UPDATE borrow_requests SET status='returned', updated_at=CURRENT_TIMESTAMP WHERE id=?", (request_id,))
            conn.execute("UPDATE books SET available_copies = available_copies + 1, updated_at=CURRENT_TIMESTAMP WHERE id=?", (loan["book_id"],))
            conn.commit()
            write_audit("request_return", current_user, "borrow_request", request_id, "returned")


class FeedbackService:
    @staticmethod
    def create_feedback(current_user: dict[str, Any], rating: str, category: str, message: str) -> int:
        require_permission(current_user, "send_feedback")
        try:
            rating_int = int(rating)
        except ValueError as exc:
            raise ValidationError("Оценка должна быть числом от 1 до 5.") from exc
        if rating_int < 1 or rating_int > 5:
            raise ValidationError("Оценка должна быть от 1 до 5.")
        category = validate_non_empty(category, "категория отзыва")
        message = validate_non_empty(message, "текст отзыва")
        if len(message) < 10:
            raise ValidationError("Текст отзыва должен быть не короче 10 символов.")
        if len(message) > 800:
            raise ValidationError("Текст отзыва слишком длинный.")
        with get_connection() as conn:
            cur = conn.execute(
                "INSERT INTO feedback(user_id, rating, category, message, status) VALUES(?,?,?,?, 'new')",
                (current_user["id"], rating_int, category, message),
            )
            conn.commit()
            write_audit("feedback_create", current_user, "feedback", cur.lastrowid, category)
            return cur.lastrowid

    @staticmethod
    def list_feedback(current_user: dict[str, Any]) -> list[dict[str, Any]]:
        require_permission(current_user, "view_feedback")
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT f.*, u.username, u.full_name
                FROM feedback f
                LEFT JOIN users u ON u.id = f.user_id
                ORDER BY f.id DESC
                """
            ).fetchall()
        return [row_to_dict(row) for row in rows]

    @staticmethod
    def mark_processed(current_user: dict[str, Any], feedback_id: int) -> None:
        require_permission(current_user, "process_feedback")
        with get_connection() as conn:
            cur = conn.execute("UPDATE feedback SET status='processed' WHERE id=?", (feedback_id,))
            if cur.rowcount == 0:
                raise NotFoundError("Отзыв не найден.")
            conn.commit()
            write_audit("feedback_processed", current_user, "feedback", feedback_id, "processed")


class BetaTestService:
    @staticmethod
    def summary() -> dict[str, Any]:
        return {
            "participants": 6,
            "completed_core": 5,
            "notes": 7,
            "critical": 0,
            "decision": "Версия 3.0 готова для размещения в тестовом окружении после исправления замечаний P1.",
        }


class AuditLogService:
    @staticmethod
    def list_events(current_user: dict[str, Any], limit: int = 100) -> list[dict[str, Any]]:
        require_permission(current_user, "view_audit_log")
        with get_connection() as conn:
            rows = conn.execute(
                "SELECT * FROM audit_log ORDER BY id DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [row_to_dict(row) for row in rows]


class AlphaTestService:
    @staticmethod
    def summary() -> dict[str, Any]:
        return {
            "participants": 6,
            "notes": len(ALPHA_TEST_NOTES),
            "high_priority": sum(1 for note in ALPHA_TEST_NOTES if note["priority"] == "Высокий"),
            "blocking_failures": 0,
            "notes_table": ALPHA_TEST_NOTES,
        }


class LockService:
    @staticmethod
    def acquire_lock(current_user: dict[str, Any], object_type: str, object_id: int) -> None:
        with get_connection() as conn:
            existing = conn.execute(
                """
                SELECT l.*, u.username
                FROM data_locks l JOIN users u ON u.id = l.user_id
                WHERE object_type = ? AND object_id = ?
                """,
                (object_type, object_id),
            ).fetchone()
            if existing and existing["user_id"] != current_user["id"]:
                raise LockError(f"Объект уже редактируется пользователем {existing['username']}.")
            if existing:
                return
            lock_until = (datetime.now() + timedelta(minutes=30)).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute("INSERT INTO data_locks(object_type, object_id, user_id, lock_until) VALUES(?,?,?,?)", (object_type, object_id, current_user["id"], lock_until))
            conn.commit()
            write_audit("lock_acquire", current_user, object_type, object_id, f"lock_until={lock_until}")

    @staticmethod
    def release_lock(current_user: dict[str, Any], object_type: str, object_id: int) -> None:
        with get_connection() as conn:
            conn.execute("DELETE FROM data_locks WHERE object_type = ? AND object_id = ? AND user_id = ?", (object_type, object_id, current_user["id"]))
            conn.commit()

    @staticmethod
    def list_locks(current_user: dict[str, Any]) -> list[dict[str, Any]]:
        require_permission(current_user, "manage_locks")
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT l.*, u.username, u.full_name
                FROM data_locks l JOIN users u ON u.id = l.user_id
                ORDER BY l.locked_at DESC
                """
            ).fetchall()
        return [row_to_dict(row) for row in rows]

    @staticmethod
    def clear_lock(current_user: dict[str, Any], lock_id: int) -> None:
        require_permission(current_user, "manage_locks")
        with get_connection() as conn:
            cur = conn.execute("DELETE FROM data_locks WHERE id = ?", (lock_id,))
            if cur.rowcount == 0:
                raise NotFoundError("Блокировка не найдена.")
            conn.commit()
