import pytest
from unittest.mock import Mock

from labs.lab3.core.dice import Dice
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.hero.repository import CachingHeroRepository
from labs.lab3.hero.validation import (
    NameValidationHandler,
    ClassValidationHandler,
    StarterKitValidationHandler,
)
from labs.lab3.hero.builder import HeroBuilder
from labs.lab3.items.catalog import create_default_catalog


class TestSingleton:
    def setup_method(self):
        self.dice = Dice()
        self.dice.reseed(2026)

    def test_same_instance(self):
        first = Dice()
        second = Dice()

        assert first is second

    def test_roll_stays_in_bounds(self):
        for _ in range(100):
            result = self.dice.roll(1, 6)
            assert 1 <= result <= 6

    def test_same_seed_reproduces_sequence(self):
        self.dice.reseed(42)
        first = [self.dice.roll(1, 100) for _ in range(10)]

        self.dice.reseed(42)
        second = [self.dice.roll(1, 100) for _ in range(10)]

        assert first == second

    def test_fixed_probability(self):
        assert all(not self.dice.chance(0) for _ in range(100))
        assert all(self.dice.chance(1) for _ in range(100))

    def test_pick_returns_item_from_sequence(self):
        options = ("A", "B", "C")
        assert all(self.dice.pick(options) in options for _ in range(100))


class TestProxy:
    def setup_method(self):
        self.real_repository = Mock()
        self.repository = CachingHeroRepository(self.real_repository)

    def test_find_uses_real_repository_only_on_cache_miss(self):
        hero = Mock()
        hero.name = "Артур"
        self.real_repository.find_by_name.return_value = hero

        first = self.repository.find_by_name("Артур")
        second = self.repository.find_by_name("Артур")

        assert first is hero
        assert second is hero
        self.real_repository.find_by_name.assert_called_once_with("Артур")
        assert self.repository.cache_misses == 1
        assert self.repository.cache_hits == 1

    def test_missing_hero_is_not_cached(self):
        self.real_repository.find_by_name.return_value = None

        first = self.repository.find_by_name("Неизвестный")
        second = self.repository.find_by_name("Неизвестный")

        assert first is None
        assert second is None
        assert self.real_repository.find_by_name.call_count == 2
        assert self.repository.cache_misses == 2
        assert self.repository.cache_hits == 0

    def test_save_updates_real_repository_and_cache(self):
        hero = Mock()
        hero.name = "Артур"

        self.repository.save(hero)

        self.real_repository.save.assert_called_once_with(hero)
        assert self.repository.find_by_name("Артур") is hero
        self.real_repository.find_by_name.assert_not_called()
        assert self.repository.cache_hits == 1

    def test_delete_removes_from_cache_and_real_repository(self):
        hero = Mock()
        hero.name = "Артур"
        self.real_repository.delete.return_value = hero

        self.repository.save(hero)
        result = self.repository.delete("Артур")

        assert result is hero
        self.real_repository.delete.assert_called_once_with("Артур")
        self.real_repository.find_by_name.return_value = None

        assert self.repository.find_by_name("Артур") is None
        assert self.real_repository.find_by_name.call_count == 1


class TestChainOfResponsibility:
    def setup_method(self):
        self.catalog = create_default_catalog()
        self.valid_data = {
            "name": "Артур",
            "hero_class": HeroClass.WARRIOR,
            "starter_kit": HeroClass.WARRIOR.get_starter_kit(self.catalog),
        }

        self.name_handler = NameValidationHandler()
        self.class_handler = ClassValidationHandler()
        self.kit_handler = StarterKitValidationHandler()

        self.name_handler.set_next(self.class_handler).set_next(self.kit_handler)

    def test_request_passes_through_all_handlers(self):
        assert self.name_handler.handle(self.valid_data) is True

    @pytest.mark.parametrize(
        "data, message",
        [
            (
                {"name": "", "hero_class": HeroClass.WARRIOR,
                 "starter_kit": HeroClass.WARRIOR.get_starter_kit(
                     create_default_catalog()
                 )},
                "Имя героя не может быть пустым",
            ),
            (
                {"name": "Артур", "hero_class": None,
                 "starter_kit": HeroClass.WARRIOR.get_starter_kit(
                     create_default_catalog()
                 )},
                "Необходимо выбрать класс героя",
            ),
            (
                {"name": "Артур", "hero_class": HeroClass.WARRIOR,
                 "starter_kit": None},
                "Стартовый набор не выбран",
            ),
        ],
    )
    def test_chain_stops_at_invalid_handler(self, data, message):
        with pytest.raises(ValueError, match=message):
            self.name_handler.handle(data)

    def test_valid_data_can_be_used_to_build_hero_after_validation(self):
        assert self.name_handler.handle(self.valid_data) is True

        hero = (
            HeroBuilder()
            .set_name(self.valid_data["name"])
            .set_hero_class(self.valid_data["hero_class"])
            .set_starter_kit(self.valid_data["starter_kit"])
            .build()
        )

        assert hero.name == "Артур"
        assert hero.hero_class is HeroClass.WARRIOR
