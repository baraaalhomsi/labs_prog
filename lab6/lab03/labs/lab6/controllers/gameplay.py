"""Non-combat gameplay endpoints supported by this implementation."""
from fastapi import APIRouter, Depends
from ..dependencies import get_game_service
from ..service import GameApiService
from ..responses import HeroResponse, MessageResponse

router = APIRouter(prefix="/api/v1/gameplay", tags=["Gameplay"])


@router.post("/heroes/{name}/rest", response_model=MessageResponse,
             summary="Восстановить здоровье героя")
def rest_hero(name: str, service: GameApiService = Depends(get_game_service)):
    hero = service.rest_hero(name)
    return {"message": "Здоровье героя восстановлено", "hero": hero}
