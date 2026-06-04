"""
Database initialisation utilities.

create_tables() — run at startup to create all tables that do not yet exist.
"""
from app.db.base import Base
from app.db.session import engine


async def create_tables() -> None:
    """Create all ORM-mapped tables in the SQLite database."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
