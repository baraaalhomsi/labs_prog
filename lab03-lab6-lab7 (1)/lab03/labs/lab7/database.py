"""Подключение к БД: движок (engine), фабрика сессий и создание таблиц."""
import os

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

DEFAULT_DB_URL = "sqlite:///game.db"


class Base(DeclarativeBase):
    """Общий родитель всех сущностей: именно он хранит описание таблиц (metadata)."""


def create_db_engine(url: str | None = None, echo: bool = False):
    """Создаёт движок. Адрес берём из аргумента, из GAME_DB_URL или используем game.db."""
    url = url or os.environ.get("GAME_DB_URL", DEFAULT_DB_URL)
    options = {"echo": echo}

    if url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}  # FastAPI работает в пуле потоков
        if url in ("sqlite://", "sqlite:///:memory:"):
            # БД в памяти живёт, пока открыто соединение, поэтому держим одно на всех.
            options["poolclass"] = StaticPool
        engine = create_engine(url, **options)

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(dbapi_connection, _record):
            # SQLite по умолчанию не проверяет внешние ключи.
            dbapi_connection.execute("PRAGMA foreign_keys = ON")

        return engine

    return create_engine(url, **options)


def create_schema(engine) -> None:
    """Создаёт таблицы по описанию сущностей (аналог ddl-auto в Spring)."""
    from . import entities  # noqa: F401  (импорт нужен, чтобы сущности попали в metadata)
    Base.metadata.create_all(engine)


def create_session_factory(engine) -> sessionmaker:
    return sessionmaker(engine, expire_on_commit=False)
