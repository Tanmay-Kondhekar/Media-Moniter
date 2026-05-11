import sqlite3
import psycopg2
from psycopg2 import sql
import sys

# ========================= CONFIG =========================
SQLITE_DB_PATH = 'backend/media_monitor.db'  # Change to your .db file path

PG_CONFIG = {
    'host': 'localhost',      # or your Postgres host
    'port': 5432,
    'database': 'media_monitor',   # Postgres database (must exist)
    'user': 'postgres',
    'password': 'newpass'
}
def sqlite_to_postgres_type(sqlite_type):
    mapping = {
        'INTEGER': 'INTEGER',
        'INT': 'INTEGER',
        'REAL': 'DOUBLE PRECISION',
        'FLOAT': 'DOUBLE PRECISION',
        'TEXT': 'TEXT',
        'BLOB': 'BYTEA',
        'BOOLEAN': 'BOOLEAN',
        'NUMERIC': 'NUMERIC',
        'DATE': 'DATE',
        'DATETIME': 'TIMESTAMP',
        'TIMESTAMP': 'TIMESTAMP',
    }
    return mapping.get(sqlite_type.upper().split()[0], 'TEXT')


def main():
    # Connect to SQLite
    sqlite_conn = sqlite3.connect(SQLITE_DB_PATH)
    sqlite_cur = sqlite_conn.cursor()

    # Connect to PostgreSQL
    pg_conn = psycopg2.connect(**PG_CONFIG)
    pg_cur = pg_conn.cursor()

    try:
        # Get all user tables
        sqlite_cur.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)
        
        tables = [row[0] for row in sqlite_cur.fetchall()]

        print(f"Found {len(tables)} tables to create...\n")

        for table in tables:
            # Get column information
            sqlite_cur.execute(f"PRAGMA table_info({table})")
            columns = sqlite_cur.fetchall()

            # Build column definitions
            col_defs = []
            for col in columns:
                col_name = col[1]
                col_type = sqlite_to_postgres_type(col[2])
                constraints = []

                if col[5] == 1:        # Primary Key
                    constraints.append("PRIMARY KEY")
                if col[3] == 1:        # Not Null
                    constraints.append("NOT NULL")
                
                constraint_str = " ".join(constraints)
                col_defs.append(f'"{col_name}" {col_type} {constraint_str}'.strip())

            # Create table statement
            create_table_sql = f"""
                CREATE TABLE IF NOT EXISTS "{table}" (
                    {',\n    '.join(col_defs)}
                );
            """

            pg_cur.execute(create_table_sql)
            pg_conn.commit()

            print(f"✅ Table created: {table} ({len(columns)} columns)")

        print("\n🎉 All tables created successfully in PostgreSQL!")

    except Exception as e:
        print(f"❌ Error: {e}")
        pg_conn.rollback()
    finally:
        sqlite_cur.close()
        sqlite_conn.close()
        pg_cur.close()
        pg_conn.close()


if __name__ == "__main__":
    main()