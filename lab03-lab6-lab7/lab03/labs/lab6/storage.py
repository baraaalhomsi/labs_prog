"""Сборка сервиса API с хранением героев в БД (лаба 7)."""
import os

from labs.lab3.game_facade import GameFacade
from labs.lab7.database import create_db_engine, create_schema, create_session_factory
from labs.lab7.sql_repository import SqlAlchemyHeroRepository

from .service import GameApiService


def create_default_service() -> GameApiService:
    """GAME_STORAGE=memory включает хранение в памяти, иначе героев хранит БД (GAME_DB_URL)."""
    facade = GameFacade()
    if os.environ.get("GAME_STORAGE", "sql") == "memory":
        return GameApiService(facade)
    engine = create_db_engine()
    create_schema(engine)
    repository = SqlAlchemyHeroRepository(create_session_factory(engine), facade.catalog)
    return GameApiService(facade, repository)
