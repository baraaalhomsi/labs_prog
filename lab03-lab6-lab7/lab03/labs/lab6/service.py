"""Application service. It coordinates HTTP requests with the existing game facade."""
from threading import RLock

from labs.lab3.game_facade import GameFacade
from labs.lab3.hero.hero_class import HeroClass
from labs.lab3.hero.repository import HeroRepository, InMemoryHeroRepository

from .api_error import ApiError
from .mapper import ApiMapper


class GameApiService:
    def __init__(self, facade: GameFacade | None = None,
                 repository: HeroRepository | None = None):
        self.facade = facade or GameFacade()
        # Лаба 7: героев и их достижения хранит репозиторий. По умолчанию это память процесса
        # (так работают тесты лабы 6), а сервер запускается с репозиторием на БД (см. storage.py).
        self._repository = repository or InMemoryHeroRepository()
        self._selected_hero: str | None = None
        self._lock = RLock()

    def _find_hero(self, name: str):
        """Ищет героя без учёта регистра: сначала точное имя, затем по всему списку."""
        hero = self._repository.find_by_name(name)
        if hero is not None:
            return hero
        return next((item for item in self._repository.find_all()
                     if item.name.casefold() == name.casefold()), None)

    def list_classes(self):
        return [ApiMapper.hero_class(item) for item in HeroClass]

    def list_locations(self):
        return [ApiMapper.location(item) for item in self.facade.get_locations()]

    def list_heroes(self):
        with self._lock:
            return [ApiMapper.hero_summary(hero) for hero in self._repository.find_all()]

    def create_hero(self, name: str, class_code: str):
        clean_name = name.strip()
        if not clean_name:
            raise ApiError(400, "invalid_name", "Имя героя не может быть пустым")
        with self._lock:
            if self._find_hero(clean_name) is not None:
                raise ApiError(409, "hero_already_exists", f"Герой с именем {clean_name} уже существует")
            hero_class = next((item for item in HeroClass if item.code == class_code), None)
            if hero_class is None:
                raise ApiError(400, "unknown_hero_class", f"Неизвестный класс героя: {class_code}")
            try:
                hero = self.facade.create_hero(clean_name, hero_class)
            except (TypeError, ValueError) as exc:
                raise ApiError(400, "invalid_hero", str(exc)) from exc
            hero.unlock_achievement("hero_created")
            self._repository.save(hero)
            return ApiMapper.hero(hero)

    def get_hero_object(self, name: str):
        with self._lock:
            hero = self._find_hero(name)
        if hero is None:
            raise ApiError(404, "hero_not_found", f"Герой с именем {name} не существует")
        return hero

    def get_hero(self, name: str):
        return ApiMapper.hero(self.get_hero_object(name))

    def select_hero(self, name: str):
        hero = self.get_hero_object(name)
        with self._lock:
            self._selected_hero = hero.name
            hero.unlock_achievement("hero_selected")
            self._repository.save(hero)
        return ApiMapper.hero_summary(hero)

    def selected_hero(self):
        with self._lock:
            selected = self._selected_hero
        if selected is None:
            raise ApiError(404, "no_selected_hero", "Герой ещё не выбран")
        return self.get_hero(selected)

    def rest_hero(self, name: str):
        hero = self.get_hero_object(name)
        hero.restore_health()
        with self._lock:
            hero.unlock_achievement("first_rest")
            self._repository.save(hero)
        return ApiMapper.hero(hero)

    def delete_hero(self, name: str):
        hero = self.get_hero_object(name)
        with self._lock:
            self._repository.delete(hero.name)
            if self._selected_hero == hero.name:
                self._selected_hero = None

    def list_achievements(self, name: str):
        """Return safe API milestones earned by a hero."""
        unlocked = self.get_hero_object(name).achievements
        definitions = (
            ("hero_created", "Первый герой", "Герой успешно создан через API."),
            ("hero_selected", "Выбор героя", "Герой выбран активным."),
            ("first_rest", "Передышка", "Герой воспользовался восстановлением здоровья."),
        )
        return [
            {"code": code, "title": title, "description": description, "unlocked": code in unlocked}
            for code, title, description in definitions
        ]
