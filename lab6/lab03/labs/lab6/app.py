from fastapi import FastAPI
from .controllers.heroes import router as heroes_router
from .controllers.catalog import router as catalog_router
from .controllers.gameplay import router as gameplay_router
from .controllers.achievements import router as achievements_router
from .handlers import register_exception_handlers
from .service import GameApiService


def create_app(service: GameApiService | None = None) -> FastAPI:
    app = FastAPI(
        title="RPG Game API",
        description=(
            "REST API поверх существующего GameFacade. Реализованы каталог классов и локаций, "
            "создание/выбор героев, просмотр состояния, восстановление здоровья и безопасные достижения."
        ),
        version="1.1.0",
    )
    app.state.game_service = service or GameApiService()
    register_exception_handlers(app)
    app.include_router(catalog_router)
    app.include_router(heroes_router)
    app.include_router(gameplay_router)
    app.include_router(achievements_router)

    @app.get("/", tags=["System"], summary="Проверка работы сервера")
    def root():
        return {"status": "ok", "docs": "/docs"}

    return app


app = create_app()
