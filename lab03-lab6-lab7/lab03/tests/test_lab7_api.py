"""Лаба 7: REST API лабы 6 работает поверх репозитория на БД."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from labs.lab6.app import create_app
from labs.lab6.storage import create_sql_service
from labs.lab7.database import create_db_engine, create_schema, create_session_factory
from labs.lab7.entities import HeroAchievementEntity, HeroEntity, HeroItemEntity


@pytest.fixture
def session_factory():
    engine = create_db_engine("sqlite://")
    create_schema(engine)
    yield create_session_factory(engine)
    engine.dispose()


def start_server(session_factory):
    """Запускает «сервер» с чистой памятью процесса поверх той же БД."""
    return TestClient(create_app(create_sql_service(session_factory)))


def count(session_factory, entity):
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(entity))


def test_created_hero_is_written_to_database(session_factory):
    client = start_server(session_factory)

    response = client.post("/api/v1/heroes", json={"name": "Arthur", "heroClassCode": "warrior"})

    assert response.status_code == 201
    assert count(session_factory, HeroEntity) == 1
    assert count(session_factory, HeroItemEntity) == 2  # оружие и броня


def test_inventory_survives_server_restart(session_factory):
    first_run = start_server(session_factory)
    first_run.post("/api/v1/heroes", json={"name": "Arthur", "heroClassCode": "warrior"})
    first_run.post("/api/v1/heroes/Arthur/purchases", json={"itemCode": "chainmail"})
    first_run.post("/api/v1/heroes/Arthur/purchases", json={"itemCode": "iron-sword"})  # не хватает золота
    first_run.post("/api/v1/heroes/Arthur/equipment-changes", json={"inventoryIndex": 0})

    second_run = start_server(session_factory)  # новый сервис, память процесса пуста

    hero = second_run.get("/api/v1/heroes/Arthur").json()
    assert hero["armor"]["code"] == "chainmail"
    assert hero["gold"] == 10
    assert [entry["item"]["code"] for entry in hero["inventory"]] == ["chainmail"]
    assert [item["name"] for item in second_run.get("/api/v1/heroes").json()] == ["Arthur"]


def test_sale_result_matches_state_in_database(session_factory):
    client = start_server(session_factory)
    client.post("/api/v1/heroes", json={"name": "Arthur", "heroClassCode": "warrior"})
    client.post("/api/v1/heroes/Arthur/purchases", json={"itemCode": "chainmail"})

    sale = client.post("/api/v1/heroes/Arthur/sales", json={"inventoryIndex": 0})
    current = client.get("/api/v1/heroes/Arthur")

    assert sale.status_code == 200
    assert sale.json()["hero"] == current.json()  # ответ совпадает с состоянием в БД


def test_expedition_progress_is_stored(session_factory):
    client = start_server(session_factory)
    client.post("/api/v1/heroes", json={"name": "Arthur", "heroClassCode": "warrior"})

    result = client.post("/api/v1/heroes/Arthur/expeditions",
                         json={"locationCode": "forest", "tacticCode": "balanced"})
    hero = start_server(session_factory).get("/api/v1/heroes/Arthur").json()

    assert result.status_code == 200
    reported = result.json()["hero"]
    assert (hero["level"], hero["experience"], hero["gold"]) == (
        reported["level"], reported["experience"], reported["gold"])
    assert [a["code"] for a in hero["achievements"]] == [a["code"] for a in reported["achievements"]]
    if result.json()["expedition"]["battle"]["outcome"] == "victory":
        assert count(session_factory, HeroAchievementEntity) >= 1


def test_duplicate_name_is_rejected_after_restart(session_factory):
    start_server(session_factory).post(
        "/api/v1/heroes", json={"name": "Arthur", "heroClassCode": "warrior"})

    response = start_server(session_factory).post(
        "/api/v1/heroes", json={"name": "Arthur", "heroClassCode": "mage"})

    assert response.status_code == 409
    assert count(session_factory, HeroEntity) == 1
