import sqlite3

# Connect to database (creates if not exists)
conn = sqlite3.connect("jobs.db")
cursor = conn.cursor()

# ---------------- USERS TABLE ----------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS auth_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT
)
""")

# ---------------- USER JOBS TABLE ----------------
cursor.execute("""
CREATE TABLE IF NOT EXISTS user_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_email TEXT,
    job_title TEXT,
    company TEXT,
    location TEXT,
    apply_link TEXT,
    status TEXT
)
""")

# ---------------- OPTIONAL: JOB CACHE TABLE ----------------
# (useful if you want to store API jobs later)

cursor.execute("""
CREATE TABLE IF NOT EXISTS jobs_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    company TEXT,
    location TEXT,
    description TEXT,
    skills TEXT,
    apply_link TEXT
)
""")

conn.commit()
conn.close()

print("✅ Database initialized successfully!")