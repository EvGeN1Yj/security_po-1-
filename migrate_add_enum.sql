-- Миграция: добавление типа operation_type_enum
-- Выполните этот скрипт, если тип operation_type_enum не существует в базе данных

-- Создание типа для operation_type (если не существует)
DO $$ BEGIN
    CREATE TYPE operation_type_enum AS ENUM ('create', 'modify', 'delete', 'read');
    RAISE NOTICE 'Тип operation_type_enum успешно создан';
EXCEPTION
    WHEN duplicate_object THEN 
        RAISE NOTICE 'Тип operation_type_enum уже существует';
END $$;

-- Если таблица Operations уже существует с VARCHAR, нужно мигрировать данные
-- Сначала проверяем, какой тип используется
DO $$
DECLARE
    current_type TEXT;
BEGIN
    -- Получаем тип колонки operation_type
    SELECT data_type INTO current_type
    FROM information_schema.columns
    WHERE table_name = 'operations' 
      AND column_name = 'operation_type';
    
    -- Если тип VARCHAR, нужно мигрировать
    IF current_type = 'character varying' THEN
        RAISE NOTICE 'Обнаружен VARCHAR тип, требуется миграция данных';
        
        -- Создаем временную колонку с ENUM типом
        ALTER TABLE Operations ADD COLUMN operation_type_new operation_type_enum;
        
        -- Копируем данные с преобразованием
        UPDATE Operations 
        SET operation_type_new = operation_type::operation_type_enum
        WHERE operation_type IN ('create', 'modify', 'delete', 'read');
        
        -- Удаляем старую колонку
        ALTER TABLE Operations DROP COLUMN operation_type;
        
        -- Переименовываем новую колонку
        ALTER TABLE Operations RENAME COLUMN operation_type_new TO operation_type;
        
        -- Добавляем NOT NULL ограничение
        ALTER TABLE Operations ALTER COLUMN operation_type SET NOT NULL;
        
        RAISE NOTICE 'Миграция данных завершена';
    ELSE
        RAISE NOTICE 'Тип колонки уже правильный или таблица не существует';
    END IF;
END $$;

-- Обновляем хранимую процедуру log_operation для использования ENUM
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

