from dataclasses import dataclass

from ..combat.models import Outcome
from ..core.errors import UnknownCodeError


@dataclass(frozen=True)
class Achievement:
    code: str
    display_name: str
    description: str


FIRST_VICTORY = Achievement("first-victory", "Первая победа", "Победите врага в экспедиции.")
LEVEL_UP = Achievement("level-up", "Новый уровень", "Получите новый уровень героя.")
DRAGON_SLAYER = Achievement("dragon-slayer", "Убийца драконов", "Победите дракона в его логове.")

ALL_ACHIEVEMENTS = (FIRST_VICTORY, LEVEL_UP, DRAGON_SLAYER)


def achievement_by_code(code: str) -> Achievement:
    for achievement in ALL_ACHIEVEMENTS:
        if achievement.code == code:
            return achievement
    raise UnknownCodeError("Достижение", code)


class AchievementTracker:
    """Открывает герою достижения по итогам экспедиции."""

    def check(self, hero, report) -> list[Achievement]:
        earned = []
        if report.battle.outcome == Outcome.VICTORY:
            earned.append(FIRST_VICTORY)
            if report.location_code == "dragon-lair":
                earned.append(DRAGON_SLAYER)
        if report.rewards.levels_gained > 0:
            earned.append(LEVEL_UP)
        for achievement in earned:
            hero.unlock_achievement(achievement.code)
        return earned
