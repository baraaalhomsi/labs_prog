"""Maps domain objects to API response dictionaries."""


class ApiMapper:
    @staticmethod
    def hero_summary(hero):
        return {
            "name": hero.name,
            "hero_class": hero.hero_class.code,
            "hero_class_name": hero.hero_class.display_name,
            "level": hero.level,
        }

    @classmethod
    def hero(cls, hero):
        return {
            **cls.hero_summary(hero),
            "health": hero.health,
            "max_health": hero.max_health,
            "experience": hero.experience,
            "experience_to_next_level": hero.experience_to_next_level,
            "gold": hero.gold,
        }

    @staticmethod
    def hero_class(hero_class):
        return {
            "code": hero_class.code,
            "name": hero_class.display_name,
            "base_health": hero_class.base_health,
        }

    @staticmethod
    def location(location):
        return {
            "code": location.code,
            "name": location.display_name,
            "recommended_level": location.recommended_level,
        }
