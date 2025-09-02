CREATE DATABASE mood_journal;

USE mood_journal;

CREATE TABLE journal (
    id INT AUTO_INCREMENT PRIMARY KEY,
    entry TEXT NOT NULL,
    sentiment VARCHAR(50),
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
