from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.core.config import settings

DATABASE_URL = settings.DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()


def ensure_schema_migrations():
    """Safely add new nullable columns to existing SQLite tables without data loss."""
    with engine.connect() as conn:
        cols = [row[1] for row in conn.exec_driver_sql("PRAGMA table_info(chat_history)").fetchall()]
        if cols and "conversation_id" not in cols:
            conn.exec_driver_sql("ALTER TABLE chat_history ADD COLUMN conversation_id VARCHAR")
            conn.commit()
