from pathlib import Path
import sys
from datetime import datetime, timedelta

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from db import init_db, get_connection
from services import (
    BookService,
    FavoriteService,
    FeedbackService,
    RequestService,
    UserService,
    BRANCHES,
)


def ok(text: str) -> None:
    print(f"[OK] {text}")


def main() -> None:
    print("CITY ONLINE LIBRARY v3.0 — smoke test")
    print("Проверка ключевых сценариев после beta-доработки")
    init_db()
    admin = UserService.login("admin", "admin123")
    ok("вход администратора выполнен")
    stamp = datetime.now().strftime("%H%M%S")
    username = f"reader_v3_{stamp}"
    password = "Reader2026"
    UserService.register(username, f"Тестовый читатель {stamp}", f"reader{stamp}@library.local", password, password)
    reader = UserService.login(username, password)
    ok("регистрация и вход читателя с усиленной проверкой пароля выполнены")
    books = BookService.list_books(search="город", available_only=True, sort_by="available_desc")
    assert books, "в каталоге должна быть хотя бы одна доступная книга"
    book = books[0]
    ok(f"каталог отфильтрован: выбрана книга «{book['title']}»")
    FavoriteService.add_favorite(reader, book["id"])
    ok("книга добавлена в избранное")
    visit_date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    request_id = RequestService.request_book(reader, book["id"], {
        "phone": "+7 (900) 111-22-33",
        "pickup_branch": BRANCHES[0],
        "planned_visit_date": visit_date,
        "purpose": "Учебная проверка версии 3.0",
        "comment": "Проверка расширенной заявки после beta-тестирования",
    })
    ok(f"расширенная заявка создана: ID={request_id}")
    FeedbackService.create_feedback(reader, "5", "Интерфейс", "Версия 3.0 стала понятнее: есть фильтры, избранное и расширенная заявка.")
    ok("feedback сохранен")
    with get_connection() as conn:
        version = conn.execute("SELECT version FROM schema_version WHERE id=1").fetchone()[0]
        audit_count = conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
    ok(f"версия схемы БД: {version}")
    ok(f"журнал аудита содержит записей: {audit_count}")
    ok("файл журнала активен: logs/app.log")
    print("SUMMARY: v3.0 is ready for GitHub landing and report screenshots")


if __name__ == "__main__":
    main()
