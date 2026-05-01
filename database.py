import sqlite3
from contextlib import contextmanager

DATABASE_URL = "todos.db"

def get_db_connection():
    """Получение соединения с базой данных"""
    conn = sqlite3.connect(DATABASE_URL)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Инициализация базы данных: создание таблиц"""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Таблица users (Задание 8.1)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        ''')
        
        # Таблица todos (Задание 8.2)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed BOOLEAN DEFAULT 0
            )
        ''')
        
        conn.commit()

@contextmanager
def db_connection():
    """Контекстный менеджер для работы с БД"""
    conn = get_db_connection()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

# Инициализируем БД при импорте
init_db()