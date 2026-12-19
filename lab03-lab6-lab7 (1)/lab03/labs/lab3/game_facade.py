from .items.catalog import (
    create_default_catalog,
    IRON_SWORD,
    ELVEN_BOW,
    EMBER_STAFF,
    CHAINMAIL,
    PLATE_ARMOR
)

from .world.locations import Forest, Crypt, DragonLair
from .world.registry import LocationRegistry
from .camp.merchant import Merchant
from .core.errors import HeroAlreadyExistsError, HeroNotFoundError, UnknownCodeError
from .hero.builder import HeroBuilder
from .hero.hero_class import HeroClass
from .hero.repository import InMemoryHeroRepository
from .progress.achievements import AchievementTracker
from .tactic.tactics import AggressiveTactic, BalancedTactic, CautiousTactic


class GameFacade:
    """
    Фасад: предоставляет простой интерфейс
    для взаимодействия с подсистемами игры.

    Герои хранятся в репозитории (по умолчанию в памяти, в лабе 7 это БД).
    """

    def __init__(self, catalog=None, repository=None):
        # Создание каталога предметов
        self._catalog = catalog or create_default_catalog()

        # Создание и регистрация локаций
        self._locations = LocationRegistry([
            Forest(self._catalog),
            Crypt(self._catalog),
            DragonLair(self._catalog)
        ])

        # Создание торговца
        self._merchant = Merchant(
            self._catalog,
            [
                IRON_SWORD,
                ELVEN_BOW,
                EMBER_STAFF,
                CHAINMAIL,
                PLATE_ARMOR
            ]
        )

        self._tactics = (BalancedTactic(), AggressiveTactic(), CautiousTactic())
        self._heroes = repository or InMemoryHeroRepository()
        self._achievements = AchievementTracker()
        # Журнал экспедиций хранится в памяти сервера и пропадает при его перезапуске.
        self._journal = {}

    def create_hero(self, name, hero_class=HeroClass.WARRIOR):
        """
        Создает героя вместе со стартовым снаряжением.
        """
        return (
            HeroBuilder()
            .set_name(name)
            .set_hero_class(hero_class)
            .set_starter_kit(
                hero_class.get_starter_kit(self._catalog)
            )
            .build()
        )

    def get_locations(self):
        """
        Возвращает список доступных локаций.
        """
        return self._locations.get_all()

    def get_location(self, code):
        """
        Возвращает локацию по коду.
        """
        return self._locations.get(code)

    def explore(self, hero, location_code, seed=None):
        """
        Отправляет героя на исследование локации.
        """
        location = self.get_location(location_code)
        return location.explore(hero, seed)

    @property
    def merchant(self):
        return self._merchant

    @property
    def catalog(self):
        return self._catalog

    # ---------- методы для API: герои хранятся в репозитории ----------

    @property
    def hero_classes(self):
        return tuple(HeroClass)

    def get_starter_kit(self, class_code):
        kit = self._hero_class(class_code).get_starter_kit(self._catalog)
        return kit.create_weapon(), kit.create_armor()

    @property
    def tactics(self):
        return self._tactics

    def get_tactic(self, code):
        for tactic in self._tactics:
            if tactic.code == code:
                return tactic
        raise UnknownCodeError("Тактика", code)

    @property
    def showcase(self):
        return self._merchant.showcase

    def sell_price(self, item):
        return self._merchant.sell_price(item)

    @property
    def heroes(self):
        return self._heroes.find_all()

    def get_hero(self, name):
        hero = self._heroes.find_by_name(name)
        if hero is None:
            raise HeroNotFoundError(name)
        return hero

    def register_hero(self, name, class_code):
        """Создаёт героя и сохраняет его в репозитории."""
        name = name.strip()
        if self._heroes.find_by_name(name) is not None:
            raise HeroAlreadyExistsError(name)
        hero = self.create_hero(name, self._hero_class(class_code))
        self._heroes.save(hero)
        return hero

    def explore_hero(self, hero_name, location_code, tactic_code):
        hero = self.get_hero(hero_name)
        tactic = self.get_tactic(tactic_code)
        report = self.get_location(location_code).explore(hero, tactic=tactic)
        self._achievements.check(hero, report)
        self._journal.setdefault(hero.name, []).append(report)
        self._heroes.save(hero)
        return report

    def equip_item(self, hero_name, index):
        hero = self.get_hero(hero_name)
        item = hero.inventory[index]
        hero.equip(item)
        self._heroes.save(hero)
        return item

    def buy_item(self, hero_name, code):
        hero = self.get_hero(hero_name)
        item = self._merchant.buy(hero, code)
        self._heroes.save(hero)
        return item

    def sell_item(self, hero_name, index):
        hero = self.get_hero(hero_name)
        price = self._merchant.sell(hero, hero.inventory[index])
        self._heroes.save(hero)
        return price

    def get_journal(self, hero_name):
        return tuple(self._journal.get(hero_name, ()))

    @staticmethod
    def _hero_class(code):
        for hero_class in HeroClass:
            if hero_class.code == code:
                return hero_class
        raise UnknownCodeError("Класс героя", code)
