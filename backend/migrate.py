import os
from pathlib import Path

import psycopg


def main() -> None:
    database_url = os.environ["DATABASE_URL"]
    migrations_dir = Path(__file__).resolve().parent / "migrations"
    migrations = sorted(migrations_dir.glob("*.sql"))
    with psycopg.connect(database_url) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations "
                "(name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
            )
            for migration in migrations:
                cursor.execute(
                    "SELECT 1 FROM schema_migrations WHERE name = %s", (migration.name,)
                )
                if cursor.fetchone():
                    continue
                cursor.execute(migration.read_text())
                cursor.execute(
                    "INSERT INTO schema_migrations (name) VALUES (%s)", (migration.name,)
                )


if __name__ == "__main__":
    main()
