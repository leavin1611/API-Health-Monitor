import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import declarative_base, sessionmaker


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATABASE_URL = f"sqlite:///{(BASE_DIR / 'api_monitoring.db').as_posix()}"

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    DEFAULT_DATABASE_URL,
)


engine_options = {}
if DATABASE_URL.startswith("sqlite"):
    engine_options["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, **engine_options)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

Base = declarative_base()


def create_database_tables():
    try:
        Base.metadata.create_all(bind=engine)
    except OperationalError as exc:
        print("\nDatabase connection failed.")
        print("Make sure the SQL database URL is valid.")
        print(f"DATABASE_URL={DATABASE_URL}\n")
        raise exc


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
