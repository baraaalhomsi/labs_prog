"""Validated request DTOs."""
from pydantic import BaseModel, Field, ConfigDict


class HeroCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=20, examples=["Arthur"])
    hero_class: str = Field(min_length=1, examples=["warrior"])
