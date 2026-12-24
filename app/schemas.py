from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class ServiceInfo(Schema):
    name: str
    version: str
    model: str
    purpose: str


class Health(Schema):
    status: Literal["ready"]
    model: str


class Token(Schema):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class ForwardRequest(Schema):
    # Raw signed little-endian PCM, 16 kHz, mono. At most 10 seconds.
    pcm_base64: str = Field(
        min_length=4,
        max_length=426668,
        description="Base64 PCM signed 16-bit little-endian, mono, 16000 Hz, up to 10 s",
    )
    threshold: float = Field(default=0.5, ge=0.1, le=0.95)
    sample_rate: Literal[16000] = 16000


class Segment(Schema):
    start_ms: int
    end_ms: int


class ForwardResponse(Schema):
    id: int
    model: str
    duration_ms: float
    processing_ms: float
    segments: list[Segment]


class HistoryItem(Schema):
    id: int
    created_at: datetime
    model: str
    duration_ms: float
    processing_ms: float
    threshold: float
    segment_count: int


class HistoryPage(Schema):
    items: list[HistoryItem]
    total: int
    offset: int
    limit: int


class Deleted(Schema):
    deleted: int


class ModelInfo(Schema):
    name: str
    version: str
    sample_rate: int
