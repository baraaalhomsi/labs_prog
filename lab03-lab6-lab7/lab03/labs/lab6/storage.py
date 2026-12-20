"""Сборка сервиса API с хранением героев в БД (лаба 7)."""
import os

from labs.lab3.game_facade import GameFacade
from labs.lab3.items.catalog import create_default_catalog
from labs.lab7.database import create_db_engine, create_schema, create_session_factory
from labs.lab7.sql_repository import SqlAlchemyHeroRepository

from .service import GameApiService


def create_sql_service(session_factory, catalog=None) -> GameApiService:
    """Игра, герои которой лежат в БД. Используется и сервером, и тестами."""
    catalog = catalog or create_default_catalog()
    repository = SqlAlchemyHeroRepository(session_factory, catalog)
    return GameApiService(GameFacade(catalog=catalog, repository=repository))


def create_default_service() -> GameApiService:
    """GAME_STORAGE=memory включает хранение в памяти, иначе героев хранит БД (GAME_DB_URL)."""
    if os.environ.get("GAME_STORAGE", "sql") == "memory":
        return GameApiService(GameFacade())
    # GAME_SQL_ECHO=0 отключает вывод SQL-запросов в консоль (по умолчанию они видны).
    engine = create_db_engine(echo=os.environ.get("GAME_SQL_ECHO", "1") != "0")
    create_schema(engine)
    return create_sql_service(create_session_factory(engine))
