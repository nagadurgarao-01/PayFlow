"""FastAPI server exposing the Payflow Stripe LangChain agent."""

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
import uvicorn

try:
    from src.agent import build_agent, run_agent
except ModuleNotFoundError:
    from agent import build_agent, run_agent

logger = logging.getLogger("payflow-api")


class QueryRequest(BaseModel):
    """Request payload for running a natural-language Stripe query."""

    query: str = Field(..., min_length=1, description="Instruction for the Stripe agent.")


class QueryResponse(BaseModel):
    """Response payload containing the agent's final answer."""

    response: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize the compiled LangChain agent once at server startup."""
    app.state.agent = build_agent()
    yield


app = FastAPI(
    title="Payflow Stripe Agent API",
    version="0.1.0",
    lifespan=lifespan,
)


def _get_agent(request: Request):
    """Return the initialized agent from app state, building it lazily if needed."""
    agent = getattr(request.app.state, "agent", None)
    if agent is None:
        agent = build_agent()
        request.app.state.agent = agent
    return agent


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness check endpoint."""
    return {"status": "ok"}


@app.post("/query", response_model=QueryResponse)
def query_agent(payload: QueryRequest, request: Request) -> QueryResponse:
    """Run a user query through the Stripe agent and return its response."""
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query must not be blank.")

    try:
        answer = run_agent(query, agent=_get_agent(request))
        return QueryResponse(response=answer)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Agent query failed.")
        raise HTTPException(status_code=500, detail="Agent execution failed.") from exc


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
