"""Репозиторий героев на SQLAlchemy: реализует тот же интерфейс HeroRepository, что и InMemory."""
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from ..lab3.hero.hero import Hero
from ..lab3.hero.repository import HeroRepository
from .entities import HeroEntity, HeroItemEntity
from .mapper import HeroMapper


def _eager_options():
    """Какие связи подгрузить сразу: по одному дополнительному запросу на таблицу."""
    return (
        selectinload(HeroEntity.items).selectinload(HeroItemEntity.enchantments),
        selectinload(HeroEntity.achievements),
    )


class SqlAlchemyHeroRepository(HeroRepository):
    """SQL пишет сама библиотека; наш код описывает сущности, транзакции и маппинг."""

    def __init__(self, session_factory, catalog):
        self._session_factory = session_factory
        self._mapper = HeroMapper(catalog)

    def find_by_name(self, name: str):
        # Сессия закрывается после with, поэтому Hero собираем внутри блока:
        # вне сессии ленивая загрузка связей уже не сработает.
        with self._session_factory() as session:
            entity = session.scalar(
                select(HeroEntity)
                .where(HeroEntity.name == name)
                .options(*_eager_options())
            )
            return None if entity is None else self._mapper.to_hero(entity)

    def find_all(self, eager: bool = True):
        """eager=False нужен только для демонстрации проблемы N+1 запросов."""
        statement = select(HeroEntity).order_by(HeroEntity.id)
        if eager:
            statement = statement.options(*_eager_options())
        with self._session_factory() as session:
            entities = session.scalars(statement).all()
            # Без eager каждое обращение к entity.items, к enchantments каждого предмета и к
            # achievements внутри to_hero отправит в БД отдельный запрос: это и есть N+1.
            return [self._mapper.to_hero(entity) for entity in entities]

    def save(self, hero: Hero):
        # begin(): одна транзакция. Выход из блока без ошибки делает COMMIT,
        # исключение внутри блока делает ROLLBACK, и в БД не попадает ничего.
        with self._session_factory.begin() as session:
            entity = session.scalar(select(HeroEntity).where(HeroEntity.name == hero.name))
            if entity is None:
                entity = HeroEntity()
                session.add(entity)
            self._mapper.fill_entity(entity, hero)

    def delete(self, name: str):
        with self._session_factory.begin() as session:
            entity = session.scalar(
                select(HeroEntity)
                .where(HeroEntity.name == name)
                .options(*_eager_options())
            )
            if entity is None:
                return None
            hero = self._mapper.to_hero(entity)
            session.delete(entity)  # строки предметов и зачарований удалятся каскадом
            return hero
