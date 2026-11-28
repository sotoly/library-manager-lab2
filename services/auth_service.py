from datetime import datetime
import bcrypt

from database.repositories import UserRepository
from models.entities import User
from services.exceptions import AuthError, ConflictError, ValidationError


class AuthService:
    def __init__(self, user_repo: UserRepository):
        self.user_repo = user_repo

    @staticmethod
    def _hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def _verify_password(password: str, password_hash: str) -> bool:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))

    def register(self, login: str, password: str, password_confirm: str) -> User:
        clean_login = login.strip()
        if len(clean_login) < 3 or len(clean_login) > 30:
            raise ValidationError("Логин должен содержать от 3 до 30 символов.")
        if " " in clean_login:
            raise ValidationError("Логин не должен содержать пробелы.")
        if len(password) < 6:
            raise ValidationError("Пароль должен содержать минимум 6 символов.")
        if password != password_confirm:
            raise ValidationError("Пароли не совпадают.")

        if self.user_repo.get_by_login(clean_login) is not None:
            raise ConflictError("Пользователь с таким логином уже существует.")

        pw_hash = self._hash_password(password)
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return self.user_repo.create(clean_login, pw_hash, created_at)

    def authenticate(self, login: str, password: str) -> User:
        clean_login = login.strip()
        if not clean_login or not password:
            raise ValidationError("Введите логин и пароль.")

        user = self.user_repo.get_by_login(clean_login)
        if user is None or not self._verify_password(password, user.password_hash):
            raise AuthError("Неверный логин или пароль.")
        return user