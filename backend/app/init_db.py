"""Prepare the database schema before the API starts.

Runs Alembic migrations when a ``migrations/`` directory is present. Without
one (the repository does not ship migrations yet), it creates any missing
tables from the SQLAlchemy models so ``docker compose up`` can boot.
``create_all`` never alters or drops existing tables.

Usage: ``python -m app.init_db``
"""

from __future__ import annotations

from pathlib import Path

from app.extensions import db
from app.main import create_app

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent / "migrations"


def main() -> None:
    app = create_app()
    with app.app_context():
        if MIGRATIONS_DIR.is_dir():
            from flask_migrate import upgrade

            upgrade(directory=str(MIGRATIONS_DIR))
            app.logger.info("Applied Alembic migrations from %s", MIGRATIONS_DIR)
        else:
            db.create_all()
            app.logger.warning(
                "No migrations/ directory; created missing tables with db.create_all()"
            )


if __name__ == "__main__":
    main()
