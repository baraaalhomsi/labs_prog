"""Лаба 7 (доп. задание): кеш не должен хранить состояние, которое не удалось сохранить."""
from unittest.mock import Mock

import pytest

from labs.lab3.hero.builder import HeroBuilder
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.hero.repository import CachingHeroRepository, InMemoryHeroRepository
from labs.lab3.items.catalog import create_default_catalog, CHAINMAIL


def make_hero(catalog):
    return (
        HeroBuilder().set_name("Мерлин").set_hero_class(HeroClass.MAGE)
        .set_starter_kit(HeroClass.MAGE.get_starter_kit(catalog)).build()
    )


def test_failed_save_does_not_leave_unsaved_state_in_cache():
    catalog = create_default_catalog()
    stored = Mock()
    stored.find_by_name.side_effect = lambda name: make_hero(catalog)  # каждый раз новый объект
    stored.save.side_effect = OSError("диск недоступен")
    repository = CachingHeroRepository(stored)

    hero = repository.find_by_name("Мерлин")
    hero.spend_gold(40)                       # торговец взял 40 золота
    hero.add_item(catalog.create(CHAINMAIL))  # и выдал кольчугу
    with pytest.raises(OSError):
        repository.save(hero)

    reloaded = repository.find_by_name("Мерлин")
    assert reloaded.gold == 50
    assert reloaded.inventory == ()


def test_successful_save_still_updates_cache():
    stored = Mock()
    repository = CachingHeroRepository(stored)
    hero = Mock()
    hero.name = "Артур"

    repository.save(hero)

    assert repository.find_by_name("Артур") is hero
    stored.find_by_name.assert_not_called()


def test_in_memory_repository_find_all():
    repository = InMemoryHeroRepository()
    hero = make_hero(create_default_catalog())
    repository.save(hero)

    assert repository.find_all() == [hero]
