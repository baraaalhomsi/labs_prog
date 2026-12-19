"""ORM-сущности: как классы связаны с таблицами heroes, hero_items, item_enchantments.

Одна сущность = одна таблица, поле класса = столбец, relationship = внешний ключ.
"""
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

SLOT_WEAPON = "WEAPON"
SLOT_ARMOR = "ARMOR"
SLOT_INVENTORY = "INVENTORY"


class HeroEntity(Base):
    __tablename__ = "heroes"

    # Идентификатор. Пока объект не сохранён, id равен None; значение выдаёт БД при INSERT.
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    class_code: Mapped[str] = mapped_column(String(255))
    hero_level: Mapped[int]
    experience: Mapped[int]
    gold: Mapped[int]

    # Связь "один ко многим": у героя много предметов (оружие, броня, инвентарь).
    # lazy="select" (по умолчанию): предметы подгружаются отдельным запросом при первом обращении.
    items: Mapped[list["HeroItemEntity"]] = relationship(
        back_populates="hero",
        cascade="all, delete-orphan",
        order_by="HeroItemEntity.position",
    )
    # Коллекция простых значений: коды достижений героя.
    achievements: Mapped[list["HeroAchievementEntity"]] = relationship(
        back_populates="hero",
        cascade="all, delete-orphan",
        order_by="HeroAchievementEntity.code",
    )


class HeroItemEntity(Base):
    __tablename__ = "hero_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    hero_id: Mapped[int] = mapped_column(ForeignKey("heroes.id"))
    item_code: Mapped[str] = mapped_column(String(255))
    slot: Mapped[str] = mapped_column(String(255))  # WEAPON / ARMOR / INVENTORY
    position: Mapped[int]  # порядок предметов у героя

    hero: Mapped[HeroEntity] = relationship(back_populates="items")
    enchantments: Mapped[list["ItemEnchantmentEntity"]] = relationship(
        back_populates="item",
        cascade="all, delete-orphan",
        order_by="ItemEnchantmentEntity.position",
    )


class ItemEnchantmentEntity(Base):
    """Коллекция простых значений (кодов зачарований) предмета.

    У строки нет собственной бизнес-логики, она хранит только код и порядок.
    """
    __tablename__ = "item_enchantments"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("hero_items.id"))
    position: Mapped[int]  # порядок зачарований (enchantment_index)
    code: Mapped[str] = mapped_column(String(255))

    item: Mapped[HeroItemEntity] = relationship(back_populates="enchantments")


class HeroAchievementEntity(Base):
    """Достижение героя. Строка хранит только код достижения."""
    __tablename__ = "hero_achievements"
    __table_args__ = (UniqueConstraint("hero_id", "code"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    hero_id: Mapped[int] = mapped_column(ForeignKey("heroes.id"))
    code: Mapped[str] = mapped_column(String(255))

    hero: Mapped[HeroEntity] = relationship(back_populates="achievements")
