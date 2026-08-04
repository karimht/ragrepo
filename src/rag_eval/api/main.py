"""API FastAPI exposant le systeme RAG."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from rag_eval.config import get_settings
from rag_eval.retrieval.hybrid import SearchMode

settings = get_settings()

app = FastAPI(
    title="RAG-Eval",
    description="Banc d'essai pour systemes RAG sur PostgreSQL",
    version="0.1.0",
)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    mode: SearchMode = SearchMode.HYBRID
    k: int = Field(default=5, ge=1, le=50)
    doc_type: str | None = None


class Citation(BaseModel):
    index: int
    reference: str
    document_id: int
    page_number: int | None = None


class QueryResponse(BaseModel):
    answer: str
    refused: bool
    citations: list[Citation]
    latency_ms: int


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest) -> QueryResponse:
    """Repond a une question en s'appuyant sur le corpus indexe."""
    # TODO: brancher HybridRetriever puis le generateur
    raise HTTPException(status_code=501, detail="Non implemente")
