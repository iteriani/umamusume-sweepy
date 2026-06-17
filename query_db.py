import sqlite3
import os
from pathlib import Path

db_path = Path(r"C:\Users\fortr\AppData\LocalLow\Cygames\Umamusume\master\master.mdb")

if not db_path.exists():
    print(f"Error: Database not found at {db_path}")
    exit(1)

print(f"Connecting to database at {db_path}...")
conn = sqlite3.connect(str(db_path))
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [r[0] for r in cursor.fetchall()]
print(f"Total tables: {len(tables)}")

# Search for tables with 'story' in their name
story_tables = [t for t in tables if 'story' in t.lower()]
print(f"Story-related tables: {story_tables}")

# Search in text_data table for the event name "ヲタクの推し活"
print("\nSearching text_data for 'ヲタクの推し活'...")
try:
    cursor.execute("SELECT index, text, category FROM text_data WHERE text LIKE ?;", ("%ヲタクの推し活%",))
    results = cursor.fetchall()
    print(f"Found {len(results)} matches in text_data:")
    for row in results:
        print(f"Index/ID: {row[0]}, Text: '{row[1]}', Category: {row[2]}")
except Exception as e:
    print(f"Error querying text_data: {e}")

# Search in single_mode_story_data or similar tables if they exist
for t in story_tables:
    try:
        # Check columns
        cursor.execute(f"PRAGMA table_info({t});")
        cols = [c[1] for c in cursor.fetchall()]
        print(f"\nColumns in {t}: {cols}")
    except Exception as e:
         pass

conn.close()
