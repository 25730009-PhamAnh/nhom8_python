-- Chạy file này trong MySQL Workbench hoặc lệnh:
--   mysql -u root -p < quiz_manager/schema.sql

CREATE DATABASE IF NOT EXISTS english_dash
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE english_dash;

CREATE TABLE IF NOT EXISTS levels (
    id   INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(20) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS topics (
    id   INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS questions (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    level         VARCHAR(20)  NOT NULL,
    topic         VARCHAR(50)  NOT NULL,
    question_text VARCHAR(200) NOT NULL UNIQUE,
    option_1      VARCHAR(45)  NOT NULL,
    option_2      VARCHAR(45)  NOT NULL,
    option_3      VARCHAR(45)  NOT NULL,
    option_4      VARCHAR(45)  NOT NULL,
    correct_index TINYINT      NOT NULL CHECK (correct_index BETWEEN 1 AND 4),
    CONSTRAINT fk_questions_level
        FOREIGN KEY (level) REFERENCES levels(name) ON UPDATE CASCADE,
    CONSTRAINT fk_questions_topic
        FOREIGN KEY (topic) REFERENCES topics(name) ON UPDATE CASCADE
);

INSERT IGNORE INTO levels (name) VALUES ('A1'), ('A2'), ('B1'), ('B2'), ('C1');
INSERT IGNORE INTO topics (name) VALUES ('GRAMMAR'), ('VOCABULARY');

INSERT IGNORE INTO questions
    (level, topic, question_text, option_1, option_2, option_3, option_4, correct_index)
VALUES
    ('A1', 'GRAMMAR', 'She ___ a student.', 'am', 'is', 'are', 'be', 2),
    ('A2', 'VOCABULARY', 'I need to ___ a doctor because I have a fever.', 'see', 'look', 'watch', 'hear', 1),
    ('B1', 'GRAMMAR', 'She has lived here ___ 2015.', 'for', 'since', 'from', 'during', 2),
    ('B2', 'VOCABULARY', 'The company plans to ___ its business to Asia.', 'expand', 'spend', 'expect', 'explain', 1),
    ('C1', 'GRAMMAR', 'Hardly ___ the station when the train left.', 'I reached', 'did I reach', 'had I reached', 'I had reached', 3);
