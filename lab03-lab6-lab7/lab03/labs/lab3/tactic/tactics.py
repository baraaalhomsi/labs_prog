from abc import ABC


class Tactic(ABC):
    """Стратегия боя: меняет урон героя и урон, который он получает."""

    def __init__(self, code, display_name, description,
                 hero_damage_multiplier=1.0, damage_taken_multiplier=1.0):
        self._code = code
        self._display_name = display_name
        self._description = description
        self._hero_damage_multiplier = hero_damage_multiplier
        self._damage_taken_multiplier = damage_taken_multiplier

    @property
    def code(self): return self._code

    @property
    def display_name(self): return self._display_name

    @property
    def description(self): return self._description

    @property
    def hero_damage_multiplier(self): return self._hero_damage_multiplier

    @property
    def damage_taken_multiplier(self): return self._damage_taken_multiplier


class BalancedTactic(Tactic):
    def __init__(self):
        super().__init__("balanced", "Сбалансированная",
                         "Герой сражается в обычном режиме: урон не меняется.")


class AggressiveTactic(Tactic):
    def __init__(self):
        super().__init__("aggressive", "Агрессивная",
                         "Герой бьёт сильнее (+30% к урону), но и получает на 30% больше урона.",
                         1.3, 1.3)


class CautiousTactic(Tactic):
    def __init__(self):
        super().__init__("cautious", "Осторожная",
                         "Герой бьёт слабее (-20% к урону), но получает на 40% меньше урона.",
                         0.8, 0.6)
