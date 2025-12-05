# Подготовка к демонстрации

## Перед показом преподавателю

### 1. Проверьте, что все работает

```bash
# Запустите базу данных
docker-compose up -d

# Подождите 10-15 секунд

# Запустите программу
python main.py
```

### 2. Подготовьте тестовые файлы (опционально)

Вы можете заранее создать несколько файлов в каталоге `user_files/` для быстрой демонстрации:

#### Создайте файл для демонстрации XXE:
```bash
cat > user_files/xxe_test.xml << 'EOF'
<?xml version="1.0"?>
<!DOCTYPE foo [
  <!ENTITY xxe SYSTEM "file:///etc/passwd">
]>
<foo>&xxe;</foo>
EOF
```

Этот файл будет использован для демонстрации защиты от XXE атак.

### 3. Подготовьте SQL запросы

Откройте файл `TEST_DATA.md` и скопируйте SQL запросы в буфер обмена для быстрого доступа.

### 4. Откройте руководство

Откройте файл `DEMO_GUIDE.md` или `QUICK_DEMO.md` для быстрого доступа к инструкциям.

## Структура файлов проекта

```
.
├── main.py                 # Главное приложение
├── database.py             # Работа с БД (prepared statements, хранимые процедуры)
├── secure_file_manager.py  # Безопасная работа с файлами (Path Traversal, Race Conditions)
├── json_xml_handler.py     # Безопасная обработка JSON/XML (Insecure Deserialization, XXE)
├── zip_handler.py          # Работа с ZIP (ZIP Bomb защита)
├── auth.py                 # Аутентификация (хеширование паролей)
├── logger.py               # Логирование операций
├── init.sql                # Схема БД (таблицы, хранимые процедуры, ENUM)
├── docker-compose.yml      # Конфигурация PostgreSQL
├── requirements.txt        # Зависимости Python
│
├── DEMO_GUIDE.md          # Полное руководство по демонстрации
├── QUICK_DEMO.md          # Быстрая шпаргалка
├── TEST_DATA.md           # Примеры тестовых данных
└── PREPARE_DEMO.md        # Этот файл
```


### Подключение к БД
```bash
docker exec -it secure_filemanager_db psql -U filemanager -d filemanager_db
```

### Просмотр структуры БД
```bash
docker exec -it secure_filemanager_db psql -U filemanager -d filemanager_db -c "\dt"
```

