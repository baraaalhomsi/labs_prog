import pytest
from fastapi.testclient import TestClient

from labs.lab6.app import create_app
from labs.lab6.service import GameApiService


@pytest.fixture
def client():
    return TestClient(create_app(GameApiService()))


def test_root_and_swagger(client):
    assert client.get('/').json()['status'] == 'ok'
    assert client.get('/docs').status_code == 200
    assert client.get('/openapi.json').status_code == 200


def test_catalog_endpoints(client):
    classes = client.get('/api/v1/classes')
    locations = client.get('/api/v1/locations')
    assert classes.status_code == 200
    assert {item['code'] for item in classes.json()} == {'warrior', 'ranger', 'mage'}
    assert locations.status_code == 200
    assert {'forest', 'crypt', 'dragon-lair'} == {item['code'] for item in locations.json()}


def test_create_hero_returns_201_and_location_header(client):
    response = client.post('/api/v1/heroes', json={'name': 'Arthur', 'hero_class': 'warrior'})
    assert response.status_code == 201
    assert response.headers['location'] == '/api/v1/heroes/Arthur'
    assert response.json()['health'] == response.json()['max_health']


def test_list_and_get_hero(client):
    client.post('/api/v1/heroes', json={'name': 'Arthur', 'hero_class': 'warrior'})
    assert client.get('/api/v1/heroes').json()[0]['name'] == 'Arthur'
    assert client.get('/api/v1/heroes/Arthur').status_code == 200


def test_duplicate_names_are_case_insensitive(client):
    client.post('/api/v1/heroes', json={'name': 'Arthur', 'hero_class': 'warrior'})
    response = client.post('/api/v1/heroes', json={'name': 'arthur', 'hero_class': 'mage'})
    assert response.status_code == 409
    assert response.json()['error']['code'] == 'hero_already_exists'


def test_unknown_class_and_unknown_hero(client):
    bad_class = client.post('/api/v1/heroes', json={'name': 'Merlin', 'hero_class': 'unknown'})
    missing = client.get('/api/v1/heroes/Nobody')
    assert bad_class.status_code == 400
    assert bad_class.json()['error']['code'] == 'unknown_hero_class'
    assert missing.status_code == 404
    assert missing.json()['error']['code'] == 'hero_not_found'


def test_pydantic_validation_returns_422(client):
    response = client.post('/api/v1/heroes', json={'name': '', 'hero_class': 'warrior'})
    assert response.status_code == 422


def test_select_hero_and_get_selected(client):
    client.post('/api/v1/heroes', json={'name': 'Arthur', 'hero_class': 'warrior'})
    selected = client.post('/api/v1/heroes/Arthur/select')
    current = client.get('/api/v1/heroes/selected/current')
    assert selected.status_code == 200
    assert selected.json()['selected'] is True
    assert current.json()['name'] == 'Arthur'


def test_selected_hero_missing_returns_404(client):
    response = client.get('/api/v1/heroes/selected/current')
    assert response.status_code == 404
    assert response.json()['error']['code'] == 'no_selected_hero'


def test_rest_endpoint_restores_health(client):
    client.post('/api/v1/heroes', json={'name': 'Arthur', 'hero_class': 'warrior'})
    response = client.post('/api/v1/gameplay/heroes/Arthur/rest')
    assert response.status_code == 200
    assert response.json()['hero']['health'] == response.json()['hero']['max_health']


def test_gameplay_endpoint_for_missing_hero_returns_404(client):
    response = client.post('/api/v1/gameplay/heroes/NoName/rest')
    assert response.status_code == 404


def test_achievements_track_safe_api_actions(client):
    created = client.post('/api/v1/heroes', json={'name': 'Arthur', 'hero_class': 'warrior'})
    assert created.status_code == 201

    achievements = client.get('/api/v1/heroes/Arthur/achievements').json()
    states = {item['code']: item['unlocked'] for item in achievements}
    assert states == {
        'hero_created': True,
        'hero_selected': False,
        'first_rest': False,
    }

    client.post('/api/v1/heroes/Arthur/select')
    client.post('/api/v1/gameplay/heroes/Arthur/rest')
    achievements = client.get('/api/v1/heroes/Arthur/achievements').json()
    assert all(item['unlocked'] for item in achievements)


def test_achievements_for_missing_hero_return_404(client):
    response = client.get('/api/v1/heroes/Unknown/achievements')
    assert response.status_code == 404
