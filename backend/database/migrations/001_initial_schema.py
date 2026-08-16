"""
Database initialization migration.

Creates all necessary tables for the attendance system.
"""

from sqlalchemy import text
from backend.database.session import engine


def create_extensions():
    """Create required PostgreSQL extensions."""
    with engine.connect() as conn:
        # Enable pgvector extension
        try:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
            conn.commit()
            print("✓ pgvector extension enabled")
        except Exception as e:
            print(f"Note: {e}")


def create_tables():
    """Create all tables."""
    from backend.database.models import Base
    
    Base.metadata.create_all(bind=engine)
    print("✓ Database tables created")


def run_migration():
    """Run all migrations."""
    print("\n=== Running Database Migration ===\n")
    
    try:
        create_extensions()
        create_tables()
        print("\n✓ Migration complete!\n")
    except Exception as e:
        print(f"\n✗ Migration failed: {e}\n")
        raise


if __name__ == "__main__":
    run_migration()
