"""
Модуль безопасной работы с ZIP архивами.
Защита от ZIP Bomb атак.
"""
import zipfile
import io
from typing import List, Optional
from secure_file_manager import SecureFileManager


class SafeZipHandler:
    """Обработчик ZIP архивов с защитой от ZIP Bomb."""
    
    # Максимальный размер распакованных данных (в байтах)
    MAX_EXTRACT_SIZE = 500 * 1024 * 1024  # 500 MB
    
    # Максимальный коэффициент сжатия (отношение размера к распакованному)
    MAX_COMPRESSION_RATIO = 100
    
    # Максимальное количество файлов в архиве
    MAX_FILES_IN_ARCHIVE = 10000
    
    def __init__(self, file_manager: SecureFileManager):
        """
        Инициализация обработчика ZIP.
        
        Args:
            file_manager: экземпляр SecureFileManager
        """
        self.file_manager = file_manager
    
    def _validate_zip(self, zip_file: zipfile.ZipFile) -> None:
        """
        Валидация ZIP архива для предотвращения ZIP Bomb атак.
        
        Args:
            zip_file: открытый ZIP файл
            
        Raises:
            ValueError: если архив потенциально опасен
        """
        total_size = 0
        file_count = 0
        
        for info in zip_file.infolist():
            file_count += 1
            
            if file_count > self.MAX_FILES_IN_ARCHIVE:
                raise ValueError(
                    f"Слишком много файлов в архиве: {file_count} "
                    f"(максимум: {self.MAX_FILES_IN_ARCHIVE})"
                )
            
            # Проверка коэффициента сжатия
            if info.compress_size > 0:
                ratio = info.file_size / info.compress_size
                if ratio > self.MAX_COMPRESSION_RATIO:
                    raise ValueError(
                        f"Подозрительно высокий коэффициент сжатия для файла {info.filename}: {ratio:.2f} "
                        f"(максимум: {self.MAX_COMPRESSION_RATIO})"
                    )
            
            # Проверка размера файла
            if info.file_size < 0:
                raise ValueError(f"Некорректный размер файла: {info.filename}")
            
            total_size += info.file_size
            
            if total_size > self.MAX_EXTRACT_SIZE:
                raise ValueError(
                    f"Суммарный размер распакованных файлов слишком большой: {total_size} байт "
                    f"(максимум: {self.MAX_EXTRACT_SIZE})"
                )
    
    def create_zip(self, zip_path: str, files_to_archive: List[str], 
                   base_dir: str = '') -> bool:
        """
        Создание ZIP архива из списка файлов.
        
        Args:
            zip_path: относительный путь к создаваемому архиву
            files_to_archive: список относительных путей к файлам для архивации
            base_dir: базовый каталог для файлов (опционально)
            
        Returns:
            True при успехе
        """
        safe_zip_path = self.file_manager._validate_path(zip_path)
        
        # Создание архива в памяти для проверки размера
        zip_buffer = io.BytesIO()
        
        try:
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                total_size = 0
                
                for file_path in files_to_archive:
                    safe_file_path = self.file_manager._validate_path(file_path)
                    
                    if not safe_file_path.exists():
                        raise FileNotFoundError(f"Файл не найден: {file_path}")
                    
                    if not safe_file_path.is_file():
                        continue
                    
                    # Проверка размера перед добавлением
                    file_size = safe_file_path.stat().st_size
                    total_size += file_size
                    
                    if total_size > self.MAX_EXTRACT_SIZE:
                        raise ValueError(
                            f"Суммарный размер файлов слишком большой: {total_size} байт "
                            f"(максимум: {self.MAX_EXTRACT_SIZE})"
                        )
                    
                    # Добавление файла в архив
                    arcname = safe_file_path.name if not base_dir else str(safe_file_path.relative_to(
                        self.file_manager._validate_path(base_dir)
                    ))
                    zip_file.write(safe_file_path, arcname)
            
            # Валидация созданного архива
            zip_buffer.seek(0)
            with zipfile.ZipFile(zip_buffer, 'r') as zip_file:
                self._validate_zip(zip_file)
            
            # Сохранение архива
            zip_buffer.seek(0)
            return self.file_manager.write_file(zip_path, zip_buffer.getvalue())
            
        except Exception as e:
            raise ValueError(f"Ошибка создания архива: {e}")
    
    def extract_zip(self, zip_path: str, extract_to: str = '') -> List[str]:
        """
        Безопасное извлечение ZIP архива.
        
        Args:
            zip_path: относительный путь к архиву
            extract_to: относительный путь к каталогу для извлечения
            
        Returns:
            Список путей к извлеченным файлам
        """
        # Чтение архива
        zip_content = self.file_manager.read_file(zip_path)
        
        # Валидация архива перед извлечением
        zip_buffer = io.BytesIO(zip_content)
        with zipfile.ZipFile(zip_buffer, 'r') as zip_file:
            self._validate_zip(zip_file)
            
            # Извлечение файлов
            extracted_files = []
            safe_extract_path = self.file_manager._validate_path(extract_to) if extract_to else \
                self.file_manager.base_directory
            
            zip_buffer.seek(0)
            with zipfile.ZipFile(zip_buffer, 'r') as zip_file:
                for info in zip_file.infolist():
                    # Проверка на Path Traversal в именах файлов
                    if '..' in info.filename or info.filename.startswith('/'):
                        raise ValueError(f"Небезопасное имя файла в архиве: {info.filename}")
                    
                    # Путь для извлечения
                    extract_file_path = safe_extract_path / info.filename
                    
                    # Дополнительная проверка пути
                    try:
                        extract_file_path.resolve().relative_to(safe_extract_path.resolve())
                    except ValueError:
                        raise ValueError(f"Попытка извлечения файла вне разрешенного каталога: {info.filename}")
                    
                    # Извлечение файла
                    zip_file.extract(info, safe_extract_path)
                    extracted_files.append(str(extract_file_path.relative_to(
                        self.file_manager.base_directory
                    )))
            
            return extracted_files
    
    def list_zip_contents(self, zip_path: str) -> List[dict]:
        """
        Получение списка файлов в архиве.
        
        Args:
            zip_path: относительный путь к архиву
            
        Returns:
            Список словарей с информацией о файлах
        """
        zip_content = self.file_manager.read_file(zip_path)
        zip_buffer = io.BytesIO(zip_content)
        
        with zipfile.ZipFile(zip_buffer, 'r') as zip_file:
            self._validate_zip(zip_file)
            
            contents = []
            for info in zip_file.infolist():
                contents.append({
                    'filename': info.filename,
                    'size': info.file_size,
                    'compressed_size': info.compress_size,
                    'compression_ratio': info.file_size / info.compress_size if info.compress_size > 0 else 0
                })
            
            return contents



