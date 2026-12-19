"""Лаба 7: REST API лабы 6 работает поверх репозитория на БД."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from labs.lab3.game_facade import GameFacade
from labs.lab6.app import create_app
from labs.lab6.service import GameApiService
from labs.lab7.database import create_db_engine, create_schema, create_session_factory
from labs.lab7.entities import HeroAchievementEntity, HeroEntity, HeroItemEntity
from labs.lab7.sql_repository import SqlAlchemyHeroRepository


@pytest.fixture
def session_factory():
    engine = create_db_engine("sqlite://")
    create_schema(engine)
    yield create_session_factory(engine)
    engine.dispose()


def start_server(session_factory):
    """Запускает «сервер» с чистой памятью процесса поверх той же БД."""
    facade = GameFacade()
    repository = SqlAlchemyHeroRepository(session_factory, facade.catalog)
    return TestClient(create_app(GameApiService(facade, repository)))


def count(session_factory, entity):
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(entity))


def test_created_hero_is_written_to_database(session_factory):
    client = start_server(session_factory)

    response = client.post("/api/v1/heroes", json={"name": "Arthur", "hero_class": "warrior"})

    assert response.status_code == 201
    assert count(session_factory, HeroEntity) == 1
    assert count(session_factory, HeroItemEntity) == 2        # оружие и броня
    assert count(session_factory, HeroAchievementEntity) == 1  # hero_created


def test_hero_and_achievements_survive_server_restart(session_factory):
    first_run = start_server(session_factory)
    first_run.post("/api/v1/heroes", json={"name": "Arthur", "hero_class": "warrior"})
    first_run.post("/api/v1/heroes/Arthur/select")
    first_run.post("/api/v1/gameplay/heroes/Arthur/rest")

    second_run = start_server(session_factory)  # новый сервис, память процесса пуста

    hero = second_run.get("/api/v1/heroes/arthur")  # поиск без учёта регистра сохранился
    achievements = second_run.get("/api/v1/heroes/Arthur/achievements").json()
    assert hero.status_code == 200
    assert hero.json()["name"] == "Arthur"
    assert hero.json()["hero_class"] == "warrior"
    assert [item["name"] for item in second_run.get("/api/v1/heroes").json()] == ["Arthur"]
    assert all(item["unlocked"] for item in achievements)


def test_duplicate_name_is_rejected_after_restart(session_factory):
    start_server(session_factory).post(
        "/api/v1/heroes", json={"name": "Arthur", "hero_class": "warrior"})

    response = start_server(session_factory).post(
        "/api/v1/heroes", json={"name": "arthur", "hero_class": "mage"})

    assert response.status_code == 409
    assert count(session_factory, HeroEntity) == 1
