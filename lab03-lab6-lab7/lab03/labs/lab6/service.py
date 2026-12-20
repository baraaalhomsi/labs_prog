"""Сервис API: вызывает игру через фасад и отдаёт наружу DTO."""
from labs.lab3.game_facade import GameFacade
from labs.lab3.hero.hero import Hero
from labs.lab3.items.item import Item

from .inventory_errors import InventoryIndexError
from .mapper import ApiMapper
from .requests import CreateHeroRequest, ExpeditionRequest, InventoryRequest, PurchaseRequest


class GameApiService:
    def __init__(self, game: GameFacade | None = None):
        self.game = game or GameFacade()
        self.mapper = ApiMapper(self.game)

    def heroes(self):
        return [self.mapper.to_hero_response(hero) for hero in self.game.heroes]

    def hero(self, name: str):
        return self.mapper.to_hero_response(self.game.get_hero(name))

    def create_hero(self, request: CreateHeroRequest):
        hero = self.game.register_hero(request.name, request.hero_class_code)
        return self.mapper.to_hero_response(hero)

    def hero_classes(self):
        return [self.mapper.to_hero_class_response(c) for c in self.game.hero_classes]

    def locations(self):
        return [self.mapper.to_location_response(loc) for loc in self.game.get_locations()]

    def tactics(self):
        return [self.mapper.to_tactic_response(tactic) for tactic in self.game.tactics]

    def shop(self):
        return [self.mapper.to_item_response(item) for item in self.game.showcase]

    def buy(self, name: str, request: PurchaseRequest):
        item = self.game.buy_item(name, request.item_code)
        # Герой перечитывается из хранилища: с БД это уже новый экземпляр.
        return self.mapper.to_trade_response(item, -item.price, self.hero(name))

    def sell(self, name: str, request: InventoryRequest):
        hero = self.game.get_hero(name)
        item = self._check_inventory(hero, request)
        price = self.game.sell_item(name, request.inventory_index)
        return self.mapper.to_trade_response(item, price, self.hero(name))

    def equip(self, name: str, request: InventoryRequest):
        hero = self.game.get_hero(name)
        self._check_inventory(hero, request)
        item = self.game.equip_item(name, request.inventory_index)
        return self.mapper.to_equipment_response(item, self.hero(name))

    def explore(self, name: str, request: ExpeditionRequest):
        report = self.game.explore_hero(name, request.location_code, request.tactic_code)
        return self.mapper.to_expedition_result_response(report, self.hero(name))

    def journal(self, name: str):
        self.game.get_hero(name)  # у несуществующего героя журнала нет: 404
        return [self.mapper.to_expedition_response(report) for report in self.game.get_journal(name)]

    @staticmethod
    def _check_inventory(hero: Hero, request: InventoryRequest) -> Item:
        if not 0 <= request.inventory_index < len(hero.inventory):
            raise InventoryIndexError()
        return hero.inventory[request.inventory_index]
