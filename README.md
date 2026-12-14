# PayFlow

A Python-based Stripe payments assistant that combines a **FastMCP** Stripe tool server, a **LangChain + Google Gemini** agent, and a **FastAPI** HTTP API for inspecting charges and issuing controlled refunds.

## Features

- **Charge Inspection (`get_charge`)**: Read-only retrieval of Stripe charge details (`id`, `amount`, `currency`, `status`, `amount_refunded`).
- **Controlled Refunds (`create_refund`)**:
  - Validates that the refund amount is a positive integer in the smallest currency unit (e.g., cents for USD).
  - Enforces a **human approval threshold** for refunds exceeding `10000` (e.g., `$100.00`), returning `status: "approval_required"` instead of executing immediately.
  - Checks the charge's remaining refundable balance (`amount - amount_refunded`) to prevent duplicate or excess refunds.
- **LangChain + Gemini Agent (`src/agent.py`)**:
  - Powered by `ChatGoogleGenerativeAI` (`gemini-2.5-flash` at `temperature=0`).
  - Instructed to always inspect a charge with `get_charge` before calling `create_refund`, respect approval thresholds, and report only tool-verified values.
  - Supports both one-shot CLI queries and an interactive prompt.
- **FastAPI Server (`src/app.py`)**:
  - Exposes `/health` and `/query` endpoints with lifespan-managed agent initialization.

## Tech Stack

- **Python** `>=3.12`
- **uv** for dependency and environment management
- **FastMCP** (`fastmcp`, `mcp[cli]`) for MCP server tooling
- **LangChain & Google Gemini** (`langchain`, `langchain-google-genai`)
- **FastAPI & Uvicorn** (`fastapi`, `uvicorn`, `pydantic`)
- **Stripe Python SDK** (`stripe`) & `python-dotenv`

## Project Structure

```text
payflow/
├── src/
│   ├── agent.py              # LangChain + Gemini Stripe agent & CLI
│   ├── app.py                # FastAPI server (/health, /query)
│   ├── mcp_stripe.py         # FastMCP Stripe server (get_charge, create_refund)
│   └── payflow/
│       └── __init__.py       # Package entrypoint
├── .python-version           # Python 3.12
├── pyproject.toml            # Project metadata and dependencies
├── uv.lock                   # Locked dependencies
└── README.md
```

## Getting Started

### 1. Install Dependencies

Using [uv](https://docs.astral.sh/uv/):

```bash
uv sync
```

### 2. Configure Environment Variables

Create a `.env` file in the project root with your Stripe test key and Google Gemini API key:

```env
stripe_api_key=sk_test_your_stripe_key_here
GOOGLE_API_KEY=your_google_api_key_here
```

> **Note:** `src/mcp_stripe.py` reads `stripe_api_key` (lowercase), and `src/agent.py` reads `GOOGLE_API_KEY`.

### 3. Run PayFlow

#### Option A: FastAPI Server

Start the HTTP API on `http://127.0.0.1:8000`:

```bash
uv run python src/app.py
```

Endpoints:

- **`GET /health`** — Liveness check returning `{"status": "ok"}`.
- **`POST /query`** — Run a natural-language Stripe instruction through the agent:

  ```bash
  curl -X POST http://127.0.0.1:8000/query \
    -H "Content-Type: application/json" \
    -d '{"query": "Check the status of charge ch_example"}'
  ```

#### Option B: Agent CLI

Run a single query:

```bash
uv run python src/agent.py "Get details for charge ch_example"
```

Or launch interactive mode:

```bash
uv run python src/agent.py
```

#### Option C: FastMCP Server

Run the MCP server directly (stdio transport) or inspect its tools with MCP Inspector:

```bash
uv run python src/mcp_stripe.py
```

```bash
uv run mcp dev src/mcp_stripe.py
```

## Refund Safety Controls

| Rule | Behavior |
| --- | --- |
| Invalid amount (`<= 0`, non-integer, boolean) | Raises `ValueError` |
| Amount `> 10000` (>$100.00 in USD cents) | Returns `approval_required`; does not create a refund |
| Charge already fully refunded | Raises `ValueError` |
| Amount exceeds `amount - amount_refunded` | Raises `ValueError` |

## Planned Improvements

- Persistent human-in-the-loop approval workflow for high-value refunds
- Tenant-level authorization and access controls
- Idempotency keys to protect against duplicate refund requests
