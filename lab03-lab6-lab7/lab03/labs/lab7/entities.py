"""ORM-сущности: как классы связаны с таблицами heroes, hero_items, item_enchantments, hero_achievements.

Одна сущность = одна таблица, поле класса = столбец, relationship = внешний ключ.
"""
from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base

SLOT_WEAPON = "WEAPON"
SLOT_ARMOR = "ARMOR"
SLOT_BACKPACK = "BACKPACK"


class HeroEntity(Base):
    __tablename__ = "heroes"

    # Идентификатор. Пока объект не сохранён, id равен None; значение выдаёт БД при INSERT.
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True)
    class_code: Mapped[str] = mapped_column(String(255))
    hero_level: Mapped[int]
    experience: Mapped[int]
    gold: Mapped[int]

    # Связь "один ко многим": у героя много предметов (оружие, броня, рюкзак).
    # lazy="select" (по умолчанию): предметы подгружаются отдельным запросом при первом обращении.
    items: Mapped[list["HeroItemEntity"]] = relationship(
        back_populates="hero",
        cascade="all, delete-orphan",
        order_by="HeroItemEntity.id",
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
    hero_id: Mapped[int] = mapped_column(ForeignKey("heroes.id"), index=True)
    item_code: Mapped[str] = mapped_column(String(255))
    slot: Mapped[str] = mapped_column(String(255))  # WEAPON / ARMOR / BACKPACK

    hero: Mapped[HeroEntity] = relationship(back_populates="items")
    enchantments: Mapped[list["ItemEnchantmentEntity"]] = relationship(
        back_populates="item",
        cascade="all, delete-orphan",
        order_by="ItemEnchantmentEntity.enchantment_index",
    )


class ItemEnchantmentEntity(Base):
    """Коллекция простых значений: коды зачарований конкретного предмета.

    У строки нет своего id: её определяют предмет и позиция в списке. Позиция нужна,
    потому что два одинаковых зачарования отличаются только местом в списке.
    """
    __tablename__ = "item_enchantments"

    item_id: Mapped[int] = mapped_column(ForeignKey("hero_items.id"), primary_key=True)
    enchantment_index: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(255))

    item: Mapped[HeroItemEntity] = relationship(back_populates="enchantments")


class HeroAchievementEntity(Base):
    """Достижение героя. Строку определяет пара (герой, код достижения)."""
    __tablename__ = "hero_achievements"

    hero_id: Mapped[int] = mapped_column(ForeignKey("heroes.id"), primary_key=True)
    code: Mapped[str] = mapped_column(String(255), primary_key=True)

    hero: Mapped[HeroEntity] = relationship(back_populates="achievements")
