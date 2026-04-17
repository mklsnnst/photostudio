CREATE TABLE Clients (
    client_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(15),
    email VARCHAR(100)
);

CREATE TABLE Services (
    service_id SERIAL PRIMARY KEY,
    service_name VARCHAR(100) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2)
);

CREATE TABLE Appointments (
    appointment_id SERIAL PRIMARY KEY,
    client_id INT REFERENCES Clients(client_id) ON DELETE CASCADE,
    service_id INT REFERENCES Services(service_id) ON DELETE SET NULL,
    date DATE NOT NULL,
    time TIME NOT NULL,
    status VARCHAR(20) DEFAULT 'Запланировано' 
        CHECK (status IN ('Запланировано', 'Завершено', 'Отменено'))
);

CREATE TABLE Schedule (
    schedule_id SERIAL PRIMARY KEY,
    date DATE NOT NULL,
    time TIME NOT NULL,
    is_available BOOLEAN DEFAULT TRUE,
    appointment_id INT REFERENCES Appointments(appointment_id) ON DELETE SET NULL
);

CREATE TABLE Statistics (
    stat_id SERIAL PRIMARY KEY,
    service_id INT REFERENCES Services(service_id) ON DELETE CASCADE,
    appointment_count INT DEFAULT 0
);
CREATE TABLE arhiv (
    archive_id SERIAL PRIMARY KEY,
    table_name VARCHAR(50) NOT NULL,        
    operation_type VARCHAR(10) NOT NULL,      
    old_data JSONB,                          
    new_data JSONB,                         
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
    changed_by VARCHAR(50)                   
);
INSERT INTO Clients (full_name, phone, email) VALUES
('Иванов Иван', '+79161234567', 'ivanov@example.com'),
('Петрова Анна', '+79031234568', 'petrova@example.com'),
('Сидоров Михаил', '+79211234569', 'sidorov@example.com'),
('Кузнецова Елена', '+79051234570', 'kuznetsova@example.com'),
('Смирнов Дмитрий', '+79111234571', 'smirnov@example.com');
INSERT INTO Services (service_name, description, price) VALUES
('Индивидуальная фотосессия', 'Фотосессия в студии с одним клиентом', 5000.00),
('Семейная фотосессия', 'Фотосессия для семьи до 5 человек', 8000.00),
('Love Story', 'Романтическая съемка для пар', 6000.00),
('Детская фотосессия', 'Съемка детей с реквизитом', 4500.00),
('Бизнес-портрет', 'Профессиональный портрет для резюме', 3000.00);
INSERT INTO Appointments (client_id, service_id, date, time, status) VALUES
(1, 1, '2024-06-15', '10:00:00', 'Запланировано'),
(2, 2, '2024-06-15', '14:00:00', 'Запланировано'),
(3, 3, '2024-06-16', '11:30:00', 'Запланировано'),
(4, 4, '2024-06-16', '16:00:00', 'Отменено'),
(5, 5, '2024-06-17', '09:00:00', 'Запланировано'),
(1, 2, '2024-06-18', '13:00:00', 'Запланировано'),
(3, 1, '2024-06-18', '17:00:00', 'Запланировано');
INSERT INTO Schedule (date, time, is_available, appointment_id) VALUES
-- Занятые слоты (is_available = FALSE)
('2024-06-15', '10:00:00', FALSE, 1),
('2024-06-15', '14:00:00', FALSE, 2),
('2024-06-16', '11:30:00', FALSE, 3),
-- Свободные слоты (is_available = TRUE)
('2024-06-17', '09:00:00', TRUE, NULL),
('2024-06-17', '12:00:00', TRUE, NULL),
('2024-06-18', '13:00:00', FALSE, 6);
-- Автоматический подсчет записей по услугам (можно через триггер или вручную)
INSERT INTO Statistics (service_id, appointment_count) VALUES
(1, (SELECT COUNT(*) FROM Appointments WHERE service_id = 1)),
(2, (SELECT COUNT(*) FROM Appointments WHERE service_id = 2)),
(3, (SELECT COUNT(*) FROM Appointments WHERE service_id = 3)),
(4, (SELECT COUNT(*) FROM Appointments WHERE service_id = 4)),
(5, (SELECT COUNT(*) FROM Appointments WHERE service_id = 5));
SELECT * FROM Clients;
SELECT * FROM Services;
SELECT * FROM Appointments;
SELECT * FROM Schedule;
SELECT * FROM Statistics;
--триггеры
--обновление статистики
CREATE OR REPLACE FUNCTION update_statistics()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE Statistics 
        SET appointment_count = appointment_count + 1
        WHERE service_id = NEW.service_id;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE Statistics 
        SET appointment_count = appointment_count - 1
        WHERE service_id = OLD.service_id;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_statistics
