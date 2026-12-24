from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import Settings
from app.db import make_engine, make_sessions
from app.routes import router
from app.vad import SileroVad


def create_app(settings: Settings | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        config = settings or Settings()  # type: ignore[call-arg]  # Loaded from environment
        engine = make_engine(config.database_url)
        try:
            application.state.settings = config
            application.state.sessions = make_sessions(engine)
            application.state.vad = SileroVad(config.model_path)
            yield
        finally:
            engine.dispose()

    application = FastAPI(
        title="SpeechGPT",
        version="1.0.0",
        lifespan=lifespan,
        description="Speech activity detection for the SpeechGPT smart speaker.",
    )
    application.include_router(router)
    return application


app = create_app()
