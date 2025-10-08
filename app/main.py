from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from app.core.lifespan import lifespan
from app.routers import search as search_router

MISSING_INVALID_MSG = "Missing/invalid params."


def create_app() -> FastAPI:
    app = FastAPI(title="TravelScope", version="0.1.0", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        # Force EXACT 400 + message per spec for missing/invalid params
        return JSONResponse(
            status_code=400, content={"detail": MISSING_INVALID_MSG}
        )

    app.include_router(search_router.router)
    return app


app = create_app()
