"""
Database connection utilities for single-user Omi deployment.

Supports both SQLite (default, embedded) and PostgreSQL (optional, networked).

Environment Variables:
- DATABASE_TYPE: "sqlite" or "postgresql" (default: "sqlite")
- DATABASE_PATH: Path to SQLite file (default: "/data/omi.db")
- DATABASE_URL: PostgreSQL connection string (e.g., "postgresql://user:pass@host:port/dbname")

Example Usage:
    from backend.database.sql_connection import get_database_engine, get_db_session

    # Get engine
    engine = get_database_engine()

    # Get session for dependency injection
    session = next(get_db_session())

    # Use with FastAPI dependency
    @app.get("/conversations")
    def list_conversations(db: Session = Depends(get_db_session)):
        ...
"""

import os
from typing import Generator
from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from backend.database.sql_models.models import Base


# Database configuration from environment
DATABASE_TYPE = os.getenv("DATABASE_TYPE", "sqlite")
DATABASE_PATH = os.getenv("DATABASE_PATH", "./omi.db")
DATABASE_URL = os.getenv("DATABASE_URL", None)


def get_database_url() -> str:
    """
    Get the database connection URL based on environment configuration.

    Returns:
        str: Database connection URL for SQLAlchemy

    Raises:
        ValueError: If DATABASE_TYPE is invalid or required env vars are missing
    """
    if DATABASE_TYPE == "sqlite":
        # SQLite connection string
        # Use absolute path if DATABASE_PATH is relative
        db_path = os.path.abspath(DATABASE_PATH) if not os.path.isabs(DATABASE_PATH) else DATABASE_PATH
        return f"sqlite:///{db_path}"

    elif DATABASE_TYPE == "postgresql":
        # PostgreSQL connection string
        if not DATABASE_URL:
            raise ValueError(
                "DATABASE_URL environment variable is required when DATABASE_TYPE=postgresql"
            )
        return DATABASE_URL

    else:
        raise ValueError(
            f"Invalid DATABASE_TYPE: {DATABASE_TYPE}. Must be 'sqlite' or 'postgresql'"
        )


def get_database_engine(
    database_type: str = None,
    database_path: str = None,
    database_url: str = None,
    echo: bool = False
) -> Engine:
    """
    Create and return a SQLAlchemy engine for database connections.

    Args:
        database_type: "sqlite" or "postgresql" (overrides env var)
        database_path: Path to SQLite database file (overrides env var)
        database_url: PostgreSQL connection URL (overrides env var)
        echo: Enable SQL query logging (default: False)

    Returns:
        Engine: SQLAlchemy engine instance

    Example:
        # Use environment defaults
        engine = get_database_engine()

        # Override for testing (in-memory SQLite)
        engine = get_database_engine(database_type="sqlite", database_path=":memory:")
    """
    # Build connection URL
    if database_type == "sqlite":
        db_path = database_path or DATABASE_PATH
        if db_path != ":memory:":
            db_path = os.path.abspath(db_path) if not os.path.isabs(db_path) else db_path
        url = f"sqlite:///{db_path}"

        # SQLite-specific configuration
        # Use StaticPool for in-memory databases to maintain state across connections
        if db_path == ":memory:":
            engine = create_engine(
                url,
                connect_args={"check_same_thread": False},
                poolclass=StaticPool,
                echo=echo
            )
        else:
            engine = create_engine(
                url,
                connect_args={"check_same_thread": False},
                echo=echo
            )

    elif database_type == "postgresql":
        url = database_url or DATABASE_URL
        if not url:
            raise ValueError("database_url or DATABASE_URL is required for PostgreSQL")

        # PostgreSQL-specific configuration
        engine = create_engine(
            url,
            pool_size=10,  # Connection pool size
            max_overflow=20,  # Max connections beyond pool_size
            echo=echo
        )

    else:
        # Use environment configuration
        url = get_database_url()

        if DATABASE_TYPE == "sqlite":
            # Check if it's in-memory
            if DATABASE_PATH == ":memory:":
                engine = create_engine(
                    url,
                    connect_args={"check_same_thread": False},
                    poolclass=StaticPool,
                    echo=echo
                )
            else:
                engine = create_engine(
                    url,
                    connect_args={"check_same_thread": False},
                    echo=echo
                )
        else:  # PostgreSQL
            engine = create_engine(
                url,
                pool_size=10,
                max_overflow=20,
                echo=echo
            )

    return engine


# Global engine and session factory
# These will be initialized when the module is imported
_engine = None
_SessionLocal = None


def init_database(engine: Engine = None):
    """
    Initialize the database by creating all tables.

    Args:
        engine: SQLAlchemy engine (if None, uses global engine)

    Example:
        from backend.database.sql_connection import init_database

        # Initialize database with default engine
        init_database()

        # Or with custom engine
        custom_engine = get_database_engine(database_path=":memory:")
        init_database(custom_engine)
    """
    global _engine, _SessionLocal

    if engine is None:
        engine = get_database_engine()

    _engine = engine
    _SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=_engine)

    # Create all tables
    Base.metadata.create_all(bind=_engine)


def get_db_session() -> Generator[Session, None, None]:
    """
    Dependency function for FastAPI to get database sessions.

    Yields a database session and ensures it's closed after use.

    Example:
        from fastapi import Depends
        from backend.database.sql_connection import get_db_session

        @app.get("/conversations")
        def list_conversations(db: Session = Depends(get_db_session)):
            conversations = db.query(Conversation).all()
            return conversations
    """
    global _SessionLocal

    if _SessionLocal is None:
        init_database()

    db = _SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_session() -> Session:
    """
    Get a database session directly (not as a generator).

    Useful for non-FastAPI contexts.

    Example:
        from backend.database.sql_connection import get_session

        session = get_session()
        try:
            conversations = session.query(Conversation).all()
        finally:
            session.close()
    """
    global _SessionLocal

    if _SessionLocal is None:
        init_database()

    return _SessionLocal()
