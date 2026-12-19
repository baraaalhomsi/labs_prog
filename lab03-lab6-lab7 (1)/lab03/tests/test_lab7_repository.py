"""Лаба 7: интеграционные тесты репозитория на реальной БД (SQLite в памяти)."""
import pytest
from sqlalchemy import event, func, select

from labs.lab3.hero.builder import HeroBuilder
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.items.catalog import (
    create_default_catalog, APPRENTICE_STAFF, LINEN_ROBE,
    IRON_SWORD, CHAINMAIL, PLATE_ARMOR,
)
from labs.lab3.items.enchantment import SHARP, FIERY, WARDING
from labs.lab7.database import create_db_engine, create_schema, create_session_factory
from labs.lab7.entities import (
    HeroAchievementEntity, HeroEntity, HeroItemEntity, ItemEnchantmentEntity,
)
from labs.lab7.sql_repository import SqlAlchemyHeroRepository


@pytest.fixture
def catalog():
    return create_default_catalog()


@pytest.fixture
def engine():
    engine = create_db_engine("sqlite://")  # отдельная БД в памяти для каждого теста
    create_schema(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine):
    return create_session_factory(engine)


@pytest.fixture
def repository(session_factory, catalog):
    return SqlAlchemyHeroRepository(session_factory, catalog)


def make_hero(catalog, name, hero_class=HeroClass.MAGE, gold=50):
    return (
        HeroBuilder().set_name(name).set_hero_class(hero_class)
        .set_starter_kit(hero_class.get_starter_kit(catalog))
        .set_gold(gold).build()
    )


def make_loaded_hero(catalog, name):
    """Герой с инвентарём и зачарованиями: нужен, чтобы проверить все связи."""
    hero = make_hero(catalog, name, HeroClass.WARRIOR, gold=120)
    sword = catalog.create(IRON_SWORD)
    sword.enchant(SHARP)
    sword.enchant(FIERY)
    hero.add_item(sword)
    armor = catalog.create(PLATE_ARMOR)
    armor.enchant(WARDING)
    hero.add_item(armor)
    hero.add_item(catalog.create(CHAINMAIL))
    hero.equip(sword)
    hero.gain_experience(250)
    hero.unlock_achievement("hero_created")
    hero.unlock_achievement("first_rest")
    return hero


class SelectCounter:
    """Считает SELECT-запросы, ушедшие в БД."""

    def __init__(self, engine):
        self.count = 0
        event.listen(engine, "before_cursor_execute", self._on_execute)

    def _on_execute(self, _conn, _cursor, statement, *_):
        if statement.lstrip().upper().startswith("SELECT"):
            self.count += 1


