class AppError(Exception):
    """Базовая ошибка приложения, которую можно показывать пользователю."""


class ValidationError(AppError):
    """Ошибка проверки пользовательских данных."""


class AccessDeniedError(AppError):
    """Ошибка доступа к операции."""


class NotFoundError(AppError):
    """Объект не найден."""


class LockError(AppError):
    """Ошибка блокировки объекта при одновременном редактировании."""
