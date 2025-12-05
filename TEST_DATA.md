# Тестовые данные для демонстрации

## Примеры JSON для ввода

### Простой JSON
```json
{"name": "Иван", "age": 30, "city": "Москва"}
```

### JSON с массивом
```json
{"name": "Иван", "age": 30, "hobbies": ["чтение", "программирование", "спорт"]}
```

### JSON с вложенными объектами
```json
{"person": {"name": "Иван", "address": {"city": "Москва", "street": "Ленина"}}, "age": 30}
```

## Примеры текстовых файлов

### Простой текст
```
Это тестовый файл
Вторая строка
Третья строка
```

### Многострочный текст
```
Заголовок документа

Параграф 1: Это первый параграф документа.
Он содержит несколько предложений.

Параграф 2: Это второй параграф.
Он также содержит информацию.

Заключение: Документ завершен.
```

## Примеры для демонстрации Path Traversal

### Опасные пути (должны быть заблокированы):
- `../../../etc/passwd`
- `../../../../etc/passwd`
- `/etc/passwd`
- `C:\Windows\System32\config\sam`
- `..\..\..\etc\passwd`

### Безопасные пути (должны работать):
- `test.txt`
- `folder/test.txt`
- `data/file.json`

## Примеры для демонстрации XXE атаки

### Создайте файл `user_files/xxe_test.xml` вручную:
```xml
<?xml version="1.0"?>
<!DOCTYPE foo [
  <!ENTITY xxe SYSTEM "file:///etc/passwd">
]>
<foo>&xxe;</foo>
```

При попытке прочитать этот файл должна быть ошибка.

## Примеры для демонстрации SQL Injection

### При создании файла попробуйте пути:
- `test'; DROP TABLE Files; --.txt`
- `test' OR '1'='1.txt`
- `test'; SELECT * FROM Users; --.txt`

Все эти пути должны быть обработаны как обычные имена файлов, SQL команды не выполнятся.

## Примеры для создания ZIP архива

### Файлы для архивации:
1. `test.txt` (текстовый файл)
2. `data.json` (JSON файл)
3. `data.xml` (XML файл)

При создании архива введите пути по одному на строку, затем пустую строку для завершения.

## Примеры для демонстрации ограничений

### Слишком большой файл
Попробуйте создать текстовый файл с содержимым более 10 МБ (например, скопируйте текст много раз).

### Слишком глубокий JSON
Попробуйте создать JSON с глубиной вложенности более 10 уровней (хотя это сложно ввести вручную).

## Полезные SQL запросы для демонстрации

### Просмотр всех пользователей
```sql
SELECT id, username, created_at FROM Users;
```

### Просмотр всех файлов
```sql
SELECT f.id, f.filename, f.size, f.location, u.username 
FROM Files f 
JOIN Users u ON f.owner_id = u.id
ORDER BY f.created_at DESC;
```

### Статистика операций
```sql
SELECT operation_type, COUNT(*) as count
FROM Operations
GROUP BY operation_type;
```

### Последние операции с деталями
```sql
SELECT 
    o.timestamp,
    o.operation_type,
    u.username,
    f.filename,
    o.details
FROM Operations o
LEFT JOIN Users u ON o.user_id = u.id
LEFT JOIN Files f ON o.file_id = f.id
ORDER BY o.timestamp DESC
LIMIT 20;
```

### Проверка хеширования паролей
```sql
SELECT id, username, password_hash FROM Users;
```
**Покажите:** Пароли хранятся в хешированном виде, не в открытом.

### Проверка хранимых процедур
```sql
-- Список всех функций
\df

-- Детали функции
\df+ create_file_record
\df+ log_operation
\df+ get_user_files
```

## Структура базы данных

### Просмотр структуры таблиц
```sql
-- Список таблиц
\dt

-- Структура таблицы
\d Users
\d Files
\d Operations
```

### Проверка индексов
```sql
-- Список индексов
\di

-- Детали индекса
\d idx_files_owner
\d idx_operations_user
```

