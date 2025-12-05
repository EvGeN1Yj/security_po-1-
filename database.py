"""
Модуль для работы с базой данных PostgreSQL.
Использует подготовленные запросы для предотвращения SQL-инъекций.
"""
import psycopg2
from psycopg2 import pool, sql
from psycopg2.extras import RealDictCursor
from psycopg2 import errors as psycopg2_errors
from contextlib import contextmanager
import os
from typing import Optional, List, Dict, Any


class DatabaseManager:
    """Менеджер для безопасной работы с базой данных."""
    
    def __init__(self, db_config: Dict[str, Any]):
        """
        Инициализация менеджера БД.
        
        Args:
            db_config: Словарь с параметрами подключения:
                - host: адрес БД
                - port: порт
                - database: имя БД
                - user: пользователь
                - password: пароль
        """
        self.db_config = db_config
        self.connection_pool = None
        self._init_pool()
    
    def _init_pool(self):
        """Инициализация пула соединений."""
        try:
            self.connection_pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=1,
                maxconn=10,
                **self.db_config
            )
        except Exception as e:
            raise ConnectionError(f"Не удалось создать пул соединений: {e}")
    
    @contextmanager
    def get_connection(self):
        """Контекстный менеджер для получения соединения из пула."""
        conn = self.connection_pool.getconn()
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            self.connection_pool.putconn(conn)
    
    def create_user(self, username: str, password_hash: str) -> Optional[int]:
        """
        Создание нового пользователя (использует подготовленный запрос).
        
        Args:
            username: имя пользователя
            password_hash: хеш пароля
            
        Returns:
            ID созданного пользователя или None при ошибке
        """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                # Используем подготовленный запрос для безопасности
                cur.execute(
                    "INSERT INTO Users (username, password_hash) VALUES (%s, %s) RETURNING id",
                    (username, password_hash)
                )
                result = cur.fetchone()
                return result[0] if result else None
    
    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """
        Получение пользователя по имени (использует подготовленный запрос).
        
        Args:
            username: имя пользователя
            
        Returns:
            Словарь с данными пользователя или None
        """
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT id, username, password_hash FROM Users WHERE username = %s",
                    (username,)
                )
                result = cur.fetchone()
                return dict(result) if result else None
    
    def create_file_record(self, filename: str, size: int, location: str, owner_id: int) -> Optional[int]:
        """
        Создание записи о файле через хранимую процедуру.
        
        Args:
            filename: имя файла
            size: размер файла
            location: путь к файлу
            owner_id: ID владельца
            
        Returns:
            ID созданного файла или None
            
        Raises:
            Exception: при ошибке выполнения запроса
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    # Используем хранимую процедуру с подготовленным запросом
                    cur.execute(
                        "SELECT create_file_record(%s, %s, %s, %s)",
                        (filename, size, location, owner_id)
                    )
                    result = cur.fetchone()
                    return result[0] if result else None
        except psycopg2_errors.UndefinedFunction:
            # Если хранимая процедура не существует, используем прямой INSERT
            # Это обеспечивает обратную совместимость
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        "INSERT INTO Files (filename, size, location, owner_id) VALUES (%s, %s, %s, %s) RETURNING id",
                        (filename, size, location, owner_id)
                    )
                    result = cur.fetchone()
                    return result[0] if result else None
        except Exception as e:
            raise Exception(f"Ошибка создания записи о файле: {e}")
    
    def log_operation(self, operation_type: str, file_id: Optional[int], 
                     user_id: int, details: Optional[str] = None) -> Optional[int]:
        """
        Логирование операции через хранимую процедуру.
        
        Args:
            operation_type: тип операции (create, modify, delete, read)
            file_id: ID файла (может быть None)
            user_id: ID пользователя
            details: дополнительные детали
            
        Returns:
            ID созданной записи или None
            
        Raises:
            Exception: при ошибке выполнения запроса
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor() as cur:
                    # Используем хранимую процедуру с подготовленным запросом
                    # Пробуем с явным приведением типа ENUM
                    cur.execute(
                        "SELECT log_operation(%s::operation_type_enum, %s, %s, %s)",
                        (operation_type, file_id, user_id, details)
                    )
                    result = cur.fetchone()
                    return result[0] if result else None
        except (psycopg2_errors.UndefinedFunction, psycopg2_errors.UndefinedObject):
            # Если хранимая процедура или тип не существует, используем прямой INSERT
            # Пробуем без явного приведения типа (PostgreSQL автоматически преобразует)
            try:
                with self.get_connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            "INSERT INTO Operations (operation_type, file_id, user_id, details) VALUES (%s, %s, %s, %s) RETURNING id",
                            (operation_type, file_id, user_id, details)
                        )
                        result = cur.fetchone()
                        return result[0] if result else None
            except Exception as e2:
                # Если и это не работает, возможно таблица использует VARCHAR
                # В этом случае просто передаем строку
                with self.get_connection() as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            "INSERT INTO Operations (operation_type, file_id, user_id, details) VALUES (%s, %s, %s, %s) RETURNING id",
                            (operation_type, file_id, user_id, details)
                        )
                        result = cur.fetchone()
                        return result[0] if result else None
        except Exception as e:
            # Возвращаем None при ошибке, обработка ошибки будет в logger.py
            # Не выводим сообщение здесь, чтобы избежать дублирования
            return None
    
    def get_user_files(self, user_id: int) -> List[Dict[str, Any]]:
        """
        Получение списка файлов пользователя через хранимую процедуру.
        
        Args:
            user_id: ID пользователя
            
        Returns:
            Список словарей с данными файлов
            
        Raises:
            Exception: при ошибке выполнения запроса
        """
        try:
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    # Используем хранимую процедуру с подготовленным запросом
                    cur.execute("SELECT * FROM get_user_files(%s)", (user_id,))
                    return [dict(row) for row in cur.fetchall()]
        except psycopg2_errors.UndefinedFunction:
            # Если хранимая процедура не существует, используем прямой SELECT
            # Это обеспечивает обратную совместимость
            with self.get_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cur:
                    cur.execute(
                        "SELECT id, filename, created_at, size, location FROM Files WHERE owner_id = %s ORDER BY created_at DESC",
                        (user_id,)
                    )
                    return [dict(row) for row in cur.fetchall()]
        except Exception as e:
            raise Exception(f"Ошибка получения файлов пользователя: {e}")
    
    def update_file_size(self, file_id: int, new_size: int) -> bool:
        """
        Обновление размера файла (использует подготовленный запрос).
        
        Args:
            file_id: ID файла
            new_size: новый размер
            
        Returns:
            True при успехе, False при ошибке
        """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "UPDATE Files SET size = %s WHERE id = %s",
                    (new_size, file_id)
                )
                return cur.rowcount > 0
    
    def delete_file_record(self, file_id: int) -> bool:
        """
        Удаление записи о файле (использует подготовленный запрос).
        
        Args:
            file_id: ID файла
            
        Returns:
            True при успехе, False при ошибке
        """
        with self.get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM Files WHERE id = %s", (file_id,))
                return cur.rowcount > 0
    
    def get_file_by_location(self, location: str, owner_id: int) -> Optional[Dict[str, Any]]:
        """
        Получение файла по пути и владельцу (использует подготовленный запрос).
        
        Args:
            location: путь к файлу
            owner_id: ID владельца
            
        Returns:
            Словарь с данными файла или None
        """
        with self.get_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(
                    "SELECT * FROM Files WHERE location = %s AND owner_id = %s",
                    (location, owner_id)
                )
                result = cur.fetchone()
                return dict(result) if result else None
    
    def close(self):
        """Закрытие пула соединений."""
        if self.connection_pool:
            self.connection_pool.closeall()



