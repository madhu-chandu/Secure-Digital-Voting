import sqlite3

def add_column_if_not_exists(cursor, table, column, type):
    """Safely add a column if it doesn't exist"""
    try:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {type}")
        print(f"Added {column} column to {table}")
    except sqlite3.OperationalError as e:
        if "duplicate column name" in str(e):
            print(f"Column {column} already exists in {table}")
        else:
            print(f"Error adding column {column} to {table}: {e}")

# Connect to the database (or create it if it doesn't exist)
conn = sqlite3.connect("voting_system.db")
cursor = conn.cursor()

# Create the 'users' table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        voter_id TEXT PRIMARY KEY,
        name TEXT,
        email TEXT,
        has_voted INTEGER DEFAULT 0
    )
""")

# Create the 'candidates' table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS candidates (
        name TEXT PRIMARY KEY,
        votes INTEGER DEFAULT 0
    )
""")

# Create the 'voting_status' table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS voting_status (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        status TEXT NOT NULL,
        stop_time TIMESTAMP
    )
""")
# And modify the default data insertion to
cursor.execute("INSERT OR IGNORE INTO voting_status (status) VALUES ('stopped')")
# Create the 'vote_records' table
cursor.execute("""
    CREATE TABLE IF NOT EXISTS vote_records (
        voter_id TEXT PRIMARY KEY,
        candidate_name TEXT,
        vote_time TIMESTAMP,
        hash_value TEXT,
        token_number INTEGER
    )
""")
# Add all necessary columns
add_column_if_not_exists(cursor, "users", "location", "TEXT")
add_column_if_not_exists(cursor, "candidates", "location", "TEXT")
add_column_if_not_exists(cursor, "users", "otp", "TEXT")
add_column_if_not_exists(cursor, "users", "otp_expiry", "TIMESTAMP")

# Insert default data
cursor.execute("INSERT OR IGNORE INTO voting_status (status) VALUES ('stopped')")

# Commit changes and close the connection
conn.commit()
conn.close()

print("Database 'voting_system.db' initialized successfully!")