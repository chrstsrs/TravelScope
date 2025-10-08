from contextlib import asynccontextmanager
from app.core.logging import setup_logging


@asynccontextmanager
async def lifespan(app):
    setup_logging()
    yield
