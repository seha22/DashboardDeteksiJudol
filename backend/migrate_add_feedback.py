"""
One-time migration: add 'feedback' and 'feedback_classification' columns to scan_results.

Run:  python migrate_add_feedback.py
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "judol_dashboard.db")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()

cur.execute("PRAGMA table_info(scan_results)")
existing_cols = [row[1] for row in cur.fetchall()]
print("Current columns:", existing_cols)

added = []
if "feedback" not in existing_cols:
    cur.execute("ALTER TABLE scan_results ADD COLUMN feedback VARCHAR(16)")
    added.append("feedback")

if "feedback_classification" not in existing_cols:
    cur.execute("ALTER TABLE scan_results ADD COLUMN feedback_classification VARCHAR(32)")
    added.append("feedback_classification")

conn.commit()

cur.execute("PRAGMA table_info(scan_results)")
new_cols = [row[1] for row in cur.fetchall()]
print("After migration:", new_cols)
if added:
    print(f"Added columns: {added}")
else:
    print("No changes needed — columns already exist.")

conn.close()
print("Done.")
