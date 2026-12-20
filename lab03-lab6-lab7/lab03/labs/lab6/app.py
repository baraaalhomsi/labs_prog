from asyncio import Lock
from contextlib import asynccontextmanager

from fastapi import FastAPI

from .api_error import ApiError
from .controllers import catalog, gameplay, heroes
from .handlers import register_handlers
from .service import GameApiService
from .storage import create_default_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Если сервис не передали явно (запуск через uvicorn), подключаем БД при старте сервера.
    if app.state.game is None:
        app.state.game = create_default_service()
    yield


def create_app(game: GameApiService | None = None) -> FastAPI:
    app = FastAPI(
        title="API игры", version="1.0", openapi_url="/openapi", docs_url="/docs",
        swagger_ui_parameters={"tryItOutEnabled": True},
        lifespan=lifespan,
        responses={
            "4XX": {"model": ApiError, "description": "Ошибка запроса"},
            500: {"model": ApiError, "description": "Внутренняя ошибка сервера"},
        },
    )
    app.state.game = game
    app.state.game_lock = Lock()
    app.include_router(catalog.router)
    app.include_router(heroes.router)
    app.include_router(gameplay.router)
    register_handlers(app)
    return app


app = create_app()
