from fastapi import APIRouter, Depends
from ..dependencies import get_game_service
from ..service import GameApiService
from ..responses import HeroClassResponse, LocationResponse

router = APIRouter(prefix="/api/v1", tags=["Catalog"])


@router.get("/classes", response_model=list[HeroClassResponse], summary="Список классов героев")
def list_classes(service: GameApiService = Depends(get_game_service)):
    return service.list_classes()


@router.get("/locations", response_model=list[LocationResponse], summary="Список локаций")
def list_locations(service: GameApiService = Depends(get_game_service)):
    return service.list_locations()
