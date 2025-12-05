"""
Модуль безопасной работы с файлами.
Защита от Path Traversal и других уязвимостей.
"""
import os
import shutil
import threading
from pathlib import Path
from typing import Optional, List


class SecureFileManager:
    """Менеджер файлов с защитой от Path Traversal и Race Conditions."""
    
    # Максимальные размеры файлов (в байтах)
    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB
    MAX_TEXT_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
    
    def __init__(self, base_directory: str):
        """
        Инициализация менеджера файлов.
        
        Args:
            base_directory: базовый каталог для работы с файлами
        """
        self.base_directory = Path(base_directory).resolve()
        self.base_directory.mkdir(parents=True, exist_ok=True)
        
        # Блокировки для предотвращения race conditions
        self._file_locks = {}
        self._locks_lock = threading.Lock()
    
    def _get_file_lock(self, file_path: Path) -> threading.Lock:
        """Получение блокировки для файла (защита от race conditions)."""
        with self._locks_lock:
            if file_path not in self._file_locks:
                self._file_locks[file_path] = threading.Lock()
            return self._file_locks[file_path]
    
    def _validate_path(self, file_path: str) -> Path:
        """
        Валидация пути для предотвращения Path Traversal.
        
        Args:
            file_path: относительный путь к файлу
            
        Returns:
            Полный безопасный путь
            
        Raises:
            ValueError: если путь выходит за пределы базового каталога
        """
        if not file_path:
            return self.base_directory
        
        # Нормализация пути
        normalized = os.path.normpath(file_path)
        
        # Удаление ведущих слэшей и точек для предотвращения Path Traversal
        # Удаляем все ведущие слэши и обратные слэши
        normalized = normalized.lstrip('/').lstrip('\\')
        # Удаляем ведущие точки (могут использоваться для обхода)
        while normalized.startswith('.'):
            normalized = normalized[1:].lstrip('/').lstrip('\\')
        
        # Проверка на наличие опасных последовательностей
        if '..' in normalized:
            # Разрешаем '..' только если они не ведут за пределы базового каталога
            # Но для безопасности лучше запретить их полностью
            raise ValueError(f"Путь содержит небезопасные символы '..': {file_path}")
        
        # Построение полного пути
        full_path = (self.base_directory / normalized).resolve()
        
        # Проверка, что путь находится внутри базового каталога
        try:
            full_path.relative_to(self.base_directory.resolve())
        except ValueError:
            raise ValueError(f"Попытка доступа к файлу вне разрешенного каталога: {file_path}")
        
        return full_path
    
    def _check_file_size(self, file_path: Path, max_size: int = None) -> bool:
        """
        Проверка размера файла.
        
        Args:
            file_path: путь к файлу
            max_size: максимальный размер (по умолчанию MAX_FILE_SIZE)
            
        Returns:
            True если размер допустим
            
        Raises:
            ValueError: если файл слишком большой
        """
        if max_size is None:
            max_size = self.MAX_FILE_SIZE
        
        if file_path.exists():
            size = file_path.stat().st_size
            if size > max_size:
                raise ValueError(f"Файл слишком большой: {size} байт (максимум: {max_size})")
        return True
    
    def read_file(self, file_path: str, max_size: int = None) -> bytes:
        """
        Безопасное чтение файла.
        
        Args:
            file_path: относительный путь к файлу
            max_size: максимальный размер файла
            
        Returns:
            Содержимое файла в виде байтов
        """
        safe_path = self._validate_path(file_path)
        
        # Блокировка для предотвращения race conditions
        lock = self._get_file_lock(safe_path)
        with lock:
            if not safe_path.exists():
                raise FileNotFoundError(f"Файл не найден: {file_path}")
            
            self._check_file_size(safe_path, max_size)
            
            with open(safe_path, 'rb') as f:
                return f.read()
    
    def read_text_file(self, file_path: str, encoding: str = 'utf-8') -> str:
        """
        Безопасное чтение текстового файла.
        
        Args:
            file_path: относительный путь к файлу
            encoding: кодировка файла
            
        Returns:
            Содержимое файла в виде строки
        """
        content = self.read_file(file_path, max_size=self.MAX_TEXT_FILE_SIZE)
        return content.decode(encoding)
    
    def write_file(self, file_path: str, content: bytes, max_size: int = None) -> bool:
        """
        Безопасная запись файла.
        
        Args:
            file_path: относительный путь к файлу
            content: содержимое файла
            max_size: максимальный размер файла
            
        Returns:
            True при успехе
        """
        if max_size is None:
            max_size = self.MAX_FILE_SIZE
        
        if len(content) > max_size:
            raise ValueError(f"Содержимое слишком большое: {len(content)} байт (максимум: {max_size})")
        
        safe_path = self._validate_path(file_path)
        
        # Блокировка для предотвращения race conditions
        lock = self._get_file_lock(safe_path)
        with lock:
            # Создание директорий если нужно
            safe_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Атомарная запись через временный файл
            temp_path = safe_path.with_suffix(safe_path.suffix + '.tmp')
            try:
                with open(temp_path, 'wb') as f:
                    f.write(content)
                # Атомарное переименование
                temp_path.replace(safe_path)
                return True
            except Exception as e:
                if temp_path.exists():
                    temp_path.unlink()
                raise e
    
    def write_text_file(self, file_path: str, content: str, encoding: str = 'utf-8') -> bool:
        """
        Безопасная запись текстового файла.
        
        Args:
            file_path: относительный путь к файлу
            content: содержимое файла
            encoding: кодировка файла
            
        Returns:
            True при успехе
        """
        content_bytes = content.encode(encoding)
        return self.write_file(file_path, content_bytes, max_size=self.MAX_TEXT_FILE_SIZE)
    
    def delete_file(self, file_path: str) -> bool:
        """
        Безопасное удаление файла.
        
        Args:
            file_path: относительный путь к файлу
            
        Returns:
            True при успехе
        """
        safe_path = self._validate_path(file_path)
        
        # Блокировка для предотвращения race conditions
        lock = self._get_file_lock(safe_path)
        with lock:
            if safe_path.exists() and safe_path.is_file():
                safe_path.unlink()
                return True
            return False
    
    def list_directory(self, dir_path: str = '') -> List[str]:
        """
        Безопасное получение списка файлов в директории.
        
        Args:
            dir_path: относительный путь к директории
            
        Returns:
            Список имен файлов и директорий
        """
        safe_path = self._validate_path(dir_path)
        
        if not safe_path.exists():
            raise FileNotFoundError(f"Директория не найдена: {dir_path}")
        
        if not safe_path.is_dir():
            raise ValueError(f"Путь не является директорией: {dir_path}")
        
        try:
            return [item.name for item in safe_path.iterdir()]
        except PermissionError:
            raise PermissionError(f"Нет доступа к директории: {dir_path}")
    
    def get_file_info(self, file_path: str) -> dict:
        """
        Получение информации о файле.
        
        Args:
            file_path: относительный путь к файлу
            
        Returns:
            Словарь с информацией о файле
        """
        safe_path = self._validate_path(file_path)
        
        if not safe_path.exists():
            raise FileNotFoundError(f"Файл не найден: {file_path}")
        
        stat = safe_path.stat()
        return {
            'name': safe_path.name,
            'size': stat.st_size,
            'created': stat.st_ctime,
            'modified': stat.st_mtime,
            'is_file': safe_path.is_file(),
            'is_dir': safe_path.is_dir()
        }
    
    def copy_file(self, source_path: str, dest_path: str) -> bool:
        """
        Безопасное копирование файла.
        
        Args:
            source_path: относительный путь к исходному файлу
            dest_path: относительный путь к целевому файлу
            
        Returns:
            True при успехе
        """
        source = self._validate_path(source_path)
        dest = self._validate_path(dest_path)
        
        # Блокировки для обоих файлов
        source_lock = self._get_file_lock(source)
        dest_lock = self._get_file_lock(dest)
        
        with source_lock, dest_lock:
            if not source.exists():
                raise FileNotFoundError(f"Исходный файл не найден: {source_path}")
            
            self._check_file_size(source)
            
            # Создание директорий если нужно
            dest.parent.mkdir(parents=True, exist_ok=True)
            
            # Безопасное копирование
            shutil.copy2(source, dest)
            return True
    
    def move_file(self, source_path: str, dest_path: str) -> bool:
        """
        Безопасное перемещение файла.
        
        Args:
            source_path: относительный путь к исходному файлу
            dest_path: относительный путь к целевому файлу
            
        Returns:
            True при успехе
        """
        source = self._validate_path(source_path)
        dest = self._validate_path(dest_path)
        
        # Блокировки для обоих файлов
        source_lock = self._get_file_lock(source)
        dest_lock = self._get_file_lock(dest)
        
        with source_lock, dest_lock:
            if not source.exists():
                raise FileNotFoundError(f"Исходный файл не найден: {source_path}")
            
            # Создание директорий если нужно
            dest.parent.mkdir(parents=True, exist_ok=True)
            
            # Атомарное перемещение
            source.replace(dest)
            return True

