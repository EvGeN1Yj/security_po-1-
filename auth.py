"""
Модуль аутентификации и авторизации пользователей.
Использует безопасное хеширование паролей.
"""
import hashlib
import secrets
from typing import Optional, Tuple
from database import DatabaseManager


class AuthManager:
    """Менеджер аутентификации с хешированием паролей."""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Инициализация менеджера аутентификации.
        
        Args:
            db_manager: экземпляр DatabaseManager
        """
        self.db_manager = db_manager
        self.current_user_id: Optional[int] = None
        self.current_username: Optional[str] = None
    
    @staticmethod
    def _hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
        """
        Хеширование пароля с использованием соли.
        
        Args:
            password: пароль для хеширования
            salt: соль (если None, генерируется новая)
            
        Returns:
            Кортеж (хеш, соль)
        """
        if salt is None:
            salt = secrets.token_hex(16)
        
        # Используем PBKDF2 для безопасного хеширования
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000  # Количество итераций
        )
        
        # Сохраняем соль вместе с хешем
        full_hash = f"{salt}:{password_hash.hex()}"
        return full_hash, salt
    
    def register_user(self, username: str, password: str) -> bool:
        """
        Регистрация нового пользователя.
        
        Args:
            username: имя пользователя
            password: пароль
            
        Returns:
            True при успешной регистрации
        """
        # Валидация имени пользователя
        if not username or len(username) < 3:
            raise ValueError("Имя пользователя должно содержать минимум 3 символа")
        
        if not username.isalnum():
            raise ValueError("Имя пользователя должно содержать только буквы и цифры")
        
        # Валидация пароля
        if not password or len(password) < 6:
            raise ValueError("Пароль должен содержать минимум 6 символов")
        
        # Проверка существования пользователя
        existing_user = self.db_manager.get_user_by_username(username)
        if existing_user:
            raise ValueError("Пользователь с таким именем уже существует")
        
        # Хеширование пароля
        password_hash, _ = self._hash_password(password)
        
        # Создание пользователя в БД
        user_id = self.db_manager.create_user(username, password_hash)
        
        if user_id:
            return True
        else:
            raise ValueError("Ошибка создания пользователя")
    
    def login(self, username: str, password: str) -> bool:
        """
        Вход пользователя в систему.
        
        Args:
            username: имя пользователя
            password: пароль
            
        Returns:
            True при успешном входе
        """
        # Получение пользователя из БД
        user = self.db_manager.get_user_by_username(username)
        
        if not user:
            return False
        
        # Извлечение соли и хеша
        stored_hash = user['password_hash']
        if ':' not in stored_hash:
            # Старый формат без соли (для обратной совместимости)
            return False
        
        salt, hash_hex = stored_hash.split(':', 1)
        
        # Вычисление хеша введенного пароля
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000
        )
        
        # Сравнение хешей (константное время)
        if secrets.compare_digest(hash_hex, password_hash.hex()):
            self.current_user_id = user['id']
            self.current_username = user['username']
            return True
        
        return False
    
    def logout(self):
        """Выход пользователя из системы."""
        self.current_user_id = None
        self.current_username = None
    
    def is_authenticated(self) -> bool:
        """
        Проверка аутентификации пользователя.
        
        Returns:
            True если пользователь аутентифицирован
        """
        return self.current_user_id is not None
    
    def get_current_user_id(self) -> Optional[int]:
        """
        Получение ID текущего пользователя.
        
        Returns:
            ID пользователя или None
        """
        return self.current_user_id
    
    def get_current_username(self) -> Optional[str]:
        """
        Получение имени текущего пользователя.
        
        Returns:
            Имя пользователя или None
        """
        return self.current_username

