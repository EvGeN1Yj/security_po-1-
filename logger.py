"""
Модуль логирования действий пользователей в базу данных.
"""
from typing import Optional
from database import DatabaseManager


class AuditLogger:
    """Логгер для записи действий пользователей в БД."""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Инициализация логгера.
        
        Args:
            db_manager: экземпляр DatabaseManager
        """
        self.db_manager = db_manager
    
    def log_operation(self, operation_type: str, user_id: int, 
                     file_id: Optional[int] = None, details: Optional[str] = None):
        """
        Логирование операции пользователя.
        
        Args:
            operation_type: тип операции (create, modify, delete, read)
            user_id: ID пользователя
            file_id: ID файла (опционально)
            details: дополнительные детали операции
        """
        try:
            self.db_manager.log_operation(
                operation_type=operation_type,
                file_id=file_id,
                user_id=user_id,
                details=details
            )
        except Exception as e:
            # Логирование не должно прерывать основную работу
            print(f"Ошибка логирования операции: {e}")
    
    def log_file_create(self, user_id: int, file_id: int, filename: str):
        """Логирование создания файла."""
        self.log_operation(
            operation_type='create',
            user_id=user_id,
            file_id=file_id,
            details=f"Создан файл: {filename}"
        )
    
    def log_file_read(self, user_id: int, file_id: Optional[int], filename: str):
        """Логирование чтения файла."""
        self.log_operation(
            operation_type='read',
            user_id=user_id,
            file_id=file_id,
            details=f"Прочитан файл: {filename}"
        )
    
    def log_file_modify(self, user_id: int, file_id: int, filename: str):
        """Логирование изменения файла."""
        self.log_operation(
            operation_type='modify',
            user_id=user_id,
            file_id=file_id,
            details=f"Изменен файл: {filename}"
        )
    
    def log_file_delete(self, user_id: int, file_id: Optional[int], filename: str):
        """Логирование удаления файла."""
        self.log_operation(
            operation_type='delete',
            user_id=user_id,
            file_id=file_id,
            details=f"Удален файл: {filename}"
        )



