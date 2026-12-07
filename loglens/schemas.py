from typing import Literal

from pydantic import BaseModel, Field

MAX_LOG_CHARS = 200_000


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_LOG_CHARS)
    filename: str = Field(default="pasted.log", max_length=120)
    use_ai: bool = False


class Evidence(BaseModel):
    line: int
    text: str


class CaseMatch(BaseModel):
    id: str
    title: str
    resolution: str
    similarity: float
    source: Literal["demo", "user"]


class AIHypothesis(BaseModel):
    hypothesis: str = Field(min_length=1, max_length=1200)
    evidence_lines: list[int] = Field(min_length=1, max_length=8)
    checks: list[str] = Field(min_length=1, max_length=5)


class Incident(BaseModel):
    id: str
    fingerprint: str
    kind: str
    severity: Literal["error", "warning"]
    message: str
    occurrences: int
    evidence: list[Evidence]
    observation: str
    hypothesis: str
    checks: list[str]
    matches: list[CaseMatch] = Field(default_factory=list)
    ai: AIHypothesis | None = None
    resolution: str | None = None


class Analysis(BaseModel):
    id: str
    filename: str
    created_at: str
    lines: int
    redactions: int
    sanitized_text: str
    incidents: list[Incident]
    ai_status: str
    duration_ms: int


class ResolutionRequest(BaseModel):
    resolution: str = Field(min_length=10, max_length=2000)
