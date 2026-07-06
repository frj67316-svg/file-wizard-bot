# File Wizard Bot - Database Module
import sqlite3
import datetime
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "bot.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            language TEXT DEFAULT 'ar',
            first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            total_conversions INTEGER DEFAULT 0,
            is_premium INTEGER DEFAULT 0,
            premium_until TIMESTAMP,
            is_admin INTEGER DEFAULT 0
        );
        
        CREATE TABLE IF NOT EXISTS conversions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            input_format TEXT,
            output_format TEXT,
            file_size INTEGER,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            success INTEGER DEFAULT 1
        );
        
        CREATE TABLE IF NOT EXISTS daily_stats (
            date TEXT PRIMARY KEY,
            conversions INTEGER DEFAULT 0,
            users INTEGER DEFAULT 0
        );
    """)
    conn.commit()
    conn.close()

def get_user(user_id):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user = c.fetchone()
    conn.close()
    return user

def create_user(user_id, username=None, first_name=None):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT OR IGNORE INTO users (user_id, username, first_name)
        VALUES (?, ?, ?)
    """, (user_id, username, first_name))
    conn.commit()
    conn.close()

def update_user_language(user_id, language):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE users SET language = ? WHERE user_id = ?", (language, user_id))
    conn.commit()
    conn.close()

def increment_conversions(user_id, file_size, input_fmt, output_fmt, success=True):
    conn = get_connection()
    c = conn.cursor()
    c.execute("UPDATE users SET total_conversions = total_conversions + 1 WHERE user_id = ?", (user_id,))
    c.execute("""
        INSERT INTO conversions (user_id, input_format, output_format, file_size, success)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, input_fmt, output_fmt, file_size, 1 if success else 0))
    
    today = datetime.date.today().isoformat()
    c.execute("""
        INSERT INTO daily_stats (date, conversions, users)
        VALUES (?, 1, 1)
        ON CONFLICT(date) DO UPDATE SET
            conversions = conversions + 1,
            users = users + 1
    """, (today,))
    conn.commit()
    conn.close()

def is_premium(user_id):
    user = get_user(user_id)
    if not user:
        return False
    if user["is_admin"]:
        return True
    if user["is_premium"]:
        if user["premium_until"]:
            until = datetime.datetime.fromisoformat(user["premium_until"])
            if until > datetime.datetime.now():
                return True
        else:
            return True
    return False

def get_stats():
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT COUNT(*) as total_users FROM users")
    total_users = c.fetchone()["total_users"]
    
    c.execute("SELECT COUNT(*) as total_conversions FROM conversions")
    total_conversions = c.fetchone()["total_conversions"]
    
    c.execute("""
        SELECT IFNULL(SUM(conversions), 0) as today_conversions 
        FROM daily_stats WHERE date = ?
    """, (datetime.date.today().isoformat(),))
    today_conversions = c.fetchone()["today_conversions"]
    
    conn.close()
    return {
        "total_users": total_users,
        "total_conversions": total_conversions,
        "today_conversions": today_conversions
    }
