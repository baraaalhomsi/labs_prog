# Лабораторная работа 7 — Реляционная БД и ORM

Героев, их предметы, зачарования и достижения теперь хранит реляционная БД (SQLite). REST API из лабы 6
и консольная игра по-прежнему работают с объектами `Hero`, а для связи объектов с таблицами используется
ORM **SQLAlchemy 2.0**. Данные больше не пропадают после перезапуска сервера.

## Запуск

```bash
python -m pip install -r requirements.txt
uvicorn labs.lab6.app:app --reload   # REST API, герои сохраняются в game.db
python -m labs.lab3.main             # консольная игра с тем же репозиторием
python -m labs.lab7.demo             # SQL-запросы ORM и проблема N+1
pytest                               # все тесты, включая интеграционные
```

Настройки через переменные окружения:

- `GAME_DB_URL`: адрес БД (по умолчанию `sqlite:///game.db`).
- `GAME_STORAGE=memory`: вернуть хранение в памяти процесса, как было в лабе 6.

## Что где лежит

| Файл | Назначение |
|------|------------|
| `labs/lab7/database.py` | движок, фабрика сессий, создание таблиц |
| `labs/lab7/entities.py` | ORM-сущности `HeroEntity`, `HeroItemEntity`, `ItemEnchantmentEntity`, `HeroAchievementEntity` |
| `labs/lab7/mapper.py` | преобразование `Hero` ↔ сущности |
| `labs/lab7/sql_repository.py` | `SqlAlchemyHeroRepository`: реализация `HeroRepository` |
| `labs/lab7/schema.sql` | DDL таблиц для справки |
| `labs/lab6/storage.py` | сборка `GameApiService` с репозиторием на БД |
| `labs/lab6/service.py` | теперь хранит героев в `HeroRepository`, а не в словаре |
| `tests/test_lab7_repository.py` | интеграционные тесты репозитория (SQLite в памяти) |
| `tests/test_lab7_api.py` | API: герой и достижения переживают «перезапуск сервера» |
| `tests/test_lab7_caching.py` | тесты доп. задания про кеш |

Таблицы: `heroes` (1) → `hero_items` (N, внешний ключ `hero_id`, слот WEAPON / ARMOR / INVENTORY),
`hero_items` (1) → `item_enchantments` (N, `item_id`), `heroes` (1) → `hero_achievements` (N, `hero_id`).

## Что изменилось в старом коде

- `Hero`: достижения (`achievements`, `unlock_achievement`) и фабрика `Hero.restore(...)` для сборки героя из БД.
- `HeroRepository`: добавлен `find_all`; `CachingHeroRepository.save` при ошибке убирает героя из кеша.
- `enchantment.py`: `enchantment_by_code` для восстановления зачарований.
- `GameApiService`: принимает репозиторий; без аргумента работает на `InMemoryHeroRepository` (тесты лабы 6 не менялись).
- `app.py`: если сервис не передан, БД подключается при старте сервера (`lifespan`).
- `main.py` (консоль): выбор сохранённого героя из БД, сохранение после каждого действия.

## Требования лабораторной

1. **Хранение данных.** Имя, класс, уровень, опыт, золото, оружие, броня, инвентарь, зачарования и достижения
   записываются в БД (`HeroMapper.fill_entity`). Здоровье не хранится: оно считается от класса и уровня.
2. **Связи.** `relationship` в `entities.py` (один ко многим) и внешние ключи в `schema.sql`.
3. **Репозиторий.** `SqlAlchemyHeroRepository` реализует тот же `HeroRepository`, что и `InMemoryHeroRepository`;
   API и консольная игра обращаются к БД только через него.
4. **Тест.** `tests/test_lab7_repository.py` и `tests/test_lab7_api.py`: запись в БД, чтение другим запросом,
   сравнение полей; отдельно связи, обновление, удаление, откат транзакции и N+1.

## Ответы на вопросы к защите (коротко)

1. **ORM.** Библиотека, которая связывает классы со строками таблиц: класс сущности = таблица,
   поле = столбец (`HeroEntity.gold` → `heroes.gold`), `relationship` = внешний ключ. SQL генерирует SQLAlchemy.
2. **Идентификатор.** `HeroEntity.id` (`primary_key`). У нового объекта он `None`, значение выдаёт БД
   при `INSERT` (на `flush`/`commit`). Дальше сессия по `id` понимает, какой строке соответствует объект.
   Героя мы находим по уникальному `name`.
3. **Один ко многим.** Один герой: много строк `hero_items`; один предмет: много строк `item_enchantments`.
   Предметы: коллекция сущностей (у строки свой `id` и своя связь). Коды зачарований и достижений: коллекции
   простых значений, у строки по сути только `code` (и `position` для порядка зачарований).
4. **Lazy и eager, N+1.** Lazy: `entity.items` загружается отдельным запросом при первом обращении.
   В `find_all(eager=False)` для каждого героя уходит запрос на предметы и на достижения, а для каждого предмета
   ещё запрос на зачарования: 1 + N + M запросов. Eager (`selectinload`): те же данные одним запросом на таблицу
   (всего 4). Запустите `python -m labs.lab7.demo`, чтобы увидеть числа.
5. **Транзакция.** Набор операций «всё или ничего». `COMMIT` фиксирует изменения, `ROLLBACK` отменяет.
   Граница: `with self._session_factory.begin() as session:` в `save` (герой, предметы, зачарования и достижения
   пишутся одной транзакцией). Тест `test_failed_save_is_rolled_back_completely` показывает откат.
6. **Репозиторий.** Скрывает хранилище за интерфейсом `HeroRepository`: игре и API всё равно, память это или БД.
   Наш код: интерфейс, сущности, маппер, границы транзакций. Библиотека: генерация и выполнение SQL,
   подключение, учёт изменений объектов в сессии.
7. **Интеграционный тест.** Реальная БД (SQLite в памяти), реальный репозиторий: `repository.save(hero)` пишет данные,
   `repository.find_by_name(...)` читает их обратно (новая сессия), `assert` сравнивает поля. БД создаётся
   заново для каждого теста (фикстура `engine`). `test_hero_and_achievements_survive_server_restart` делает то же через HTTP.
