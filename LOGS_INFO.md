# Где хранятся логи

## Место хранения логов

**Логи записываются в базу данных PostgreSQL в таблицу `Operations`.**

Все действия пользователей (создание, чтение, изменение, удаление файлов) автоматически логируются в эту таблицу.

## Структура таблицы Operations

Таблица `Operations` содержит следующие поля:

- `id` - уникальный идентификатор записи
- `timestamp` - время выполнения операции (автоматически)
- `operation_type` - тип операции: `create`, `modify`, `delete`, `read`
- `file_id` - ID файла (может быть NULL)
- `user_id` - ID пользователя, выполнившего операцию
- `details` - дополнительные детали операции (текстовое описание)

## Как просмотреть логи

### Способ 1: Через psql (командная строка)

1. Подключитесь к базе данных:
```bash
docker exec -it secure_filemanager_db psql -U filemanager -d filemanager_db
```

2. Выполните запрос для просмотра логов:
```sql
SELECT * FROM Operations ORDER BY timestamp DESC;
```

### Способ 2: Просмотр с информацией о пользователях и файлах

```sql
SELECT 
    o.id,
    o.timestamp,
    o.operation_type,
    u.username,
    f.filename,
    o.details
FROM Operations o
LEFT JOIN Users u ON o.user_id = u.id
LEFT JOIN Files f ON o.file_id = f.id
ORDER BY o.timestamp DESC;
```

### Способ 3: Последние 10 операций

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
LIMIT 10;
```

### Способ 4: Статистика по типам операций

```sql
SELECT 
    operation_type, 
    COUNT(*) as count
FROM Operations
GROUP BY operation_type
ORDER BY count DESC;
```

### Способ 5: Логи конкретного пользователя

```sql
SELECT 
    o.timestamp,
    o.operation_type,
    f.filename,
    o.details
FROM Operations o
LEFT JOIN Files f ON o.file_id = f.id
WHERE o.user_id = 1  -- замените 1 на ID пользователя
ORDER BY o.timestamp DESC;
```

### Способ 6: Логи за последний час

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
WHERE o.timestamp > NOW() - INTERVAL '1 hour'
ORDER BY o.timestamp DESC;
```

## Примеры запросов

### Просмотр всех операций с файлом

```sql
SELECT 
    o.timestamp,
    o.operation_type,
    u.username,
    o.details
FROM Operations o
JOIN Users u ON o.user_id = u.id
WHERE o.file_id = 1  -- замените 1 на ID файла
ORDER BY o.timestamp DESC;
```

### Кто и когда удалял файлы

```sql
SELECT 
    o.timestamp,
    u.username,
    f.filename,
    o.details
FROM Operations o
JOIN Users u ON o.user_id = u.id
LEFT JOIN Files f ON o.file_id = f.id
WHERE o.operation_type = 'delete'
ORDER BY o.timestamp DESC;
```

### Активность пользователей

```sql
SELECT 
    u.username,
    COUNT(o.id) as operations_count,
    MAX(o.timestamp) as last_activity
FROM Users u
LEFT JOIN Operations o ON u.id = o.user_id
GROUP BY u.id, u.username
ORDER BY operations_count DESC;
```

## Экспорт логов в файл

### Экспорт в CSV

```bash
docker exec -it secure_filemanager_db psql -U filemanager -d filemanager_db -c "
COPY (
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
) TO STDOUT WITH CSV HEADER
" > logs_export.csv
```

### Экспорт в текстовый файл

```bash
docker exec -it secure_filemanager_db psql -U filemanager -d filemanager_db -c "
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
" > logs_export.txt
```

## Важные замечания

1. **Логи хранятся в базе данных**, а не в файлах на диске
2. **Логи не удаляются автоматически** - они накапливаются
3. **Для очистки старых логов** можно выполнить:
   ```sql
   DELETE FROM Operations WHERE timestamp < NOW() - INTERVAL '30 days';
   ```

4. **Логи связаны с пользователями и файлами** через внешние ключи:
   - При удалении пользователя удаляются его логи (ON DELETE CASCADE)
   - При удалении файла логи остаются, но file_id становится NULL (ON DELETE SET NULL)

## Где находится база данных

База данных PostgreSQL запущена в Docker контейнере:
- **Контейнер:** `secure_filemanager_db`
- **База данных:** `filemanager_db`
- **Пользователь:** `filemanager`
- **Пароль:** `secure_password_123` (по умолчанию)

Данные базы данных хранятся в Docker volume `postgres_data`.

## Резервное копирование логов

Для создания резервной копии таблицы Operations:

```bash
docker exec -it secure_filemanager_db pg_dump -U filemanager -d filemanager_db -t Operations > operations_backup.sql
```

Для восстановления:

```bash
docker exec -i secure_filemanager_db psql -U filemanager -d filemanager_db < operations_backup.sql
```

