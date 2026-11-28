class AppError(Exception):
    """Базовое исключение бизнес-логики приложения."""


class ValidationError(AppError):
    """Ошибка проверки пользовательских данных."""


class AuthError(AppError):
    """Ошибка регистрации или авторизации."""


class NotFoundError(AppError):
    """Запрошенная сущность не найдена."""


class ConflictError(AppError):
    """Конфликт уникальности данных."""