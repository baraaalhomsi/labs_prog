-- Таблицы, которые SQLAlchemy создаёт по описанию сущностей (labs/lab7/entities.py).
-- Файл нужен для справки и защиты; приложение его не запускает.

create table heroes (
    id integer primary key autoincrement,
    name varchar(255) not null unique,
    class_code varchar(255) not null,
    hero_level integer not null,
    experience integer not null,
    gold integer not null
);

create table hero_items (
    id integer primary key autoincrement,
    hero_id integer not null references heroes(id),
    item_code varchar(255) not null,
    slot varchar(255) not null      -- WEAPON / ARMOR / BACKPACK
);

create table item_enchantments (
    item_id integer not null references hero_items(id),
    enchantment_index integer not null,
    code varchar(255) not null,
    primary key (item_id, enchantment_index)
);

create table hero_achievements (
    hero_id integer not null references heroes(id),
    code varchar(255) not null,
    primary key (hero_id, code)
);
