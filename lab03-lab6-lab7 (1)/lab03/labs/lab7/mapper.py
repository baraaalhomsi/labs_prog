"""Преобразование между игровым объектом Hero и ORM-сущностью HeroEntity."""
from ..lab3.hero.hero import Hero
from ..lab3.hero.hero_class import HeroClass
from ..lab3.items.enchantment import enchantment_by_code
from .entities import (
    HeroAchievementEntity, HeroEntity, HeroItemEntity, ItemEnchantmentEntity,
    SLOT_ARMOR, SLOT_INVENTORY, SLOT_WEAPON,
)


class HeroMapper:
    def __init__(self, catalog):
        self._catalog = catalog

    # ---------- Hero -> строки таблиц ----------
    def fill_entity(self, entity: HeroEntity, hero: Hero) -> HeroEntity:
        entity.name = hero.name
        entity.class_code = hero.hero_class.code
        entity.hero_level = hero.level
        entity.experience = hero.experience
        entity.gold = hero.gold

        # Пересобираем предметы целиком: старые строки удалит delete-orphan.
        entity.items.clear()
        ordered = [(SLOT_WEAPON, hero.weapon), (SLOT_ARMOR, hero.armor)]
        ordered += [(SLOT_INVENTORY, item) for item in hero.inventory]
        for position, (slot, item) in enumerate(ordered):
            entity.items.append(self._to_item_entity(item, slot, position))

        # Достижения синхронизируем разницей, а не пересобираем: SQLAlchemy выполняет INSERT
        # раньше DELETE, и повторная вставка того же (hero_id, code) нарушила бы UNIQUE.
        wanted = set(hero.achievements)
        for existing in list(entity.achievements):
            if existing.code not in wanted:
                entity.achievements.remove(existing)
        present = {existing.code for existing in entity.achievements}
        for code in sorted(wanted - present):
            entity.achievements.append(HeroAchievementEntity(code=code))
        return entity

    @staticmethod
    def _to_item_entity(item, slot: str, position: int) -> HeroItemEntity:
        item_entity = HeroItemEntity(item_code=item.code, slot=slot, position=position)
        for index, enchantment in enumerate(item.enchantments):
            item_entity.enchantments.append(
                ItemEnchantmentEntity(position=index, code=enchantment.code)
            )
        return item_entity

    # ---------- строки таблиц -> Hero ----------
    def to_hero(self, entity: HeroEntity) -> Hero:
        weapon = armor = None
        inventory = []
        for item_entity in entity.items:
            item = self._to_item(item_entity)
            if item_entity.slot == SLOT_WEAPON:
                weapon = item
            elif item_entity.slot == SLOT_ARMOR:
                armor = item
            else:
                inventory.append(item)

        if weapon is None or armor is None:
            raise ValueError(f"У героя '{entity.name}' в БД нет оружия или брони")

        return Hero.restore(
            name=entity.name,
            hero_class=self._hero_class(entity.class_code),
            level=entity.hero_level,
            experience=entity.experience,
            gold=entity.gold,
            weapon=weapon,
            armor=armor,
            inventory=inventory,
            achievements=[a.code for a in entity.achievements],
        )

    def _to_item(self, item_entity: HeroItemEntity):
        item = self._catalog.create(item_entity.item_code)
        for enchantment_entity in item_entity.enchantments:
            item.enchant(enchantment_by_code(enchantment_entity.code))
        return item

    @staticmethod
    def _hero_class(code: str) -> HeroClass:
        for hero_class in HeroClass:
            if hero_class.code == code:
                return hero_class
        raise ValueError(f"Неизвестный класс героя '{code}'")