class TestSaveAndLoad:
    def test_saves_hero_with_equipment(self, repository, catalog):
        repository.save(make_hero(catalog, "Лина", gold=17))

        loaded = repository.find_by_name("Лина")

        assert loaded.gold == 17
        assert loaded.hero_class is HeroClass.MAGE
        assert loaded.weapon.code == APPRENTICE_STAFF
        assert loaded.armor.code == LINEN_ROBE
        assert len(repository.find_all()) == 1

    def test_unknown_hero_is_none(self, repository):
        assert repository.find_by_name("Никто") is None

    def test_inventory_enchantments_and_progress_survive_round_trip(self, repository, catalog):
        original = make_loaded_hero(catalog, "Артур")
        repository.save(original)

        loaded = repository.find_by_name("Артур")

        assert loaded is not original
        assert (loaded.level, loaded.experience, loaded.gold) == (
            original.level, original.experience, original.gold)
        assert loaded.weapon.code == IRON_SWORD
        assert [e.code for e in loaded.weapon.enchantments] == ["sharp", "fiery"]
        assert loaded.weapon.price == original.weapon.price
        assert loaded.armor.code == CHAINMAIL
        assert loaded.achievements == {"hero_created", "first_rest"}
        assert [i.code for i in loaded.inventory] == [i.code for i in original.inventory]
        assert [[e.code for e in i.enchantments] for i in loaded.inventory] == \
               [[e.code for e in i.enchantments] for i in original.inventory]

    def test_save_updates_existing_hero_without_duplicates(self, repository, session_factory, catalog):
        hero = make_loaded_hero(catalog, "Артур")
        repository.save(hero)
        hero.spend_gold(20)
        hero.remove_item(hero.inventory[0])
        repository.save(hero)

        loaded = repository.find_by_name("Артур")
        with session_factory() as session:
            heroes = session.scalar(select(func.count()).select_from(HeroEntity))
            items = session.scalar(select(func.count()).select_from(HeroItemEntity))

        assert heroes == 1
        assert loaded.gold == hero.gold
        assert len(loaded.inventory) == len(hero.inventory)
        assert items == 2 + len(hero.inventory)  # оружие + броня + инвентарь

    def test_delete_removes_hero_and_related_rows(self, repository, session_factory, catalog):
        repository.save(make_loaded_hero(catalog, "Артур"))

        deleted = repository.delete("Артур")

        assert deleted.name == "Артур"
        assert repository.find_by_name("Артур") is None
        with session_factory() as session:
            for entity in (HeroItemEntity, ItemEnchantmentEntity, HeroAchievementEntity):
                assert session.scalar(select(func.count()).select_from(entity)) == 0

    def test_hero_is_persisted_by_another_repository_instance(self, session_factory, catalog):
        SqlAlchemyHeroRepository(session_factory, catalog).save(make_hero(catalog, "Лина"))

        loaded = SqlAlchemyHeroRepository(session_factory, catalog).find_by_name("Лина")

        assert loaded.name == "Лина"


class TestRelations:
    def test_rows_are_linked_by_foreign_keys(self, repository, session_factory, catalog):
        repository.save(make_loaded_hero(catalog, "Артур"))

        with session_factory() as session:
            hero_id = session.scalar(select(HeroEntity.id).where(HeroEntity.name == "Артур"))
            slots = session.scalars(
                select(HeroItemEntity.slot).where(HeroItemEntity.hero_id == hero_id)
                .order_by(HeroItemEntity.position)
            ).all()

        assert slots == ["WEAPON", "ARMOR", "INVENTORY", "INVENTORY", "INVENTORY"]

    def test_item_cannot_reference_missing_hero(self, session_factory):
        from sqlalchemy.exc import IntegrityError

        with pytest.raises(IntegrityError):
            with session_factory.begin() as session:
                session.add(HeroItemEntity(hero_id=999, item_code="x", slot="WEAPON", position=0))


class TestTransactions:
    def test_failed_save_is_rolled_back_completely(self, repository, catalog):
        hero = make_hero(catalog, "Артур", HeroClass.WARRIOR, gold=50)
        repository.save(hero)

        class BrokenItem:
            name = "Сломанный предмет"
            enchantments = ()

            @property
            def code(self):
                raise RuntimeError("ошибка при сохранении предмета")

        hero.spend_gold(30)
        hero.add_item(BrokenItem())
        with pytest.raises(RuntimeError):
            repository.save(hero)

        loaded = repository.find_by_name("Артур")
        assert loaded.gold == 50           # новое значение золота не записалось
        assert loaded.inventory == ()      # и предмета тоже нет: транзакция откатилась


class TestLazyAndEagerLoading:
    def _fill(self, repository, catalog):
        for name in ("Артур", "Лина", "Мерлин"):
            repository.save(make_loaded_hero(catalog, name))

    def test_find_all_with_eager_loading_uses_constant_number_of_queries(self, repository, engine, catalog):
        self._fill(repository, catalog)
        counter = SelectCounter(engine)

        heroes = repository.find_all()

        assert len(heroes) == 3
        assert counter.count <= 4  # герои, предметы, зачарования, достижения

    def test_lazy_loading_causes_n_plus_one_queries(self, repository, engine, catalog):
        self._fill(repository, catalog)
        counter = SelectCounter(engine)
        repository.find_all()
        eager_queries = counter.count

        counter.count = 0
        heroes = repository.find_all(eager=False)

        assert len(heroes) == 3
        assert counter.count > eager_queries
        assert counter.count > 10  # герои + предметы, зачарования и достижения каждого героя
