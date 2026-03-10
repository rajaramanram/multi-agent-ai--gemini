"""Database configuration."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from typing import Generator


class DatabaseConfig:
    """Database configuration."""

    def __init__(self, database_url: str):
        """Initialize database config.

        Args:
            database_url: Database connection URL
        """
        self.database_url = database_url
        self.engine = create_engine(
            database_url, 
            echo=False,
            pool_size=20,
            max_overflow=20
        )
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)

    def get_db(self) -> Generator:
        """Get database session.

        Yields:
            Database session
        """
        db = self.SessionLocal()
        try:
            yield db
        finally:
            db.close()