AFTER INSERT OR DELETE ON Appointments
FOR EACH ROW EXECUTE FUNCTION update_statistics();
--проверка доступности слота
CREATE OR REPLACE FUNCTION check_slot_availability()
RETURNS TRIGGER AS $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM Schedule 
        WHERE date = NEW.date AND time = NEW.time AND is_available = FALSE
    ) THEN
        RAISE EXCEPTION 'Этот слот уже занят!';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;
CREATE TRIGGER trg_slot_availability
BEFORE INSERT ON Appointments
FOR EACH ROW EXECUTE FUNCTION check_slot_availability();
--обновление статуса слота
CREATE OR REPLACE FUNCTION update_slot_status()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE Schedule
    SET is_available = FALSE, appointment_id = NEW.appointment_id
    WHERE date = NEW.date AND time = NEW.time;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_update_slot
AFTER INSERT ON Appointments
FOR EACH ROW EXECUTE FUNCTION update_slot_status();
--валидация емаил
CREATE OR REPLACE FUNCTION validate_email()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.email !~ '^[A-Za-z0-9._%-]+@[A-Za-z0-9.-]+[.][A-Za-z]+$' THEN
        RAISE EXCEPTION 'Некорректный email!';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_validate_email
BEFORE INSERT OR UPDATE ON Clients
FOR EACH ROW EXECUTE FUNCTION validate_email();
--функции
--функции свободных слотов
CREATE OR REPLACE FUNCTION get_available_slots(input_date DATE)
RETURNS TABLE ("time" TIME) AS $$
BEGIN
    RETURN QUERY
    SELECT s.time FROM Schedule s
    WHERE s.date = input_date AND s.is_available = TRUE
    ORDER BY s.time;
END;
$$ LANGUAGE plpgsql;
--добавление записи с проверками
CREATE OR REPLACE FUNCTION add_appointment(
    p_client_id INT,
    p_service_id INT,
    p_date DATE,
    p_time TIME
) RETURNS VOID AS $$
BEGIN
    -- Проверка существования клиента
    IF NOT EXISTS (SELECT 1 FROM Clients WHERE client_id = p_client_id) THEN
        RAISE EXCEPTION 'Клиент не найден!';
    END IF;
    
    -- Проверка существования услуги
    IF NOT EXISTS (SELECT 1 FROM Services WHERE service_id = p_service_id) THEN
        RAISE EXCEPTION 'Услуга не найдена!';
    END IF;
    
    -- Добавление записи (проверка слота выполнится триггером)
    INSERT INTO Appointments (client_id, service_id, date, time, status)
    VALUES (p_client_id, p_service_id, p_date, p_time, 'Запланировано');
END;
$$ LANGUAGE plpgsql;
CREATE OR REPLACE FUNCTION log_to_archive()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO arhiv (table_name, operation_type, new_data, changed_by)
        VALUES (TG_TABLE_NAME, 'INSERT', row_to_json(NEW), COALESCE(current_setting('app.user_role', TRUE), 'unknown'));
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO arhiv (table_name, operation_type, old_data, new_data, changed_by)
        VALUES (TG_TABLE_NAME, 'UPDATE', row_to_json(OLD), row_to_json(NEW), COALESCE(current_setting('app.user_role', TRUE), 'unknown'));
    ELSIF TG_OP = 'DELETE' THEN
        INSERT INTO arhiv (table_name, operation_type, old_data, changed_by)
        VALUES (TG_TABLE_NAME, 'DELETE', row_to_json(OLD), COALESCE(current_setting('app.user_role', TRUE), 'unknown'));
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql
CREATE TRIGGER clients_archive_trigger
AFTER INSERT OR UPDATE OR DELETE ON clients
FOR EACH ROW EXECUTE FUNCTION log_to_archive();

CREATE TRIGGER services_archive_trigger
AFTER INSERT OR UPDATE OR DELETE ON services
FOR EACH ROW EXECUTE FUNCTION log_to_archive();

CREATE TRIGGER appointments_archive_trigger
AFTER INSERT OR UPDATE OR DELETE ON appointments
FOR EACH ROW EXECUTE FUNCTION log_to_archive();

CREATE TRIGGER schedule_archive_trigger
AFTER INSERT OR UPDATE OR DELETE ON schedule
FOR EACH ROW EXECUTE FUNCTION log_to_archive();