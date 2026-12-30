CREATE DATABASE IF NOT EXISTS english_dash
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE english_dash;

CREATE TABLE IF NOT EXISTS questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    level ENUM('A1', 'A2', 'B1', 'B2', 'C1') NOT NULL,
    topic ENUM('GRAMMAR', 'VOCABULARY') NOT NULL,
    question VARCHAR(255) NOT NULL UNIQUE,
    choice_1 VARCHAR(100) NOT NULL,
    choice_2 VARCHAR(100) NOT NULL,
    choice_3 VARCHAR(100) NOT NULL,
    choice_4 VARCHAR(100) NOT NULL,
    answer TINYINT NOT NULL CHECK (answer BETWEEN 1 AND 4)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
