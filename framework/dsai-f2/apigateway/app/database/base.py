"""
database/base.py

Two things live here:
  1. Base            — SQLAlchemy DeclarativeBase shared by all models
  2. BaseDatabase    — Abstract contract every DB implementation must follow
                       (MySQL, Postgres, Oracle, SQLServer)
"""
from abc import ABC, abstractmethod
from typing import Generator
from sqlalchemy.orm import DeclarativeBase, Session


# ────────────────────────────────────────────────
# 1. SQLAlchemy ORM Base — used by all model classes
# ────────────────────────────────────────────────
class Base(DeclarativeBase):
    pass


# ────────────────────────────────────────────────
# 2. Abstract DB contract
#    Every DB type (MySQL, Postgres etc.) must
#    implement all methods below.
# ────────────────────────────────────────────────
class BaseDatabase(ABC):

    @abstractmethod
    def get_engine(self):
        """
        Return the SQLAlchemy engine for this DB.
        Engine holds the connection pool.
        """
        pass

    @abstractmethod
    def get_session_factory(self):
        """
        Return the SQLAlchemy sessionmaker bound to this engine.
        """
        pass

    @abstractmethod
    def get_db(self) -> Generator[Session, None, None]:
        """
        Yield a SQLAlchemy Session for use in FastAPI Depends().
        Must commit on success, rollback on exception, always close.

        Usage:
            db: Session = Depends(get_db)
        """
        pass
