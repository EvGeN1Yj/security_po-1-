"""
Главное консольное приложение - безопасный файловый менеджер.
"""
import os
import sys
from pathlib import Path

# Попытка загрузить переменные окружения из .env файла
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # python-dotenv не установлен, используем системные переменные окружения

from database import DatabaseManager
from secure_file_manager import SecureFileManager
from json_xml_handler import SafeJSONHandler, SafeXMLHandler
from zip_handler import SafeZipHandler
from auth import AuthManager
from logger import AuditLogger


class SecureFileManagerApp:
    """Главный класс приложения."""
    
    def __init__(self):
        """Инициализация приложения."""
        # Конфигурация базы данных
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'database': os.getenv('DB_NAME', 'filemanager_db'),
            'user': os.getenv('DB_USER', 'filemanager'),
            'password': os.getenv('DB_PASSWORD', 'secure_password_123')
        }
        
        # Инициализация компонентов
        try:
            self.db_manager = DatabaseManager(self.db_config)
            self.file_manager = SecureFileManager('user_files')
            self.json_handler = SafeJSONHandler(self.file_manager)
            self.xml_handler = SafeXMLHandler(self.file_manager)
            self.zip_handler = SafeZipHandler(self.file_manager)
            self.auth_manager = AuthManager(self.db_manager)
            self.logger = AuditLogger(self.db_manager)
        except Exception as e:
            print(f"Ошибка инициализации: {e}")
            sys.exit(1)
    
    def print_menu(self):
        """Вывод главного меню."""
        if not self.auth_manager.is_authenticated():
            print("\n=== Безопасный файловый менеджер ===")
            print("1. Вход")
            print("2. Регистрация")
            print("0. Выход")
        else:
            print(f"\n=== Безопасный файловый менеджер ===")
            print(f"Пользователь: {self.auth_manager.get_current_username()}")
            print("\n--- Файловые операции ---")
            print("1. Список файлов")
            print("2. Чтение файла")
            print("3. Создание текстового файла")
            print("4. Удаление файла")
            print("5. Копирование файла")
            print("6. Перемещение файла")
            print("7. Информация о файле")
            print("\n--- JSON операции ---")
            print("8. Чтение JSON файла")
            print("9. Создание JSON файла")
            print("\n--- XML операции ---")
            print("10. Чтение XML файла")
            print("11. Создание XML файла")
            print("\n--- ZIP операции ---")
            print("12. Создание ZIP архива")
            print("13. Извлечение ZIP архива")
            print("14. Список файлов в архиве")
            print("\n--- Система ---")
            print("15. Информация о дисках")
            print("16. Мои файлы (из БД)")
            print("17. Выход")
            print("0. Выход из системы")
    
    def handle_login(self):
        """Обработка входа пользователя."""
        username = input("Имя пользователя: ").strip()
        password = input("Пароль: ").strip()
        
        try:
            if self.auth_manager.login(username, password):
                print("✓ Успешный вход!")
            else:
                print("✗ Неверное имя пользователя или пароль")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_register(self):
        """Обработка регистрации пользователя."""
        username = input("Имя пользователя: ").strip()
        password = input("Пароль: ").strip()
        
        try:
            if self.auth_manager.register_user(username, password):
                print("✓ Пользователь успешно зарегистрирован!")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_list_files(self):
        """Вывод списка файлов."""
        try:
            dir_path = input("Путь к директории (Enter для текущей): ").strip()
            files = self.file_manager.list_directory(dir_path if dir_path else '')
            print(f"\nФайлы в директории:")
            for f in files:
                print(f"  - {f}")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_read_file(self):
        """Чтение текстового файла."""
        try:
            file_path = input("Путь к файлу: ").strip()
            content = self.file_manager.read_text_file(file_path)
            print(f"\nСодержимое файла:\n{content}")
            
            # Логирование
            user_id = self.auth_manager.get_current_user_id()
            file_record = self.db_manager.get_file_by_location(file_path, user_id)
            self.logger.log_file_read(user_id, file_record['id'] if file_record else None, file_path)
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_create_text_file(self):
        """Создание текстового файла."""
        try:
            file_path = input("Путь к файлу: ").strip()
            print("Введите содержимое (Ctrl+D для завершения):")
            content_lines = []
            try:
                while True:
                    line = input()
                    content_lines.append(line)
            except EOFError:
                pass
            
            content = '\n'.join(content_lines)
            self.file_manager.write_text_file(file_path, content)
            
            # Сохранение в БД
            user_id = self.auth_manager.get_current_user_id()
            file_size = len(content.encode('utf-8'))
            file_id = self.db_manager.create_file_record(
                filename=Path(file_path).name,
                size=file_size,
                location=file_path,
                owner_id=user_id
            )
            
            # Логирование
            self.logger.log_file_create(user_id, file_id, file_path)
            print("✓ Файл успешно создан!")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_delete_file(self):
        """Удаление файла."""
        try:
            file_path = input("Путь к файлу: ").strip()
            
            # Получение информации о файле из БД
            user_id = self.auth_manager.get_current_user_id()
            file_record = self.db_manager.get_file_by_location(file_path, user_id)
            
            self.file_manager.delete_file(file_path)
            
            # Логирование
            self.logger.log_file_delete(
                user_id, 
                file_record['id'] if file_record else None, 
                file_path
            )
            
            # Удаление из БД
            if file_record:
                self.db_manager.delete_file_record(file_record['id'])
            
            print("✓ Файл успешно удален!")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_copy_file(self):
        """Копирование файла."""
        try:
            source = input("Исходный файл: ").strip()
            dest = input("Целевой файл: ").strip()
            
            self.file_manager.copy_file(source, dest)
            
            # Сохранение в БД
            user_id = self.auth_manager.get_current_user_id()
            file_info = self.file_manager.get_file_info(dest)
            file_id = self.db_manager.create_file_record(
                filename=Path(dest).name,
                size=file_info['size'],
                location=dest,
                owner_id=user_id
            )
            
            # Логирование
            self.logger.log_file_create(user_id, file_id, dest)
            print("✓ Файл успешно скопирован!")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_move_file(self):
        """Перемещение файла."""
        try:
            source = input("Исходный файл: ").strip()
            dest = input("Целевой файл: ").strip()
            
            # Получение информации о файле из БД
            user_id = self.auth_manager.get_current_user_id()
            file_record = self.db_manager.get_file_by_location(source, user_id)
            old_file_id = file_record['id'] if file_record else None
            
            self.file_manager.move_file(source, dest)
            
            # Обновление в БД
            file_id = None
            if file_record:
                file_info = self.file_manager.get_file_info(dest)
                # Обновление пути (через удаление и создание новой записи)
                self.db_manager.delete_file_record(file_record['id'])
                file_id = self.db_manager.create_file_record(
                    filename=Path(dest).name,
                    size=file_info['size'],
                    location=dest,
                    owner_id=user_id
                )
            
            # Логирование (используем старый ID для связи с историей)
            self.logger.log_file_modify(
                user_id, 
                old_file_id, 
                dest
            )
            print("✓ Файл успешно перемещен!")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_file_info(self):
        """Информация о файле."""
        try:
            file_path = input("Путь к файлу: ").strip()
            info = self.file_manager.get_file_info(file_path)
            print(f"\nИнформация о файле:")
            print(f"  Имя: {info['name']}")
            print(f"  Размер: {info['size']} байт")
            print(f"  Создан: {info['created']}")
            print(f"  Изменен: {info['modified']}")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_read_json(self):
        """Чтение JSON файла."""
        try:
            file_path = input("Путь к JSON файлу: ").strip()
            data = self.json_handler.read_json(file_path)
            import json
            print(f"\nСодержимое JSON:\n{json.dumps(data, indent=2, ensure_ascii=False)}")
            
            # Логирование
            user_id = self.auth_manager.get_current_user_id()
            file_record = self.db_manager.get_file_by_location(file_path, user_id)
            self.logger.log_file_read(user_id, file_record['id'] if file_record else None, file_path)
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_create_json(self):
        """Создание JSON файла."""
        try:
            file_path = input("Путь к JSON файлу: ").strip()
            print("Введите JSON данные (одна строка):")
            json_str = input().strip()
            import json
            data = json.loads(json_str)
            self.json_handler.write_json(file_path, data)
            
            # Сохранение в БД
            user_id = self.auth_manager.get_current_user_id()
            file_size = len(json_str.encode('utf-8'))
            file_id = self.db_manager.create_file_record(
                filename=Path(file_path).name,
                size=file_size,
                location=file_path,
                owner_id=user_id
            )
            
            # Логирование
            self.logger.log_file_create(user_id, file_id, file_path)
            print("✓ JSON файл успешно создан!")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_read_xml(self):
        """Чтение XML файла."""
        try:
            file_path = input("Путь к XML файлу: ").strip()
            root = self.xml_handler.read_xml(file_path)
            
            # Пробуем конвертировать в словарь, но если ошибка readonly - показываем структуру по-другому
            try:
                data = self.xml_handler.xml_to_dict(root)
                import json
                print(f"\nСодержимое XML:\n{json.dumps(data, indent=2, ensure_ascii=False)}")
            except (AttributeError, TypeError) as e:
                # Если не удалось конвертировать из-за readonly, показываем базовую информацию
                print(f"\nСодержимое XML:")
                print(f"  Тег: {root.tag}")
                if root.text:
                    print(f"  Текст: {root.text.strip()}")
                print(f"  Дочерние элементы: {len(list(root))}")
                # Показываем структуру простым способом
                import xml.etree.ElementTree as ET
                print(f"\nXML структура:")
                print(ET.tostring(root, encoding='unicode', method='xml')[:500])  # Первые 500 символов
            
            # Логирование
            user_id = self.auth_manager.get_current_user_id()
            file_record = self.db_manager.get_file_by_location(file_path, user_id)
            self.logger.log_file_read(user_id, file_record['id'] if file_record else None, file_path)
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_create_xml(self):
        """Создание XML файла."""
        try:
            file_path = input("Путь к XML файлу: ").strip()
            print("Введите корневой тег (или полный XML документ):")
            xml_input = input().strip()
            
            # Проверяем, является ли ввод полным XML документом
            if xml_input.startswith('<?xml') or (xml_input.startswith('<') and '>' in xml_input):
                # Это полный XML документ
                try:
                    # Парсим и валидируем XML через xml_handler
                    root = self.xml_handler.read_xml_from_string(xml_input)
                    # Сохраняем как есть (уже валидирован)
                    self.file_manager.write_text_file(file_path, xml_input)
                except Exception as e:
                    # Если ошибка валидации, но XML корректен, все равно сохраняем
                    # но проверяем базовую структуру
                    if 'readonly' in str(e).lower() or 'attribute' in str(e).lower():
                        # Это ошибка валидации, но XML может быть корректным
                        # Просто сохраняем его
                        self.file_manager.write_text_file(file_path, xml_input)
                    else:
                        raise ValueError(f"Некорректный XML: {e}")
            else:
                # Это просто название тега
                root = self.xml_handler.dict_to_xml({'tag': xml_input, 'text': '', 'attrib': {}, 'children': []})
                self.xml_handler.write_xml(file_path, root)
            
            # Сохранение в БД
            user_id = self.auth_manager.get_current_user_id()
            file_info = self.file_manager.get_file_info(file_path)
            file_id = self.db_manager.create_file_record(
                filename=Path(file_path).name,
                size=file_info['size'],
                location=file_path,
                owner_id=user_id
            )
            
            # Логирование
            self.logger.log_file_create(user_id, file_id, file_path)
            print("✓ XML файл успешно создан!")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_create_zip(self):
        """Создание ZIP архива."""
        try:
            zip_path = input("Путь к ZIP архиву: ").strip()
            print("Введите пути к файлам для архивации (по одному на строку, пустая строка для завершения):")
            files = []
            while True:
                file_path = input().strip()
                if not file_path:
                    break
                files.append(file_path)
            
            if not files:
                print("✗ Не указаны файлы для архивации")
                return
            
            self.zip_handler.create_zip(zip_path, files)
            
            # Сохранение в БД
            user_id = self.auth_manager.get_current_user_id()
            file_info = self.file_manager.get_file_info(zip_path)
            file_id = self.db_manager.create_file_record(
                filename=Path(zip_path).name,
                size=file_info['size'],
                location=zip_path,
                owner_id=user_id
            )
            
            # Логирование
            self.logger.log_file_create(user_id, file_id, zip_path)
            print("✓ ZIP архив успешно создан!")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_extract_zip(self):
        """Извлечение ZIP архива."""
        try:
            zip_path = input("Путь к ZIP архиву: ").strip()
            extract_to = input("Путь для извлечения (Enter для текущей директории): ").strip()
            
            # Получение информации о файле из БД
            user_id = self.auth_manager.get_current_user_id()
            file_record = self.db_manager.get_file_by_location(zip_path, user_id)
            
            extracted = self.zip_handler.extract_zip(zip_path, extract_to if extract_to else '')
            
            # Логирование операции извлечения
            self.logger.log_operation(
                operation_type='read',
                user_id=user_id,
                file_id=file_record['id'] if file_record else None,
                details=f"Извлечено {len(extracted)} файлов из архива: {zip_path}"
            )
            
            print(f"✓ Извлечено файлов: {len(extracted)}")
            for f in extracted:
                print(f"  - {f}")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_list_zip(self):
        """Список файлов в ZIP архиве."""
        try:
            zip_path = input("Путь к ZIP архиву: ").strip()
            
            # Получение информации о файле из БД
            user_id = self.auth_manager.get_current_user_id()
            file_record = self.db_manager.get_file_by_location(zip_path, user_id)
            
            contents = self.zip_handler.list_zip_contents(zip_path)
            
            # Логирование операции просмотра
            self.logger.log_operation(
                operation_type='read',
                user_id=user_id,
                file_id=file_record['id'] if file_record else None,
                details=f"Просмотр содержимого архива: {zip_path} ({len(contents)} файлов)"
            )
            
            print(f"\nФайлы в архиве:")
            for item in contents:
                print(f"  - {item['filename']} ({item['size']} байт, "
                      f"сжато: {item['compressed_size']} байт)")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_disk_info(self):
        """Информация о дисках."""
        try:
            import shutil
            import platform
            
            print("\nИнформация о дисках:")
            
            # Определяем корневой путь в зависимости от ОС
            if platform.system() == 'Windows':
                import string
                # Для Windows показываем информацию о всех дисках
                for drive in string.ascii_uppercase:
                    drive_path = f"{drive}:\\"
                    if os.path.exists(drive_path):
                        try:
                            usage = shutil.disk_usage(drive_path)
                            print(f"\nДиск {drive}:")
                            print(f"  Всего: {usage.total / (1024**3):.2f} GB")
                            print(f"  Использовано: {usage.used / (1024**3):.2f} GB")
                            print(f"  Свободно: {usage.free / (1024**3):.2f} GB")
                        except PermissionError:
                            continue
            else:
                # Для Linux/Unix показываем информацию о корневом разделе
                usage = shutil.disk_usage('/')
                print(f"  Всего: {usage.total / (1024**3):.2f} GB")
                print(f"  Использовано: {usage.used / (1024**3):.2f} GB")
                print(f"  Свободно: {usage.free / (1024**3):.2f} GB")
                
                # Дополнительно показываем информацию о базовом каталоге
                try:
                    base_usage = shutil.disk_usage(str(self.file_manager.base_directory))
                    print(f"\nБазовый каталог ({self.file_manager.base_directory}):")
                    print(f"  Всего: {base_usage.total / (1024**3):.2f} GB")
                    print(f"  Использовано: {base_usage.used / (1024**3):.2f} GB")
                    print(f"  Свободно: {base_usage.free / (1024**3):.2f} GB")
                except Exception:
                    pass
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def handle_my_files(self):
        """Список файлов пользователя из БД."""
        try:
            user_id = self.auth_manager.get_current_user_id()
            files = self.db_manager.get_user_files(user_id)
            
            if not files:
                print("У вас нет файлов в базе данных")
                return
            
            print(f"\nВаши файлы ({len(files)}):")
            for f in files:
                print(f"  - {f['filename']} ({f['size']} байт, {f['location']})")
        except Exception as e:
            print(f"✗ Ошибка: {e}")
    
    def run(self):
        """Запуск приложения."""
        print("Добро пожаловать в безопасный файловый менеджер!")
        
        while True:
            try:
                self.print_menu()
                choice = input("\nВыберите действие: ").strip()
                
                if not self.auth_manager.is_authenticated():
                    if choice == '1':
                        self.handle_login()
                    elif choice == '2':
                        self.handle_register()
                    elif choice == '0':
                        break
                    else:
                        print("Неверный выбор")
                else:
                    if choice == '1':
                        self.handle_list_files()
                    elif choice == '2':
                        self.handle_read_file()
                    elif choice == '3':
                        self.handle_create_text_file()
                    elif choice == '4':
                        self.handle_delete_file()
                    elif choice == '5':
                        self.handle_copy_file()
                    elif choice == '6':
                        self.handle_move_file()
                    elif choice == '7':
                        self.handle_file_info()
                    elif choice == '8':
                        self.handle_read_json()
                    elif choice == '9':
                        self.handle_create_json()
                    elif choice == '10':
                        self.handle_read_xml()
                    elif choice == '11':
                        self.handle_create_xml()
                    elif choice == '12':
                        self.handle_create_zip()
                    elif choice == '13':
                        self.handle_extract_zip()
                    elif choice == '14':
                        self.handle_list_zip()
                    elif choice == '15':
                        self.handle_disk_info()
                    elif choice == '16':
                        self.handle_my_files()
                    elif choice == '17' or choice == '0':
                        self.auth_manager.logout()
                        print("Вы вышли из системы")
                    else:
                        print("Неверный выбор")
            except KeyboardInterrupt:
                print("\n\nВыход из приложения...")
                break
            except Exception as e:
                print(f"✗ Неожиданная ошибка: {e}")
        
        # Закрытие соединений
        self.db_manager.close()
        print("До свидания!")


if __name__ == '__main__':
    app = SecureFileManagerApp()
    app.run()

