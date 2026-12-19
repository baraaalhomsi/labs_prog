"""Демонстрация для защиты: python -m labs.lab7.demo

Показывает, какие SQL-запросы выполняет ORM при сохранении героя и как возникает проблема N+1.
"""
from sqlalchemy import event

from ..lab3.hero.builder import HeroBuilder
from ..lab3.hero.hero_class import HeroClass
from ..lab3.items.catalog import (
    create_default_catalog, IRON_SWORD, CHAINMAIL, PLATE_ARMOR,
)
from ..lab3.items.enchantment import SHARP
from .database import create_db_engine, create_schema, create_session_factory
from .sql_repository import SqlAlchemyHeroRepository


def make_hero(catalog, name, hero_class):
    hero = (
        HeroBuilder().set_name(name).set_hero_class(hero_class)
        .set_starter_kit(hero_class.get_starter_kit(catalog)).build()
    )
    sword = catalog.create(IRON_SWORD)
    sword.enchant(SHARP)
    hero.add_item(sword)
    hero.add_item(catalog.create(CHAINMAIL))
    hero.add_item(catalog.create(PLATE_ARMOR))
    hero.unlock_achievement("hero_created")
    return hero


def run_demo():
    catalog = create_default_catalog()

    print("=== 1. Сохранение героя (echo=True показывает SQL) ===")
    engine = create_db_engine("sqlite://", echo=True)
    create_schema(engine)
    repository = SqlAlchemyHeroRepository(create_session_factory(engine), catalog)
    repository.save(make_hero(catalog, "Merlin", HeroClass.MAGE))
    loaded = repository.find_by_name("Merlin")
    print(f"\nЗагружен: {loaded.name}, золото {loaded.gold}, оружие {loaded.weapon.name}")
    engine.echo = False

    for name, hero_class in (("Артур", HeroClass.WARRIOR), ("Лина", HeroClass.RANGER)):
        repository.save(make_hero(catalog, name, hero_class))

    counter = {"selects": 0}

    @event.listens_for(engine, "before_cursor_execute")
    def count_selects(_conn, _cursor, statement, *_):
        if statement.lstrip().upper().startswith("SELECT"):
            counter["selects"] += 1

    print("\n=== 2. Проблема N+1 ===")
    repository.find_all(eager=True)
    print("find_all с selectinload (eager):", counter["selects"], "запроса(ов) SELECT")
    counter["selects"] = 0
    repository.find_all(eager=False)
    print("find_all с ленивой загрузкой   :", counter["selects"], "запроса(ов) SELECT")


if __name__ == "__main__":
    run_demo()
