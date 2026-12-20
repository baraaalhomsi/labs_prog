from ..tactic.tactics import BalancedTactic
from .combatant import Combatant
from .models import BattleEvent, BattleReport, EventType, Outcome, Participant, Side


class Battle:
    def __init__(self, hero: Combatant, enemy: Combatant, tactic=None):
        self._hero = hero
        self._tactic = tactic or BalancedTactic()
        self._enemy = enemy
        self._events = []
        self._round = 0

    def run(self) -> BattleReport:
        while self._hero.is_alive() and self._enemy.is_alive():
            self._round += 1
            self._strike(self._hero, Side.HERO, self._enemy, Side.ENEMY)
            if self._enemy.is_alive():
                self._strike(self._enemy, Side.ENEMY, self._hero, Side.HERO)
        outcome = Outcome.VICTORY if self._hero.is_alive() else Outcome.DEFEAT
        return BattleReport(
            Participant.of(self._hero), Participant.of(self._enemy),
            outcome, tuple(self._events)
        )

    def _strike(self, attacker, source, defender, target):
        hit = attacker.roll_damage()
        multiplier = (self._tactic.hero_damage_multiplier if source == Side.HERO
                      else self._tactic.damage_taken_multiplier)
        damage = hit.damage if multiplier == 1.0 else max(1, round(hit.damage * multiplier))
        dealt = defender.receive_hit(damage)
        kind = EventType.CRITICAL_HIT if hit.critical else EventType.HIT
        self._events.append(
            BattleEvent(self._round, kind, source, target, dealt, defender.health)
        )
        if not defender.is_alive():
            self._events.append(
                BattleEvent(self._round, EventType.DEATH, source, target, 0, 0)
            )
