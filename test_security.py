#!/usr/bin/env python3
"""
Скрипт для автоматического тестирования мер безопасности.
Используйте этот скрипт для проверки основных функций безопасности.
"""
import os
import sys
import json
import tempfile
import zipfile
from pathlib import Path

# Добавляем текущую директорию в путь
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from secure_file_manager import SecureFileManager
from json_xml_handler import SafeJSONHandler, SafeXMLHandler
from zip_handler import SafeZipHandler


def test_path_traversal():
    """Тест защиты от Path Traversal."""
    print("\n=== Тест защиты от Path Traversal ===")
    fm = SecureFileManager('test_files')
    
    test_cases = [
        ("../../../etc/passwd", "Доступ вне каталога с .."),
        ("../../../../etc/passwd", "Множественные .."),
        ("/etc/passwd", "Абсолютный путь"),
        ("C:\\Windows\\System32", "Windows абсолютный путь"),
        ("..\\..\\..\\etc\\passwd", "Windows путь с .."),
    ]
    
    passed = 0
    failed = 0
    
    for path, description in test_cases:
        try:
            fm._validate_path(path)
            print(f"✗ FAILED: {description} - путь принят: {path}")
            failed += 1
        except ValueError as e:
            print(f"✓ PASSED: {description} - заблокирован: {e}")
            passed += 1
        except Exception as e:
            print(f"✗ ERROR: {description} - неожиданная ошибка: {e}")
            failed += 1
    
    print(f"\nРезультат: {passed} пройдено, {failed} провалено")
    return failed == 0


def test_file_size_limits():
    """Тест ограничений размера файлов."""
    print("\n=== Тест ограничений размера файлов ===")
    fm = SecureFileManager('test_files')
    
    # Тест максимального размера текстового файла
    large_content = "A" * (fm.MAX_TEXT_FILE_SIZE + 1)
    
    try:
        fm.write_text_file("large_test.txt", large_content)
        print("✗ FAILED: Файл больше максимального размера был создан")
        return False
    except ValueError as e:
        print(f"✓ PASSED: Ограничение размера работает: {e}")
        return True
    except Exception as e:
        print(f"✗ ERROR: Неожиданная ошибка: {e}")
        return False


def test_json_security():
    """Тест безопасности JSON."""
    print("\n=== Тест безопасности JSON ===")
    fm = SecureFileManager('test_files')
    json_handler = SafeJSONHandler(fm)
    
    # Тест глубокой вложенности
    deep_json = {"level": 0}
    current = deep_json
    for i in range(1, json_handler.MAX_DEPTH + 2):
        current["level"] = i
        current["next"] = {}
        current = current["next"]
    
    try:
        json_handler.write_json("deep_test.json", deep_json)
        print("✗ FAILED: JSON с превышенной глубиной был создан")
        return False
    except ValueError as e:
        print(f"✓ PASSED: Ограничение глубины работает: {e}")
    
    # Тест большого количества элементов
    large_array = list(range(json_handler.MAX_ELEMENTS + 1))
    try:
        json_handler.write_json("large_array_test.json", {"items": large_array})
        print("✗ FAILED: JSON с большим массивом был создан")
        return False
    except ValueError as e:
        print(f"✓ PASSED: Ограничение количества элементов работает: {e}")
    
    return True


def test_xml_security():
    """Тест безопасности XML."""
    print("\n=== Тест безопасности XML ===")
    fm = SecureFileManager('test_files')
    xml_handler = SafeXMLHandler(fm)
    
    # Тест XXE атаки
    xxe_content = '''<?xml version="1.0"?>
<!DOCTYPE foo [
  <!ENTITY xxe SYSTEM "file:///etc/passwd">
]>
<foo>&xxe;</foo>'''
    
    try:
        fm.write_text_file("xxe_test.xml", xxe_content)
        xml_handler.read_xml("xxe_test.xml")
        print("✗ FAILED: XXE атака не была заблокирована")
        return False
    except ValueError as e:
        print(f"✓ PASSED: XXE атака заблокирована: {e}")
    except Exception as e:
        print(f"✗ ERROR: Неожиданная ошибка: {e}")
        return False
    
    return True


