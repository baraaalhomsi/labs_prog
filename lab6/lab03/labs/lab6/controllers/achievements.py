"""Read-only endpoints for non-combat API achievements."""
from fastapi import APIRouter, Depends

from ..dependencies import get_game_service
from ..responses import AchievementResponse
from ..service import GameApiService

router = APIRouter(prefix="/api/v1/heroes", tags=["Achievements"])


@router.get("/{name}/achievements", response_model=list[AchievementResponse],
            summary="Достижения героя")
def list_achievements(name: str, service: GameApiService = Depends(get_game_service)):
    return service.list_achievements(name)
