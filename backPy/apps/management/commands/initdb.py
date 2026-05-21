from pathlib import Path
from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Initialize database schema from backend db/init.sql"

    def handle(self, *args, **options):
        sql_file = Path(__file__).resolve().parents[4] / "backend" / "src" / "main" / "resources" / "db" / "init.sql"
        if not sql_file.exists():
            self.stderr.write(self.style.ERROR(f"SQL file not found: {sql_file}"))
            return
        sql = sql_file.read_text(encoding="utf-8")
        statements = [x.strip() for x in sql.split(";") if x.strip()]
        with connection.cursor() as cursor:
            for stmt in statements:
                cursor.execute(stmt)
        self.stdout.write(self.style.SUCCESS(f"Executed {len(statements)} SQL statements"))
