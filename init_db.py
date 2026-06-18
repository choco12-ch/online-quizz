import os
import sqlite3
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), "quiz.db")


def initialize_database():
    """Create SQLite database with tables and sample data."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0
        )
    """
    )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            option_a TEXT NOT NULL,
            option_b TEXT NOT NULL,
            option_c TEXT NOT NULL,
            option_d TEXT NOT NULL,
            correct_option TEXT NOT NULL
        )
    """
    )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            correct_count INTEGER NOT NULL,
            wrong_count INTEGER NOT NULL,
            percentage REAL NOT NULL,
            passed INTEGER NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """
    )

    cursor.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    if cursor.fetchone() is None:
        cursor.execute(
            "INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)",
            ("admin", generate_password_hash("admin123"), 1),
        )

    cursor.execute("SELECT COUNT(*) as count FROM questions")
    if cursor.fetchone()[0] == 0:
        sample_questions = [
            (
                "What is the capital city of France?",
                "Berlin",
                "Madrid",
                "Paris",
                "Rome",
                "C",
            ),
            (
                "Which programming language does Flask use?",
                "Python",
                "Java",
                "Ruby",
                "C#",
                "A",
            ),
            (
                "What does CSS stand for?",
                "Cascading Style Sheets",
                "Computer Style Sheets",
                "Creative Style System",
                "Colorful Style Sheets",
                "A",
            ),
            (
                "How do users select answers in the quiz?",
                "Text input",
                "Checkboxes",
                "Radio buttons",
                "Dropdown menu",
                "C",
            ),
            (
                "What is the passing percentage set in this app?",
                "50%",
                "60%",
                "70%",
                "80%",
                "B",
            ),
        ]
        cursor.executemany(
            "INSERT INTO questions (question, option_a, option_b, option_c, option_d, correct_option) VALUES (?, ?, ?, ?, ?, ?)",
            sample_questions,
        )

    conn.commit()
    conn.close()
    print(f"Database initialized at {DB_PATH}")


if __name__ == "__main__":
    initialize_database()
