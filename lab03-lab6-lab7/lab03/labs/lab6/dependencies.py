"""FastAPI dependencies."""
from fastapi import Request
from .service import GameApiService


def get_game_service(request: Request) -> GameApiService:
    return request.app.state.game_service
