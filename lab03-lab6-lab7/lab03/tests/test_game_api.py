"""Интеграционные тесты REST API (лаба 6): запросы проходят через настоящие контроллеры."""
import pytest
from fastapi.testclient import TestClient

from labs.lab6.app import create_app
from labs.lab6.service import GameApiService


@pytest.fixture
def client():
    with TestClient(create_app(GameApiService())) as client:
        yield client


def create_hero(client, name="Merlin", hero_class="mage"):
    response = client.post("/api/v1/heroes", json={"name": name, "heroClassCode": hero_class})
    assert response.status_code == 201
    return response


def test_read_created_hero(client):
    # Arrange
    request = {"name": "Маг Артур", "heroClassCode": "mage"}

    # Act
    created = client.post("/api/v1/heroes", json=request)
    location = created.headers["Location"]
    loaded = client.get(location)

    # Assert
    assert created.status_code == 201
    assert location.startswith("/api/v1/heroes/%D0%9C")
    assert "%20" in location
    assert loaded.status_code == 200
    assert loaded.json() == created.json()
    assert loaded.json()["name"] == "Маг Артур"


def test_blank_name(client):
    # Arrange
    request = {"name": " ", "heroClassCode": "mage"}

    # Act
    response = client.post("/api/v1/heroes", json=request)

    # Assert
    assert response.status_code == 400
    assert response.json()["code"] == "VALIDATION_ERROR"
    assert response.json()["fields"][0]["field"] == "name"


def test_invalid_index_keeps_item(client):
    # Arrange
    created = create_hero(client)
    location = created.headers["Location"]
    bought = client.post(f"{location}/purchases", json={"itemCode": "chainmail"})
    assert bought.status_code == 200

    # Act
    sale = client.post(f"{location}/sales", json={"inventoryIndex": 1})
    hero = client.get(location)

    # Assert
    assert sale.status_code == 400
    assert sale.json()["code"] == "INVALID_INVENTORY_INDEX"
    assert hero.status_code == 200
    assert hero.json() == bought.json()["hero"]
    assert hero.json()["inventory"][0]["item"]["code"] == "chainmail"


def test_catalog_endpoints(client):
    classes = client.get("/api/v1/hero-classes")
    locations = client.get("/api/v1/locations")
    tactics = client.get("/api/v1/tactics")
    shop = client.get("/api/v1/shop/items")

    assert {item["code"] for item in classes.json()} == {"warrior", "ranger", "mage"}
    assert {item["code"] for item in locations.json()} == {"forest", "crypt", "dragon-lair"}
    assert {item["code"] for item in tactics.json()} == {"balanced", "aggressive", "cautious"}
    assert "iron-sword" in {item["code"] for item in shop.json()}
    mage = next(item for item in classes.json() if item["code"] == "mage")
    assert mage["baseHealth"] == 85
    assert [item["code"] for item in mage["starterKit"]] == ["apprentice-staff", "linen-robe"]


def test_empty_hero_list_is_empty_array(client):
    response = client.get("/api/v1/heroes")

    assert response.status_code == 200
    assert response.json() == []


def test_new_hero_has_full_state(client):
    hero = create_hero(client).json()

    assert hero["name"] == "Merlin"
    assert hero["heroClassCode"] == "mage"
    assert hero["gold"] == 50
    assert hero["maxHealth"] == 85
    assert hero["weapon"]["code"] == "apprentice-staff"
    assert hero["armor"]["code"] == "linen-robe"
    assert hero["inventory"] == []
    assert hero["achievements"] == []
    assert hero["weapon"]["criticalChance"] is None  # неприменимая характеристика равна null


def test_duplicate_name_returns_409(client):
    create_hero(client)

    response = client.post("/api/v1/heroes", json={"name": "Merlin", "heroClassCode": "mage"})

    assert response.status_code == 409
    assert response.json()["code"] == "HERO_NAME_TAKEN"


def test_unknown_class_returns_400(client):
    response = client.post("/api/v1/heroes", json={"name": "Merlin", "heroClassCode": "druid"})

    assert response.status_code == 400
    assert response.json()["code"] == "UNKNOWN_CODE"


def test_unknown_hero_returns_404(client):
    response = client.get("/api/v1/heroes/Nobody")

    assert response.status_code == 404
    assert response.json()["code"] == "HERO_NOT_FOUND"


def test_unknown_fields_are_ignored(client):
    response = client.post(
        "/api/v1/heroes", json={"name": "Merlin", "heroClassCode": "mage", "gold": 1000})

    assert response.status_code == 201
    assert response.json()["gold"] == 50


def test_purchase_equip_and_sell_flow(client):
    location = create_hero(client).headers["Location"]

    not_enough = client.post(f"{location}/purchases", json={"itemCode": "iron-sword"})
    bought = client.post(f"{location}/purchases", json={"itemCode": "chainmail"})
    equipped = client.post(f"{location}/equipment-changes", json={"inventoryIndex": 0})
    sold = client.post(f"{location}/sales", json={"inventoryIndex": 0})

    assert not_enough.status_code == 409
    assert not_enough.json()["code"] == "INSUFFICIENT_GOLD"
    assert bought.json()["goldChange"] == -40
    assert bought.json()["hero"]["gold"] == 10
    assert equipped.json()["hero"]["armor"]["code"] == "chainmail"
    assert equipped.json()["hero"]["inventory"][0]["item"]["code"] == "linen-robe"
    assert sold.json()["goldChange"] == 7
    assert sold.json()["hero"]["gold"] == 17
    assert sold.json()["hero"]["inventory"] == []


def test_unknown_item_returns_400(client):
    location = create_hero(client).headers["Location"]

    response = client.post(f"{location}/purchases", json={"itemCode": "excalibur"})

    assert response.status_code == 400
    assert response.json()["code"] == "UNKNOWN_CODE"


def test_expedition_returns_report_and_is_saved_in_journal(client):
    location = create_hero(client).headers["Location"]

    assert client.get(f"{location}/expeditions").json() == []
    result = client.post(f"{location}/expeditions", json={"locationCode": "forest", "tacticCode": "cautious"})
    journal = client.get(f"{location}/expeditions")

    assert result.status_code == 200
    expedition = result.json()["expedition"]
    assert expedition["locationCode"] == "forest"
    assert expedition["tacticCode"] == "cautious"
    assert expedition["battle"]["outcome"] in ("victory", "defeat")
    assert expedition["battle"]["events"]
    assert result.json()["hero"]["name"] == "Merlin"
    assert len(journal.json()) == 1
    assert journal.json()[0] == expedition


def test_journal_of_unknown_hero_returns_404(client):
    response = client.get("/api/v1/heroes/Nobody/expeditions")

    assert response.status_code == 404


def test_expedition_with_unknown_tactic_returns_400(client):
    location = create_hero(client).headers["Location"]

    response = client.post(f"{location}/expeditions", json={"locationCode": "forest", "tacticCode": "zzz"})

    assert response.status_code == 400
    assert response.json()["code"] == "UNKNOWN_CODE"


def test_swagger_ui_is_available(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/openapi").status_code == 200
