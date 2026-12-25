import sqlite3
import psycopg
import os
from dotenv import load_dotenv

load_dotenv()

# Connect to local SQLite database
sqlite_db = sqlite3.connect("../database.db")
sqlite_db.row_factory = sqlite3.Row

# Connect to Neon
postgres_db = psycopg.connect(os.environ["DATABASE_URL"])

tables = [
    "agents",
    "years",
    "agent_years",
    "tags",
    "stats"
]

try:
    for table in tables:
        if table == "stats":
            rows = sqlite_db.execute("""
                SELECT agent_id, dedication
                FROM stats
                ORDER BY rowid
            """).fetchall()

            for row in rows:
                postgres_db.execute("""
                    INSERT INTO stats (agent_id, dedication)
                    VALUES (%s, %s)
                    ON CONFLICT (agent_id)
                    DO UPDATE SET dedication = EXCLUDED.dedication
                """, (row["agent_id"], row["dedication"]))

            continue

        rows = sqlite_db.execute(
            f"SELECT * FROM {table}"
        ).fetchall()

        if not rows:
            continue

        columns = rows[0].keys()
        column_names = ", ".join(columns)
        placeholders = ", ".join(["%s"] * len(columns))

        query = f"""
            INSERT INTO {table} ({column_names})
            VALUES ({placeholders})
        """

        for row in rows:
            postgres_db.execute(query, tuple(row))

    postgres_db.commit()

    # Update ID sequences
    for table in ["agents", "years", "tags"]:
        postgres_db.execute(f"""
            SELECT setval(
                pg_get_serial_sequence('{table}', 'id'),
                COALESCE((SELECT MAX(id) FROM {table}), 1),
                EXISTS (SELECT 1 FROM {table})
            )
        """)

    postgres_db.commit()

    print("Migration successful!")

except Exception:
    postgres_db.rollback()
    raise

finally:
    sqlite_db.close()
    postgres_db.close()
