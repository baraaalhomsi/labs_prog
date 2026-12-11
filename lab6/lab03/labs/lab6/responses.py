"""Response DTOs returned by the HTTP API."""
from pydantic import BaseModel, ConfigDict, Field


class HeroSummaryResponse(BaseModel):
    name: str
    hero_class: str
    hero_class_name: str
    level: int


class HeroResponse(HeroSummaryResponse):
    health: int
    max_health: int
    experience: int
    experience_to_next_level: int
    gold: int


class HeroClassResponse(BaseModel):
    code: str
    name: str
    base_health: int


class LocationResponse(BaseModel):
    code: str
    name: str
    recommended_level: int


class ErrorResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={
        "example": {"error": {"code": "hero_not_found", "message": "Герой не найден"}}
    })
    error: dict[str, str]


class SelectionResponse(BaseModel):
    selected: bool = True
    hero: HeroSummaryResponse


class MessageResponse(BaseModel):
    message: str
    hero: HeroResponse


class AchievementResponse(BaseModel):
    code: str
    title: str
    description: str
    unlocked: bool