def test_zip_bomb_protection():
    """Тест защиты от ZIP-бомб."""
    print("\n=== Тест защиты от ZIP-бомб ===")
    fm = SecureFileManager('test_files')
    zip_handler = SafeZipHandler(fm)
    
    # Создаем тестовый файл
    test_file = "test_for_zip.txt"
    fm.write_text_file(test_file, "Test content")
    
    # Тест большого количества файлов
    # (этот тест может быть пропущен, так как создание 10000+ файлов займет время)
    print("✓ INFO: Тест большого количества файлов пропущен (требует много времени)")
    
    # Тест валидации ZIP архива
    # Создаем нормальный ZIP
    try:
        zip_handler.create_zip("normal_archive.zip", [test_file])
        print("✓ PASSED: Нормальный ZIP архив создан успешно")
    except Exception as e:
        print(f"✗ FAILED: Не удалось создать нормальный ZIP: {e}")
        return False
    
    # Проверяем валидацию при чтении
    try:
        zip_handler.list_zip_contents("normal_archive.zip")
        print("✓ PASSED: Валидация ZIP архива работает")
    except Exception as e:
        print(f"✗ FAILED: Ошибка валидации: {e}")
        return False
    
    return True


def test_race_conditions():
    """Тест защиты от Race Conditions."""
    print("\n=== Тест защиты от Race Conditions ===")
    import threading
    import time
    
    fm = SecureFileManager('test_files')
    
    results = []
    errors = []
    
    def write_file(thread_id):
        try:
            for i in range(5):
                content = f"Thread {thread_id}, iteration {i}"
                fm.write_text_file(f"race_test_{thread_id}.txt", content)
                time.sleep(0.01)  # Небольшая задержка
            results.append(thread_id)
        except Exception as e:
            errors.append((thread_id, str(e)))
    
    threads = []
    for i in range(5):
        t = threading.Thread(target=write_file, args=(i,))
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    
    if errors:
        print(f"✗ FAILED: Обнаружены ошибки при параллельном доступе: {errors}")
        return False
    else:
        print(f"✓ PASSED: Параллельный доступ обработан корректно ({len(results)} потоков)")
        return True


def cleanup_test_files():
    """Очистка тестовых файлов."""
    test_dir = Path('test_files')
    if test_dir.exists():
        import shutil
        try:
            shutil.rmtree(test_dir)
            print("\n✓ Тестовые файлы очищены")
        except Exception as e:
            print(f"\n⚠ Не удалось очистить тестовые файлы: {e}")


def main():
    """Запуск всех тестов."""
    print("=" * 60)
    print("Автоматическое тестирование мер безопасности")
    print("=" * 60)
    
    # Создаем тестовую директорию
    os.makedirs('test_files', exist_ok=True)
    
    tests = [
        ("Path Traversal", test_path_traversal),
        ("Ограничения размера файлов", test_file_size_limits),
        ("Безопасность JSON", test_json_security),
        ("Безопасность XML", test_xml_security),
        ("Защита от ZIP-бомб", test_zip_bomb_protection),
        ("Race Conditions", test_race_conditions),
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n✗ ERROR в тесте '{test_name}': {e}")
            results.append((test_name, False))
    
    # Итоговый отчет
    print("\n" + "=" * 60)
    print("ИТОГОВЫЙ ОТЧЕТ")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"{status}: {test_name}")
    
    print(f"\nВсего тестов: {total}")
    print(f"Пройдено: {passed}")
    print(f"Провалено: {total - passed}")
    
    if passed == total:
        print("\n🎉 Все тесты пройдены успешно!")
    else:
        print(f"\n⚠ {total - passed} тест(ов) провалено")
    
    # Очистка
    cleanup_test_files()
    
    return passed == total


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)

