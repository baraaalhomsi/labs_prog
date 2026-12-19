# Лабораторная работа 6 — REST API для игры

Игра из лабы 3 доступна по HTTP (FastAPI + Pydantic). Контроллеры вызывают игру через `GameFacade`,
консольный запуск (`python -m labs.lab3.main`) продолжает работать.

## Запуск

```bash
python -m pip install -r requirements.txt
python -m uvicorn labs.lab6.app:app --host localhost --port 8080
```

- Swagger UI: http://localhost:8080/docs, описание OpenAPI: http://localhost:8080/openapi
- Тесты: `python -m pytest`

## Контракт API

| Метод и адрес | Что делает | Ответ |
|---------------|-----------|-------|
| `GET /api/v1/hero-classes` | Классы героев со стартовым снаряжением | `200` |
| `GET /api/v1/locations` | Локации | `200` |
| `GET /api/v1/tactics` | Тактики боя | `200` |
| `GET /api/v1/shop/items` | Ассортимент магазина | `200` |
| `GET /api/v1/heroes` | Сохранённые герои | `200` |
| `POST /api/v1/heroes` | Создать героя | `201` + `Location` |
| `GET /api/v1/heroes/{heroName}` | Состояние героя | `200` |
| `POST /api/v1/heroes/{heroName}/purchases` | Купить предмет | `200` |
| `POST /api/v1/heroes/{heroName}/sales` | Продать предмет | `200` |
| `POST /api/v1/heroes/{heroName}/equipment-changes` | Сменить экипировку | `200` |
| `POST /api/v1/heroes/{heroName}/expeditions` | Экспедиция | `200` |
| `GET /api/v1/heroes/{heroName}/expeditions` | Журнал (с запуска сервера) | `200` |

Поля JSON в `camelCase`. Ошибки приходят в виде `{"code": ..., "message": ..., "fields": [...]}`:
`VALIDATION_ERROR`, `UNKNOWN_CODE`, `INVALID_INVENTORY_INDEX` (400), `HERO_NOT_FOUND` (404),
`HERO_NAME_TAKEN`, `INSUFFICIENT_GOLD` (409), `INTERNAL_ERROR` (500, без стектрейса).

Пример запроса создания героя: `{"name": "Merlin", "heroClassCode": "mage"}`.

## Структура

| Файл | Роль |
|------|------|
| `labs/lab6/controllers/` | HTTP-слой: адреса, статусы, документация |
| `labs/lab6/service.py` | `GameApiService`: проверка запросов, вызов фасада, сборка ответа |
| `labs/lab6/mapper.py` | игровые объекты → DTO |
| `labs/lab6/requests.py`, `responses.py` | DTO запросов и ответов (валидация Pydantic) |
| `labs/lab6/handlers.py` | исключения → JSON с кодом ошибки |
| `labs/lab6/app.py` | сборка приложения |
| `labs/lab3/game_facade.py` | фасад игры (методы `register_hero`, `buy_item`, `explore_hero` и другие) |

## Что добавлено в игру (чтобы выполнить контракт)

- Исключения `HeroNotFoundError`, `HeroAlreadyExistsError`, `InsufficientGoldError` (`labs/lab3/core/errors.py`).
- Тактики боя `balanced`, `aggressive`, `cautious` (`labs/lab3/tactic/tactics.py`): меняют урон героя и урон по нему.
- Достижения `first-victory`, `level-up`, `dragon-slayer` (`labs/lab3/progress/achievements.py`).
- Журнал экспедиций в памяти фасада; публичные `min_damage` / `max_damage` у посоха и `critical_chance` у лука.
- В этой версии игры нет уклонения и барьера, поэтому `evasion` и `barrier` в ответах равны 0.
