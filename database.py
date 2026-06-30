import sqlite3

# ==================================
# CONNECT DATABASE
# ==================================

conn = sqlite3.connect("students.db")

cursor = conn.cursor()

# ==================================
# STUDENTS TABLE
# ==================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS students (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT NOT NULL,

    usn TEXT UNIQUE NOT NULL,

    department TEXT NOT NULL,

    semester TEXT NOT NULL,

    email TEXT UNIQUE NOT NULL,

    password TEXT NOT NULL
)
""")

# ==================================
# CHAT HISTORY TABLE
# ==================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS chat_history (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    student_id INTEGER,

    role TEXT,

    message TEXT
)
""")

# ==================================
# SAVE CHANGES
# ==================================

conn.commit()

conn.close()

print("Database created successfully!")