from fastapi import APIRouter, Depends, Response, status
from ..dependencies import get_game_service
from ..service import GameApiService
from ..requests import HeroCreateRequest
from ..responses import HeroResponse, HeroSummaryResponse, SelectionResponse

router = APIRouter(prefix="/api/v1/heroes", tags=["Heroes"])


@router.get("", response_model=list[HeroSummaryResponse], summary="Список созданных героев")
def list_heroes(service: GameApiService = Depends(get_game_service)):
    return service.list_heroes()


@router.post("", response_model=HeroResponse, status_code=status.HTTP_201_CREATED,
             summary="Создать героя")
def create_hero(payload: HeroCreateRequest, response: Response,
                service: GameApiService = Depends(get_game_service)):
    result = service.create_hero(payload.name, payload.hero_class)
    response.headers["Location"] = f"/api/v1/heroes/{result['name']}"
    return result


@router.get("/{name}", response_model=HeroResponse, summary="Получить состояние героя")
def get_hero(name: str, service: GameApiService = Depends(get_game_service)):
    return service.get_hero(name)


@router.post("/{name}/select", response_model=SelectionResponse, summary="Выбрать героя")
def select_hero(name: str, service: GameApiService = Depends(get_game_service)):
    return {"selected": True, "hero": service.select_hero(name)}


@router.get("/selected/current", response_model=HeroResponse, summary="Получить выбранного героя")
def get_selected_hero(service: GameApiService = Depends(get_game_service)):
    return service.selected_hero()

@router.delete("/{name}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response,
               summary="Удалить героя")
def delete_hero(name: str, service: GameApiService = Depends(get_game_service)):
    service.delete_hero(name)
