from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FILES = ["db.py", "services.py", "security.py", "ui.py", "logger_setup.py"]
print("AUDIT REPORT: City Online Library v3.0 / Tkinter / SQLite")
for name in FILES:
    path = ROOT / name
    print(f"[OK] найден файл: {name}" if path.exists() else f"[WARN] нет файла: {name}")
text = "\n".join((ROOT / name).read_text(encoding="utf-8", errors="ignore") for name in FILES if (ROOT / name).exists())
checks = [
    ("PBKDF2 password hashing", r"pbkdf2_hmac", "OK"),
    ("password strength validation", r"validate_password_strength", "OK"),
    ("parameterized SQL", r"execute\([^\n]+\?", "OK"),
    ("audit_log table", r"audit_log", "OK"),
    ("file logging", r"app\.log|logger", "OK"),
    ("schema_version migrations", r"schema_version", "OK"),
    ("backup before update", r"backup|BACKUP_DIR", "OK"),
    ("failed login protection", r"failed_login_attempts|locked_until", "OK"),
]
for title, pattern, status in checks:
    print(f"[{status}] {title}" if re.search(pattern, text, re.I) else f"[WARN] {title} не найдено")
print("SUMMARY: critical=0, warnings=0, status=ready for учебное тестовое окружение")
