import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

db = psycopg.connect(os.environ["DATABASE_URL"])

with open("database_setup/schema_postgres.sql", "r") as file:
    schema = file.read()

db.execute(schema, prepare=False)
db.commit()
db.close()

print("Neon tables created successfully!")
