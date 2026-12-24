from time import perf_counter
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import delete, func, select, text

from app.db import Prediction
from app.dependencies import Config, Db, User
from app.schemas import (
    Deleted,
    ForwardRequest,
    ForwardResponse,
    Health,
    HistoryItem,
    HistoryPage,
    ModelInfo,
    ServiceInfo,
    Token,
)
from app.security import authenticate, issue_token
from app.vad import MODEL_NAME, decode_pcm

router = APIRouter()


@router.get("/info", response_model=ServiceInfo, tags=["service"])
def info() -> ServiceInfo:
    return ServiceInfo(
        name="SpeechGPT",
        version="1.0.0",
        model=MODEL_NAME,
        purpose="Detect speech intervals in 16 kHz mono PCM for the smart speaker.",
    )


@router.get("/health", response_model=Health, tags=["service"])
def health(db: Db, request: Request) -> Health:
    db.execute(text("SELECT 1"))
    if request.app.state.vad is None:
        raise HTTPException(503, "Model unavailable")
    return Health(status="ready", model=MODEL_NAME)


@router.post("/auth/token", response_model=Token, tags=["auth"])
def token(form: Annotated[OAuth2PasswordRequestForm, Depends()], settings: Config) -> Token:
    if not authenticate(form.username, form.password, settings):
        raise HTTPException(401, "Invalid credentials", headers={"WWW-Authenticate": "Bearer"})
    return Token(access_token=issue_token(settings), expires_in=settings.token_minutes * 60)


@router.get("/models", response_model=list[ModelInfo], tags=["models"])
def models() -> list[ModelInfo]:
    return [ModelInfo(name=MODEL_NAME, version="5.1.2", sample_rate=16000)]


@router.post("/forward", response_model=ForwardResponse, tags=["inference"])
def forward(body: ForwardRequest, request: Request, db: Db) -> ForwardResponse:
    audio = decode_pcm(body.pcm_base64)
    started = perf_counter()
    segments = request.app.state.vad.predict(audio, body.threshold)
    elapsed = round((perf_counter() - started) * 1000, 3)
    duration = round(len(audio) / 16, 3)
    record = Prediction(
        model=MODEL_NAME,
        duration_ms=duration,
        processing_ms=elapsed,
        threshold=body.threshold,
        segment_count=len(segments),
    )
    db.add(record)
    db.commit()
    return ForwardResponse(
        id=record.id,
        model=MODEL_NAME,
        duration_ms=duration,
        processing_ms=elapsed,
        segments=segments,
    )


@router.get("/history", response_model=HistoryPage, tags=["history"])
def history(
    db: Db,
    user: User,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    model: str | None = None,
) -> HistoryPage:
    query = select(Prediction)
    count_query = select(func.count()).select_from(Prediction)
    if model is not None:
        query = query.where(Prediction.model == model)
        count_query = count_query.where(Prediction.model == model)
    rows = db.scalars(query.order_by(Prediction.id.desc()).offset(offset).limit(limit)).all()
    total = db.scalar(count_query) or 0
    return HistoryPage(
        items=[HistoryItem.model_validate(row) for row in rows],
        total=total,
        offset=offset,
        limit=limit,
    )


@router.delete("/history", response_model=Deleted, tags=["history"])
def delete_history(db: Db, user: User) -> Deleted:
    count = db.execute(select(func.count()).select_from(Prediction)).scalar_one()
    db.execute(delete(Prediction))
    db.commit()
    return Deleted(deleted=count)
