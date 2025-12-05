-- Создание таблицы Users
CREATE TABLE IF NOT EXISTS Users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Создание таблицы Files
CREATE TABLE IF NOT EXISTS Files (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    size BIGINT,
    location VARCHAR(255) NOT NULL,
    owner_id INT REFERENCES Users(id) ON DELETE CASCADE
);

-- Создание типа для operation_type
DO $$ BEGIN
    CREATE TYPE operation_type_enum AS ENUM ('create', 'modify', 'delete', 'read');
EXCEPTION
    WHEN duplicate_object THEN null;
END $$;

-- Создание таблицы Operations
CREATE TABLE IF NOT EXISTS Operations (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    operation_type operation_type_enum NOT NULL,
    file_id INT REFERENCES Files(id) ON DELETE SET NULL,
    user_id INT REFERENCES Users(id) ON DELETE CASCADE,
    details TEXT
);

-- Создание индексов для улучшения производительности
CREATE INDEX IF NOT EXISTS idx_files_owner ON Files(owner_id);
CREATE INDEX IF NOT EXISTS idx_operations_user ON Operations(user_id);
CREATE INDEX IF NOT EXISTS idx_operations_file ON Operations(file_id);
CREATE INDEX IF NOT EXISTS idx_operations_timestamp ON Operations(timestamp);

-- Хранимая процедура для создания файла
CREATE OR REPLACE FUNCTION create_file_record(
    p_filename VARCHAR(255),
    p_size BIGINT,
    p_location VARCHAR(255),
    p_owner_id INT
) RETURNS INT AS $$
DECLARE
    v_file_id INT;
BEGIN
    INSERT INTO Files (filename, size, location, owner_id)
    VALUES (p_filename, p_size, p_location, p_owner_id)
    RETURNING id INTO v_file_id;
    
    RETURN v_file_id;
END;
$$ LANGUAGE plpgsql;

-- Хранимая процедура для логирования операции
CREATE OR REPLACE FUNCTION log_operation(
    p_operation_type operation_type_enum,
    p_file_id INT,
    p_user_id INT,
    p_details TEXT DEFAULT NULL
) RETURNS INT AS $$
DECLARE
    v_operation_id INT;
BEGIN
    INSERT INTO Operations (operation_type, file_id, user_id, details)
    VALUES (p_operation_type, p_file_id, p_user_id, p_details)
    RETURNING id INTO v_operation_id;
    
    RETURN v_operation_id;
END;
$$ LANGUAGE plpgsql;

-- Хранимая процедура для получения файлов пользователя
CREATE OR REPLACE FUNCTION get_user_files(p_user_id INT)
RETURNS TABLE (
    file_id INT,
    filename VARCHAR(255),
    created_at TIMESTAMP,
    size BIGINT,
    location VARCHAR(255)
) AS $$
BEGIN
    RETURN QUERY
    SELECT f.id, f.filename, f.created_at, f.size, f.location
    FROM Files f
    WHERE f.owner_id = p_user_id
    ORDER BY f.created_at DESC;
END;
$$ LANGUAGE plpgsql;



